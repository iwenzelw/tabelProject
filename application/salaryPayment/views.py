from django.contrib import messages
from django.shortcuts import redirect, render

from application.main import services as main_services
from application.main import services as payment_services


def payments(request):
    """Ведомость выплат сотрудникам за выбранный месяц (аванс и остаток ЗП)."""
    year, month, dept_key = main_services.get_period_from_request(request, default_dept='all')
    employees_qs = main_services.get_active_employees(dept_key)

    if request.method == 'POST':
        payment_services.save_payments_from_post(request.POST, employees_qs, year, month)
        messages.success(request, 'Ведомость выплат успешно сохранена!')
        return redirect(f"{request.path}?month={month}&year={year}&department={dept_key}")

    payment_rows, month_totals = payment_services.build_payments_rows(employees_qs, year, month)

    context = {
        **main_services.get_common_filter_context(year, month, dept_key),
        'payment_rows': payment_rows,
        'month_totals': month_totals,
    }
    return render(request, 'payments/payments.html', context)


def payments_summary(request):
    """Отдельная страница: сводная таблица выплат по всем 12 месяцам за выбранный год."""
    year, month, dept_key = main_services.get_period_from_request(request, default_dept='all')
    employees_qs = main_services.get_active_employees(dept_key)

    yearly_rows, year_totals = payment_services.build_yearly_payments_summary(employees_qs, year)

    context = {
        **main_services.get_common_filter_context(year, month, dept_key),
        'yearly_rows': yearly_rows,
        'year_totals': year_totals,
    }
    return render(request, 'payments/payments_summary.html', context)
