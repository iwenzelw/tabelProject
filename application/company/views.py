from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import CompanySettings

@login_required
def company_settings(request):
    settings_obj = CompanySettings.get_solo()

    if request.method == 'POST':
        settings_obj.company_name = request.POST.get('company_name', '').strip() or 'ООО «Название компании»'
        settings_obj.inn = request.POST.get('inn', '').strip()
        settings_obj.director_position = request.POST.get('director_position', '').strip()
        settings_obj.director_name = request.POST.get('director_name', '').strip()
        settings_obj.responsible_position = request.POST.get('responsible_position', '').strip()
        settings_obj.responsible_name = request.POST.get('responsible_name', '').strip()
        settings_obj.save()
        messages.success(request, 'Реквизиты организации успешно сохранены!')
        return redirect('company:settings')

    context = {
        'company': settings_obj,
    }
    return render(request, 'company/settings.html', context)
