from django.urls import path
from . import views

app_name = 'employees'

urlpatterns = [
    path('', views.employees, name='employees'),
    path('delete/<int:emp_id>/', views.delete_employee, name='delete_employee'),
]
