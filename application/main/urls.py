from django.urls import path
from . import views


app_name = 'main'
urlpatterns = [
    path('', views.index, name='index'),
    path('tabel/', views.tabel, name='tabel'),
    path('payslip/<int:emp_id>/', views.payslip, name='payslip'),

]
