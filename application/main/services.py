import calendar
from datetime import date
from decimal import Decimal

from django.utils import timezone

from application.company.models import CompanySettings
from application.employees.models import Employee
from .models import TimeRecord
from .calendar_ru import get_day_calendar_info


# Справочник месяцев на русском языке
MONTHS_RU = {
    1: 'Январь', 2: 'Февраль', 3: 'Март', 4: 'Апрель',
    5: 'Май', 6: 'Июнь', 7: 'Июль', 8: 'Август',
    9: 'Сентябрь', 10: 'Октябрь', 11: 'Ноябрь', 12: 'Декабрь',
}

# Актуальный словарь реальных подразделений из модели Employee (исключая фильтр 'All_units')
DEPARTMENTS_RU = {
    k: v for k, v in Employee.DEPARTMENT_CHOICES if k != 'All_units'
}

# Ставка НДФЛ по умолчанию (13%)
NDFL_RATE = Decimal('0.13')


def format_money(amount):
    """Форматирует число в денежный вид с пробелами между разрядами (например: '45 000')."""
    return f"{round(amount):,}".replace(',', ' ')


def get_period_from_request(request, default_dept='all'):
    """
    Извлекает и валидирует год, месяц и код подразделения из GET-параметров запроса.
    Если параметры не переданы или некорректны, возвращает текущий месяц/год.
    """
    now = timezone.now()
    try:
        year = int(request.GET.get('year', now.year))
    except (ValueError, TypeError):
        year = now.year

    try:
        month = int(request.GET.get('month', now.month))
        if month < 1 or month > 12:
            month = now.month
    except (ValueError, TypeError):
        month = now.month

    dept_key = request.GET.get('department', default_dept)
    if dept_key != 'all' and dept_key not in DEPARTMENTS_RU:
        dept_key = default_dept

    return year, month, dept_key


def get_month_days_info(year, month):
    """
    Формирует список дней месяца с учётом выходных, переносов и праздников РФ.
    Возвращает кортеж: (список_дней, норма_рабочих_дней).
    """
    _, num_days = calendar.monthrange(year, month)
    days_info = []
    norm_days = 0

    for day in range(1, num_days + 1):
        cal_info = get_day_calendar_info(year, month, day)
        if not cal_info['is_non_working']:
            norm_days += 1

        days_info.append({
            'num': day,
            'is_weekend': cal_info['is_weekend'],
            'is_holiday': cal_info['is_holiday'],
            'is_non_working': cal_info['is_non_working'],
            'title': cal_info['title'],
        })

    return days_info, norm_days



def get_active_employees(dept_key='all'):
    """
    Возвращает QuerySet работающих сотрудников (исключая уволенных)
    с учётом фильтра по подразделению.
    """
    qs = Employee.objects.exclude(status='dismissed').order_by('full_name')
    if dept_key and dept_key != 'all':
        qs = qs.filter(department=dept_key)
    return qs


def calculate_employee_pay(emp, total_days, total_hours, norm_days):
    """
    Рассчитывает начисленную сумму и текстовую формулу расчёта
    в зависимости от системы оплаты труда сотрудника.
    """
    pay = Decimal('0')
    formula = ''

    if emp.payment_type == 'salary':
        if norm_days > 0:
            pay = (emp.rate_amount / Decimal(norm_days)) * Decimal(total_days)
        formula = f"{format_money(emp.rate_amount)} ₽ / {norm_days} дн. × {total_days} дн."
    elif emp.payment_type == 'hourly':
        pay = emp.rate_amount * total_hours
        hours_str = int(total_hours) if total_hours == int(total_hours) else float(round(total_hours, 1))
        formula = f"{format_money(emp.rate_amount)} ₽/ч × {hours_str} ч."
    elif emp.payment_type == 'daily':
        pay = emp.rate_amount * Decimal(total_days)
        formula = f"{format_money(emp.rate_amount)} ₽/дн. × {total_days} дн."

    return pay, formula


