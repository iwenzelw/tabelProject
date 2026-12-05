import calendar
from datetime import date
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from application.employees.models import Employee
from .models import TimeRecord
from application.company.models import CompanySettings


MONTHS_RU = {
    1: 'Январь', 2: 'Февраль', 3: 'Март', 4: 'Апрель',
    5: 'Май', 6: 'Июнь', 7: 'Июль', 8: 'Август',
    9: 'Сентябрь', 10: 'Октябрь', 11: 'Ноябрь', 12: 'Декабрь'
}

YEARS_RU = {
    2026: '2026',
    2027: '2027',
    2028: '2028',
    2029: '2029',
}

# Только реальные отделы компании (пункт "Все подразделения" уже есть в шаблонах с value="all")
DEPARTMENTS_RU = {
    k: v for k, v in Employee.DEPARTMENT_CHOICES if k != 'All_units'
}


@login_required
def index(request):
    """Главная страница с реальной статистикой сотрудников на сегодня."""
    today = date.today()
    active_employees = Employee.objects.exclude(status='dismissed')

    # Проверяем отметки в табеле конкретно на сегодняшнюю дату
    today_records = {
        rec.employee_id: rec.code.strip().upper()
        for rec in TimeRecord.objects.filter(employee__in=active_employees, date=today)
    }

    total_count = active_employees.count()
    present_count = 0
    vacation_count = 0
    sick_count = 0

    for emp in active_employees:
        code_today = today_records.get(emp.id)
        if code_today == 'ОТ' or (not code_today and emp.status == 'vacation'):
            vacation_count += 1
        elif code_today == 'Б' or (not code_today and emp.status == 'sick'):
            sick_count += 1
        else:
            present_count += 1

    context = {
        'current_month_name': MONTHS_RU.get(today.month, 'Декабрь'),
        'current_month': today.month,
        'current_year': today.year,
        'months_list': MONTHS_RU.items(),
        'years_list': YEARS_RU.items(),
        'departments_list': DEPARTMENTS_RU.items(),
        'stats': {
            'total': total_count,
            'present': present_count,
            'vacation': vacation_count,
            'sick': sick_count,
        }
    }
    return render(request, 'main/index.html', context)


@login_required
def tabel(request):
    try:
        month = int(request.GET.get('month', date.today().month))
        year = int(request.GET.get('year', date.today().year))
    except ValueError:
        month, year = date.today().month, date.today().year

    dept_key = request.GET.get('department', 'all')

    if request.method == 'POST':
        saved_count = 0
        for key, value in request.POST.items():
            if key.startswith('cell_'):
                parts = key.split('_')
                if len(parts) == 3:
                    emp_id, day_num = int(parts[1]), int(parts[2])
                    clean_val = value.strip().upper()
                    record_date = date(year, month, day_num)
                    if clean_val:
                        TimeRecord.objects.update_or_create(
                            employee_id=emp_id,
                            date=record_date,
                            defaults={'code': clean_val}
                        )
                        saved_count += 1
                    else:
                        # Если ячейку очистили вручную — удаляем старую запись из БД
                        TimeRecord.objects.filter(employee_id=emp_id, date=record_date).delete()
        messages.success(request, f'Табель успешно сохранён (обновлено ячеек: {saved_count})!')
        return redirect(request.get_full_path())

    _, num_days = calendar.monthrange(year, month)
    days_in_month = []
    norm_days = 0

    for day in range(1, num_days + 1):
        weekday = calendar.weekday(year, month, day)
        is_wknd = weekday >= 5
        if not is_wknd:
            norm_days += 1
        days_in_month.append({
            'num': day,
            'is_weekend': is_wknd
        })

    qs = Employee.objects.exclude(status='dismissed')
    if dept_key != 'all' and dept_key in DEPARTMENTS_RU:
        qs = qs.filter(department=dept_key)

    records = TimeRecord.objects.filter(
        employee__in=qs,
        date__year=year,
        date__month=month
    )
    records_map = {(rec.employee_id, rec.date.day): rec for rec in records}

    employees_data = []
    for emp in qs:
        emp_days = []
        total_days = 0
        total_hours = 0.0

        for d_info in days_in_month:
            day_num = d_info['num']
            is_wknd = d_info['is_weekend']
            rec = records_map.get((emp.id, day_num))

            if rec:
                val = rec.code
                hours = float(rec.hours)
            else:
                val = ''
                hours = 0.0

            if hours > 0:
                total_days += 1
                total_hours += hours

            emp_days.append({
                'day': day_num,
                'is_weekend': is_wknd,
                'value': val,
                'code': val.upper(),
            })

        rate_amount = float(emp.rate_amount)
        if emp.payment_type == 'salary':
            total_pay = (rate_amount / norm_days) * total_days if norm_days > 0 else 0
        elif emp.payment_type == 'hourly':
            total_pay = rate_amount * total_hours
        elif emp.payment_type == 'daily':
            total_pay = rate_amount * total_days
        else:
            total_pay = 0

        employees_data.append({
            'id': emp.id,
            'full_name': emp.full_name,
            'position': emp.position,
            'tabel_number': emp.tabel_number,
            'status': emp.status,
            'payment_type': emp.payment_type,
            'rate_amount': str(emp.rate_amount),
            'rate_display': emp.get_formatted_rate(),
            'days': emp_days,
            'total_days': total_days,
            'total_hours': int(total_hours) if total_hours.is_integer() else round(total_hours, 1),
            'total_pay': f'{round(total_pay):,}'.replace(',', ' '),
        })


    context = {
        'company': CompanySettings.get_solo(),
        'department': DEPARTMENTS_RU.get(dept_key, 'Все подразделения'),
        'month_name': MONTHS_RU.get(month, 'Декабрь'),
        'year': year,
        'selected_month': month,
        'selected_year': year,
        'selected_dept': dept_key,
        'months_list': MONTHS_RU.items(),
        'years_list': YEARS_RU.items(),
        'departments_list': DEPARTMENTS_RU.items(),
        'norm_days': norm_days,
        'days_in_month': days_in_month,
        'employees': employees_data,

    }
    return render(request, 'main/tabel.html', context)

