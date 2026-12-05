from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.views.decorators.http import require_POST
from .models import Employee

@login_required
def employees(request):
    """Список сотрудников, создание и редактирование карточек."""
    if request.method == 'POST':
        emp_id = request.POST.get('employee_id', '').strip()
        full_name = request.POST.get('full_name', '').strip()
        tabel_number = request.POST.get('tabel_number', '').strip()
        position = request.POST.get('position', '').strip()
        department = request.POST.get('department', 'it')
        payment_type = request.POST.get('payment_type', 'salary')
        raw_amount = request.POST.get('rate_amount', '0').replace(' ', '').replace(',', '.')
        rate_amount = raw_amount if raw_amount else '0'
        status = request.POST.get('status', 'active')
        email = request.POST.get('email', '').strip() or None
        phone = request.POST.get('phone', '').strip() or None

        try:
            if emp_id:
                emp = get_object_or_404(Employee, id=emp_id)
                emp.full_name = full_name
                emp.tabel_number = tabel_number
                emp.position = position
                emp.department = department
                emp.payment_type = payment_type
                emp.rate_amount = rate_amount
                emp.status = status
                emp.email = email
                emp.phone = phone
                emp.save()
                messages.success(request, f'Данные сотрудника «{full_name}» обновлены.')
            else:
                Employee.objects.create(
                    full_name=full_name,
                    tabel_number=tabel_number,
                    position=position,
                    department=department,
                    payment_type=payment_type,
                    rate_amount=rate_amount,
                    status=status,
                    email=email,
                    phone=phone,
                )
                messages.success(request, f'Сотрудник «{full_name}» добавлен в базу!')
        except IntegrityError:
            messages.error(request, f'Ошибка: табельный номер «{tabel_number}» уже занят другим сотрудником.')
        except Exception as e:
            messages.error(request, f'Ошибка при сохранении: {e}')

        return redirect('employees:employees')

    now = timezone.now()
    employees_list = Employee.objects.all()
    context = {
        'title': 'Сотрудники — Учёт рабочего времени',
        'employees': employees_list,
        'current_month': now.month,
        'current_year': now.year,
    }
    return render(request, 'employees/employees.html', context)

@login_required
@require_POST
def delete_employee(request, emp_id):
    """Безопасное удаление карточки сотрудника."""
    emp = get_object_or_404(Employee, id=emp_id)
    full_name = emp.full_name
    emp.delete()
    messages.success(request, f'Сотрудник «{full_name}» удалён из базы.')
    return redirect('employees:employees')
