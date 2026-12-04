from django.db import models
from application.employees.models import Employee


class TimeRecord(models.Model):
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='time_records',
        verbose_name='Сотрудник'
    )
    date = models.DateField('Дата')
    code = models.CharField(
        'Отметка / Часы',
        max_length=5,
        default='8',
        help_text='Количество часов (например, 8) или буквенный код (В, ОТ, Б, К, НН)'
    )
    hours = models.DecimalField(
        'Отработано часов',
        max_digits=4,
        decimal_places=2,
        default=0
    )

    class Meta:
        verbose_name = 'Запись табеля'
        verbose_name_plural = 'Записи табеля'
        unique_together = ('employee', 'date')
        ordering = ['date', 'employee__full_name']

    def __str__(self):
        return f'{self.employee.full_name} — {self.date}: {self.code}'

    def save(self, *args, **kwargs):
        """Автоматически извлекает число часов из кода, если введено число (например, '8' или '7.5')."""
        val = str(self.code).strip().replace(',', '.')
        try:
            self.hours = float(val)
        except ValueError:
            self.hours = 0
        super().save(*args, **kwargs)
