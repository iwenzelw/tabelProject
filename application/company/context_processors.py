from .models import CompanySettings


def company_info(request):
    """Делает объект реквизитов организации доступным во всех шаблонах проекта."""
    return {
        'company': CompanySettings.get_solo()
    }
