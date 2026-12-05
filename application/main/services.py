import calendar
from datetime import date
from decimal import Decimal

from django.utils import timezone

from application.company.models import CompanySettings
from application.employees.models import Employee
from .models import TimeRecord
from .calendar_ru import get_day_calendar_info
from decimal import Decimal, InvalidOperation
from application.salaryPayment.models import SalaryPayment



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
    qs = Employee.objects.exclude(status='dismissed').order_by('tabel_number','full_name')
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
    начисления по табелю, премия, НДФЛ (13%), удержания, сумма к выплате,
    справочные дни неявок и фактические выплаты.
    """
    days_info, norm_days = get_month_days_info(year, month)
    rows = build_tabel_rows([employee], year, month, days_info, norm_days)
    row = rows[0]

    vacation_days = sum(1 for d in row['days'] if d['code'] == 'ОТ')
    sick_days = sum(1 for d in row['days'] if d['code'] == 'Б')
    trip_days = sum(1 for d in row['days'] if d['code'] == 'К')
    absent_days = sum(1 for d in row['days'] if d['code'] == 'НН')

    payment = SalaryPayment.objects.filter(
        employee=employee,
        year=year,
        month=month,
    ).first()

    base_accrued = row['raw_pay']
    bonus_amount = payment.bonus_amount if payment else Decimal('0')
    deduction_amount = payment.deduction_amount if payment else Decimal('0')

    total_accrued = base_accrued + bonus_amount
    ndfl = round(total_accrued * NDFL_RATE)
    net_pay = max(round(total_accrued) - ndfl - round(deduction_amount), 0)

    adv_amount = round(payment.advance_amount) if payment else 0
    adv_date = payment.advance_date.strftime('%d.%m.%Y') if (payment and payment.advance_date) else '—'
    fin_amount = round(payment.final_amount) if payment else 0
    fin_date = payment.final_date.strftime('%d.%m.%Y') if (payment and payment.final_date) else '—'
    pay_comment = payment.comment if payment else ''

    total_paid = adv_amount + fin_amount
    remainder_debt = net_pay - total_paid

    return {
        'norm_days': norm_days,
        'worked_days': row['total_days'],
        'worked_hours': row['total_hours'],
        'calc_formula': row['calc_formula'],
        'base_accrued_fmt': format_money(round(base_accrued)),
        'bonus_amount': round(bonus_amount),
        'bonus_amount_fmt': format_money(round(bonus_amount)),
        'deduction_amount': round(deduction_amount),
        'deduction_amount_fmt': format_money(round(deduction_amount)),
        'accrued_fmt': format_money(round(total_accrued)),
        'ndfl_fmt': format_money(ndfl),
        'net_pay_fmt': format_money(net_pay),
        'vacation_days': vacation_days,
        'sick_days': sick_days,
        'trip_days': trip_days,
        'absent_days': absent_days,
        'has_payment_record': payment is not None and total_paid > 0,
        'advance_amount_fmt': format_money(adv_amount),
        'advance_date': adv_date,
        'final_amount_fmt': format_money(fin_amount),
        'final_date': fin_date,
        'total_paid_fmt': format_money(total_paid),
        'remainder_debt': remainder_debt,
        'remainder_debt_fmt': format_money(abs(remainder_debt)),
        'pay_comment': pay_comment,
        'ndfl_fmt': format_money(ndfl),
        'total_deducted_fmt': format_money(ndfl + round(deduction_amount)),
        'net_pay_fmt': format_money(net_pay),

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


def _parse_decimal(val):
    """Безопасно преобразует строку из POST-формы в Decimal."""
    if not val:
        return Decimal('0')
    cleaned = str(val).strip().replace(' ', '').replace(',', '.')
    try:
        num = Decimal(cleaned)
        return num if num >= 0 else Decimal('0')
    except InvalidOperation:
        return Decimal('0')


def _parse_date(val):
    """Безопасно преобразует строку YYYY-MM-DD в объект date или None."""
    if not val:
        return None
    try:
        parts = str(val).strip().split('-')
        if len(parts) == 3:
            return date(int(parts[0]), int(parts[1]), int(parts[2]))
    except (ValueError, TypeError):
        pass
    return None


def build_payments_rows(employees, year, month):
    """
    Формирует ведомость выплат по сотрудникам за выбранный месяц:
    Начислено по табелю + Премия -> НДФЛ (13%) -> Удержания -> К выплате (на руки) -> Аванс и Остаток ЗП.
    """
    days_info, norm_days = get_month_days_info(year, month)
    tabel_rows = build_tabel_rows(employees, year, month, days_info, norm_days)

    payments_qs = SalaryPayment.objects.filter(
        employee__in=employees,
        year=year,
        month=month,
    )
    payments_map = {p.employee_id: p for p in payments_qs}

    rows = []
    totals = {
        'base_accrued': 0,
        'bonus': 0,
        'deduction': 0,
        'net_pay': 0,
        'advance': 0,
        'final': 0,
        'paid': 0,
        'debt': 0,
    }

    for trow in tabel_rows:
        emp_id = trow['id']
        base_accrued = trow['raw_pay']

        payment = payments_map.get(emp_id)
        bonus_amount = payment.bonus_amount if payment else Decimal('0')
        deduction_amount = payment.deduction_amount if payment else Decimal('0')

        # Общая сумма начислений (база для расчёта НДФЛ 13%)
        total_accrued = base_accrued + bonus_amount
        ndfl = round(total_accrued * NDFL_RATE)
        # Удержания вычитаются после НДФЛ
        net_pay = max(round(total_accrued) - ndfl - round(deduction_amount), 0)

        adv_amount = round(payment.advance_amount) if payment else 0
        adv_date = payment.advance_date.strftime('%Y-%m-%d') if (payment and payment.advance_date) else ''
        fin_amount = round(payment.final_amount) if payment else 0
        fin_date = payment.final_date.strftime('%Y-%m-%d') if (payment and payment.final_date) else ''
        comment = payment.comment if payment else ''

        total_paid = adv_amount + fin_amount
        debt = net_pay - total_paid

        if net_pay == 0 and total_paid == 0:
            pay_status = 'empty'
            pay_status_label = 'Нет начислений'
        elif debt <= 0 and total_paid > 0:
            pay_status = 'paid'
            pay_status_label = 'Выплачено'
        elif total_paid > 0:
            pay_status = 'partial'
            pay_status_label = 'Частично'
        else:
            pay_status = 'unpaid'
            pay_status_label = 'Не выплачено'

        totals['base_accrued'] += round(base_accrued)
        totals['bonus'] += round(bonus_amount)
        totals['deduction'] += round(deduction_amount)
        totals['net_pay'] += net_pay
        totals['advance'] += adv_amount
        totals['final'] += fin_amount
        totals['paid'] += total_paid
        totals['debt'] += max(debt, 0)

        rows.append({
            'id': emp_id,
            'tabel_number': trow['tabel_number'],
            'full_name': trow['full_name'],
            'position': trow['position'],
            'department_name': trow['department_name'],
            'base_accrued': round(base_accrued),
            'bonus_amount': round(bonus_amount),
            'deduction_amount': round(deduction_amount),
            'accrued': round(total_accrued),
            'ndfl': ndfl,
            'net_pay': net_pay,
            'advance_amount': adv_amount,
            'advance_date': adv_date,
            'final_amount': fin_amount,
            'final_date': fin_date,
            'comment': comment,
            'total_paid': total_paid,
            'debt': debt,
            'pay_status': pay_status,
            'pay_status_label': pay_status_label,
        })

    return rows, totals


def save_payments_from_post(post_data, employees, year, month):
    """
    Сохраняет премии, удержания, авансы и остатки ЗП из POST-запроса.
    """
    for emp in employees:
        bonus_amount = _parse_decimal(post_data.get(f'bonus_amount_{emp.id}'))
        deduction_amount = _parse_decimal(post_data.get(f'deduction_amount_{emp.id}'))

        adv_amount = _parse_decimal(post_data.get(f'adv_amount_{emp.id}'))
        adv_date = _parse_date(post_data.get(f'adv_date_{emp.id}'))
        fin_amount = _parse_decimal(post_data.get(f'fin_amount_{emp.id}'))
        fin_date = _parse_date(post_data.get(f'fin_date_{emp.id}'))
        comment = post_data.get(f'comment_{emp.id}', '').strip()

        has_any_data = (
            bonus_amount > 0 or deduction_amount > 0
            or adv_amount > 0 or fin_amount > 0 or adv_date or fin_date or comment
        )

        if has_any_data:
            SalaryPayment.objects.update_or_create(
                employee=emp,
                year=year,
                month=month,
                defaults={
                    'bonus_amount': bonus_amount,
                    'deduction_amount': deduction_amount,
                    'advance_amount': adv_amount,
                    'advance_date': adv_date,
                    'final_amount': fin_amount,
                    'final_date': fin_date,
                    'comment': comment,
                },
            )
        else:
            SalaryPayment.objects.filter(
                employee=emp,
                year=year,
                month=month,
            ).delete()



def build_yearly_payments_summary(employees, year):
    """
    Формирует сводную таблицу выплат по всем 12 месяцам выбранного года:
    К выплате (на руки), Выплачено авансов, Выплачено остатков ЗП, Всего выплачено, Долг.
    """
    yearly_rows = []
    year_totals = {
        'net_pay': 0,
        'advance': 0,
        'final': 0,
        'paid': 0,
        'debt': 0,
    }

    for m_num in range(1, 13):
        _, m_totals = build_payments_rows(employees, year, m_num)
        yearly_rows.append({
            'month': m_num,
            'month_name': MONTHS_RU[m_num],
            'net_pay': m_totals['net_pay'],
            'advance': m_totals['advance'],
            'final': m_totals['final'],
            'paid': m_totals['paid'],
            'debt': m_totals['debt'],
        })
        for k in year_totals:
            year_totals[k] += m_totals[k]

    return yearly_rows, year_totals
