from django.db import models


class CompanySettings(models.Model):
    company_name = models.CharField(
        'Название организации',
        max_length=255,
        default='ООО «Европейский»'
    )
    inn = models.CharField(
        'ИНН / КПП',
        max_length=30,
        blank=True,
        default=''
    )
    director_position = models.CharField(
        'Должность руководителя',
        max_length=150,
        default='Генеральный директор'
    )
    director_name = models.CharField(
        'ФИО руководителя (для подписи)',
        max_length=200,
        blank=True,
        default=''
    )
    responsible_position = models.CharField(
        'Должность ответственного за табель',
        max_length=150,
        default='Специалист отдела кадров'
    )
    responsible_name = models.CharField(
        'ФИО ответственного',
        max_length=200,
        blank=True,
        default=''
    )

    class Meta:
        verbose_name = 'Реквизиты организации'
        verbose_name_plural = 'Реквизиты организации'

    def __str__(self):
        return self.company_name

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj
