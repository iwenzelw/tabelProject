from django.urls import path
from . import views


app_name = 'main'
urlpatterns = [
    path('', views.index, name='index'),
    path('tabel/', views.tabel, name='tabel'),
    path('employees/', views.employees, name='employees'),
]
