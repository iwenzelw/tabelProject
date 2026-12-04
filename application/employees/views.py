from django.shortcuts import render, redirect
from django.contrib import messages

# Create your views here.

def employees(request):
    if request.method == 'POST':
        full_name = request.POST.get('full_name', 'Новый сотрудник')
        messages.success(request, f'Карточка сотрудника «{full_name}» успешно сохранена!')
        return redirect('employees:employees')

    context = {
        'title': 'Сотрудники — Учёт рабочего времени',
        'employees': [],
    }
    return render(request, 'employees/employees.html', context)
