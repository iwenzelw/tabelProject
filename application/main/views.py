import calendar
from datetime import date
from django.shortcuts import render, redirect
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

DEPARTMENTS_RU = {
    'all': 'Все подразделения',
    'it': 'IT-отдел',
    'DD': 'Отдел Водителей',
    'ETD': 'Отдел ИТР',
    'logistics': 'Отдел логистики',
}

@login_required
def index(request):
    today = date.today()
    active_employees = Employee.objects.exclude(status='dismissed')

    context = {
        'current_month_name': MONTHS_RU.get(today.month, 'Декабрь'),
        'current_year': today.year,
        'stats': {
            'total': active_employees.count(),
            'present': active_employees.filter(status='active').count(),
            'vacation': active_employees.filter(status='vacation').count(),
            'sick': active_employees.filter(status='sick').count(),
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