@login_required
def payslip(request, emp_id):
    """Расчётный лист (квиток) по зарплате сотрудника за выбранный месяц."""
    emp = get_object_or_404(Employee, id=emp_id)

    try:
        month = int(request.GET.get('month', date.today().month))
        year = int(request.GET.get('year', date.today().year))
    except ValueError:
        month, year = date.today().month, date.today().year

    # Считаем норму рабочих дней в выбранном месяце
    _, num_days = calendar.monthrange(year, month)
    norm_days = sum(1 for day in range(1, num_days + 1) if calendar.weekday(year, month, day) < 5)

    # Получаем все записи табеля сотрудника за выбранный месяц
    records = TimeRecord.objects.filter(
        employee=emp,
        date__year=year,
        date__month=month
    )

    worked_days = 0
    worked_hours = 0.0
    vacation_days = 0
    sick_days = 0
    trip_days = 0
    absent_days = 0

    for rec in records:
        code = rec.code.strip().upper()
        hrs = float(rec.hours)
        if hrs > 0:
            worked_days += 1
            worked_hours += hrs
        elif code == 'ОТ':
            vacation_days += 1
        elif code == 'Б':
            sick_days += 1
        elif code == 'К':
            trip_days += 1
        elif code in ('НН', 'ПР'):
            absent_days += 1

    # Расчёт начисленной суммы (Gross)
    rate_amount = float(emp.rate_amount)
    if emp.payment_type == 'salary':
        accrued = (rate_amount / norm_days) * worked_days if norm_days > 0 else 0
        calc_formula = f'{round(rate_amount):,} ₽ / {norm_days} раб. дн. × {worked_days} дн.'.replace(',', ' ')
    elif emp.payment_type == 'hourly':
        accrued = rate_amount * worked_hours
        calc_formula = f'{round(rate_amount):,} ₽/час × {worked_hours:g} ч.'.replace(',', ' ')
    elif emp.payment_type == 'daily':
        accrued = rate_amount * worked_days
        calc_formula = f'{round(rate_amount):,} ₽/сутки × {worked_days} дн.'.replace(',', ' ')
    else:
        accrued = 0
        calc_formula = '—'

    accrued = round(accrued, 2)
    ndfl = round(accrued * 0.13)  # НДФЛ 13% округляется до целых рублей по НК РФ
    net_pay = round(accrued - ndfl, 2)

    def fmt_money(val):
        return f'{val:,.2f}'.replace(',', ' ').replace('.', ',')

    context = {
        'emp': emp,
        'month': month,
        'year': year,
        'month_name': MONTHS_RU.get(month, 'Декабрь'),
        'norm_days': norm_days,
        'worked_days': worked_days,
        'worked_hours': int(worked_hours) if worked_hours.is_integer() else round(worked_hours, 1),
        'vacation_days': vacation_days,
        'sick_days': sick_days,
        'trip_days': trip_days,
        'absent_days': absent_days,
        'calc_formula': calc_formula,
        'accrued_fmt': fmt_money(accrued),
        'ndfl_fmt': fmt_money(ndfl),
        'net_pay_fmt': fmt_money(net_pay),
    }
    return render(request, 'main/payslip.html', context)

