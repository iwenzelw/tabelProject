from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from application.employees.models import Employee
from . import services


def index(request):
    """Главная страница (дашборд со сводкой по кадрам и быстрым переходом к табелю)."""
    year, month, dept_key = services.get_period_from_request(request, default_dept='all')

    context = {
        **services.get_common_filter_context(year, month, dept_key),
        'stats': services.build_dashboard_stats(),
    }
    return render(request, 'main/index.html', context)


def tabel(request):
    """Страница ведения табеля учёта рабочего времени (форма Т-13)."""
    year, month, dept_key = services.get_period_from_request(request, default_dept='all')
    days_info, norm_days = services.get_month_days_info(year, month)
    employees_qs = services.get_active_employees(dept_key)

    # Сохранение изменений при отправке формы табеля
    if request.method == 'POST':
        services.save_tabel_from_post(request.POST, employees_qs, year, month, len(days_info))
        messages.success(request, 'Табель успешно сохранён!')
        return redirect(f"{request.path}?month={month}&year={year}&department={dept_key}")

    employees_rows = services.build_tabel_rows(employees_qs, year, month, days_info, norm_days)

    context = {
        **services.get_common_filter_context(year, month, dept_key),
        'days_in_month': days_info,
        'norm_days': norm_days,
        'employees': employees_rows,
    }
    return render(request, 'main/tabel.html', context)


def payslip(request, emp_id):
    """Расчётный листок (квиток) конкретного сотрудника за выбранный месяц."""
    employee = get_object_or_404(Employee, id=emp_id)
    year, month, _ = services.get_period_from_request(request)
    payslip_data = services.build_payslip_data(employee, year, month)

    context = {
        **services.get_common_filter_context(year, month, employee.department),
        'emp': employee,
        **payslip_data,
    }
    return render(request, 'main/payslip.html', context)
