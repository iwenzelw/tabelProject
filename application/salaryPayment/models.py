from django.db import models

from application.employees.models import Employee


# Create your models here.
class SalaryPayment(models.Model):
    """Ведомость выплат сотруднику за месяц (аванс и окончательный расчёт ЗП)."""
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='salary_payments',
        verbose_name='Сотрудник',
    )
    year = models.PositiveIntegerField('Год')
    month = models.PositiveIntegerField('Месяц')

    advance_amount = models.DecimalField(
        'Сумма аванса (₽)', max_digits=10, decimal_places=2, default=0
    )
    advance_date = models.DateField('Дата получения аванса', null=True, blank=True)

    final_amount = models.DecimalField(
        'Остаток ЗП (₽)', max_digits=10, decimal_places=2, default=0
    )
    final_date = models.DateField('Дата получения остатка ЗП', null=True, blank=True)

    bonus_amount = models.DecimalField(
        'Премия (₽)', max_digits=10, decimal_places=2, default=0
    )
    deduction_amount = models.DecimalField(
        'Удержания (₽)', max_digits=10, decimal_places=2, default=0
    )


    comment = models.CharField('Примечание', max_length=255, blank=True, default='')
    updated_at = models.DateTimeField('Обновлено', auto_now=True)

    class Meta:
        verbose_name = 'Выплата зарплаты'
        verbose_name_plural = 'Выплаты зарплаты'
        unique_together = ('employee', 'year', 'month')
        ordering = ['employee__tabel_number', 'employee__full_name']

    def __str__(self):
        return f"{self.employee.full_name} — {self.month:02d}.{self.year}"

    @property
    def total_paid(self):
        return self.advance_amount + self.final_amount
