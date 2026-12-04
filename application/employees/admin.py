from django.contrib import admin
from .models import Employee

from django.contrib import admin
from .models import Employee


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = (
        'tabel_number',
        'full_name',
        'position',
        'department',
        'payment_type',
        'rate_amount',
        'phone',
        'status',
    )
    list_filter = ('department', 'payment_type', 'status')
    search_fields = ('full_name', 'tabel_number', 'phone')


