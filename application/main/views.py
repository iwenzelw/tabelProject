import calendar
from django.shortcuts import render, redirect
from django.contrib import messages

MONTHS_RU = {
    1: 'Январь', 2: 'Февраль', 3: 'Март', 4: 'Апрель',
    5: 'Май', 6: 'Июнь', 7: 'Июль', 8: 'Август',
    9: 'Сентябрь', 10: 'Октябрь', 11: 'Ноябрь', 12: 'Декабрь'
}

DEPARTMENTS_RU = {
    'all': 'Все подразделения',
    'it': 'IT-отдел',
    'accounting': 'Бухгалтерия',
    'logistics': 'Отдел логистики',
    'hr': 'Отдел кадров',
}


def index(request):
    context = {
        'title': 'Главная — Учёт рабочего времени',
        'current_month_name': 'Декабрь',
        'current_year': 2026,
        'stats': {
            'total': 42,
            'present': 36,
            'vacation': 4,
            'sick': 2,
        }
    }
    return render(request, 'main/index.html', context)


def tabel(request):
    if request.method == 'POST':
        messages.success(request, 'Табель рабочего времени успешно сохранён!')
        return redirect(request.get_full_path())

    try:
        month = int(request.GET.get('month', 12))
        year = int(request.GET.get('year', 2026))
    except ValueError:
        month, year = 12, 2026

    dept_key = request.GET.get('department', 'all')

    _, num_days = calendar.monthrange(year, month)
    days_in_month = []
    for day in range(1, num_days + 1):
        weekday = calendar.weekday(year, month, day)
        days_in_month.append({
            'num': day,
            'is_weekend': weekday >= 5
        })

    context = {
        'title': 'Табель учёта рабочего времени',
        'company_name': 'ООО «Европейский»',
        'department': DEPARTMENTS_RU.get(dept_key, 'Все подразделения'),
        'month_name': MONTHS_RU.get(month, 'Декабрь'),
        'year': year,
        'days_in_month': days_in_month,
        'employees': [],
    }
    return render(request, 'main/tabel.html', context)


def employees(request):
    if request.method == 'POST':
        full_name = request.POST.get('full_name', 'Новый сотрудник')
        messages.success(request, f'Карточка сотрудника «{full_name}» успешно сохранена!')
        return redirect('employees')

    context = {
        'title': 'Сотрудники — Учёт рабочего времени',
        'employees': [],
    }
    return render(request, 'main/employees.html', context)