def build_tabel_rows(employees, year, month, days_info, norm_days):
    """
    Собирает полные строки табеля для списка сотрудников за указанный месяц и год,
    используя записи модели TimeRecord (date, code, hours).
    """
    num_days = len(days_info)
    day_meta_map = {d['num']: d for d in days_info}
    weekend_map = {d['num']: d['is_weekend'] for d in days_info}



    records = TimeRecord.objects.filter(
        employee__in=employees,
        date__year=year,
        date__month=month,
    )
    records_map = {(r.employee_id, r.date.day): r for r in records}

    rows = []

    for emp in employees:
        emp_days = []
        total_days = 0
        total_hours = Decimal('0')

        for day in range(1, num_days + 1):
            rec = records_map.get((emp.id, day))
            val = rec.code.strip() if rec else ''
            code = val.upper()
            meta = day_meta_map[day]  # <-- добавьте эту строку

            if rec and rec.hours > 0:
                total_days += 1
                total_hours += rec.hours

            emp_days.append({
                'day': day,
                'value': val,
                'code': code,
                'is_weekend': meta['is_weekend'],
                'is_holiday': meta['is_holiday'],
                'is_non_working': meta['is_non_working'],
                'title': meta['title'],
            })

        pay, formula = calculate_employee_pay(emp, total_days, total_hours, norm_days)
        hours_display = int(total_hours) if total_hours == int(total_hours) else float(round(total_hours, 1))

        # Используем родной метод модели get_formatted_rate, если он есть
        rate_display = emp.get_formatted_rate() if hasattr(emp, 'get_formatted_rate') else f"{format_money(emp.rate_amount)} ₽"

        rows.append({
            'id': emp.id,
            'full_name': emp.full_name,
            'position': emp.position,
            'tabel_number': emp.tabel_number,
            'department_name': DEPARTMENTS_RU.get(emp.department, emp.department),
            'payment_type': emp.payment_type,
            'rate_amount': emp.rate_amount,
            'rate_display': rate_display,
            'status': emp.status,
            'days': emp_days,
            'total_days': total_days,
            'total_hours': hours_display,
            'total_pay': round(pay),
            'raw_pay': pay,
            'calc_formula': formula,
        })

    return rows


def save_tabel_from_post(post_data, employees, year, month, num_days):
    """
    Сохраняет или обновляет отметки в TimeRecord из POST-данных формы.
    Поле hours рассчитывается автоматически внутри метода TimeRecord.save().
    Пустые ячейки удаляются из базы.
    """
    for emp in employees:
        for day in range(1, num_days + 1):
            field_name = f'cell_{emp.id}_{day}'
            if field_name not in post_data:
                continue

            record_date = date(year, month, day)
            raw_val = post_data.get(field_name, '').strip().upper()

            if raw_val:
                obj, _ = TimeRecord.objects.get_or_create(
                    employee=emp,
                    date=record_date,
                    defaults={'code': raw_val},
                )
                obj.code = raw_val
                obj.save()
            else:
                TimeRecord.objects.filter(
                    employee=emp,
                    date=record_date,
                ).delete()


def build_dashboard_stats():
    """
    Формирует словарь stats для карточек на главной странице (index.html):
    - total: всего сотрудников в штате (кроме уволенных)
    - present: работают по графику (status='active')
    - vacation: в отпуске (status='vacation')
    - sick: на больничном (status='sick')
    """
    staff_qs = Employee.objects.exclude(status='dismissed')

    return {
        'total': staff_qs.count(),
        'present': staff_qs.filter(status='active').count(),
        'vacation': staff_qs.filter(status='vacation').count(),
        'sick': staff_qs.filter(status='sick').count(),
    }


def build_payslip_data(employee, year, month):
    """
    Формирует данные для расчётного листка (payslip.html) сотрудника:
    начисления, формулу расчёта, НДФЛ (13%), сумму к выплате и справочные дни неявок.
    """
    days_info, norm_days = get_month_days_info(year, month)
    rows = build_tabel_rows([employee], year, month, days_info, norm_days)
    row = rows[0]

    # Подсчёт дней неявок по отметкам в табеле
    vacation_days = sum(1 for d in row['days'] if d['code'] == 'ОТ')
    sick_days = sum(1 for d in row['days'] if d['code'] == 'Б')
    trip_days = sum(1 for d in row['days'] if d['code'] == 'К')
    absent_days = sum(1 for d in row['days'] if d['code'] == 'НН')

    accrued = round(row['raw_pay'])
    ndfl = round(row['raw_pay'] * NDFL_RATE)
    net_pay = accrued - ndfl

    return {
        'norm_days': norm_days,
        'worked_days': row['total_days'],
        'worked_hours': row['total_hours'],
        'calc_formula': row['calc_formula'],
        'accrued_fmt': format_money(accrued),
        'ndfl_fmt': format_money(ndfl),
        'net_pay_fmt': format_money(net_pay),
        'vacation_days': vacation_days,
        'sick_days': sick_days,
        'trip_days': trip_days,
        'absent_days': absent_days,
    }


def get_common_filter_context(year, month, dept_key):
    """
    Возвращает общие списки для выпадающих фильтров (месяцы, годы, отделы),
    реквизиты организации и текущий период.
    """
    now = timezone.now()
    years_list = [(y, str(y)) for y in range(now.year - 2, now.year + 2)]

    return {
        'company': CompanySettings.get_solo(),
        'months_list': MONTHS_RU.items(),
        'years_list': years_list,
        'departments_list': DEPARTMENTS_RU.items(),
        'selected_month': month,
        'selected_year': year,
        'selected_dept': dept_key,
        'month_name': MONTHS_RU.get(month, ''),
        'year': year,
        'current_month': now.month,
        'current_month_name': MONTHS_RU.get(now.month, ''),
        'current_year': now.year,
        'department': 'Все подразделения' if dept_key == 'all' else DEPARTMENTS_RU.get(dept_key, dept_key),
    }
