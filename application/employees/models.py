from django.db import models


class Employee(models.Model):
    DEPARTMENT_CHOICES = [
        #('All_units', 'Все подразделения'),
        ('it', 'IT-отдел'),
        ('DD', 'Отдел Водителей'),
        ('ETD', 'Отдел ИТР'),
        ('logistics', 'Отдел логистики'),
        ('construction', 'Строительство'),
    ]

    STATUS_CHOICES = [
        ('active', 'Работает'),
        ('vacation', 'В отпуске'),
        ('sick', 'На больничном'),
        ('dismissed', 'Уволен'),
    ]

    PAYMENT_TYPE_CHOICES = [
        ('salary', 'Оклад (за месяц)'),
        ('hourly', 'Почасовая (за час)'),
        ('daily', 'Посуточная (за смену/день)'),
    ]

    full_name = models.CharField('ФИО сотрудника', max_length=200)
    tabel_number = models.CharField('Табельный номер', max_length=20, unique=True)
    position = models.CharField('Должность', max_length=150)
    payment_type = models.CharField(
        'Система оплаты',
        max_length=20,
        choices=PAYMENT_TYPE_CHOICES,
        default='salary'
    )
    rate_amount = models.DecimalField(
        'Сумма (₽)',
        max_digits=10,
        decimal_places=2,
        default=0
    )

    email = models.EmailField('Email', blank=True, null=True)
    phone = models.CharField('Телефон', max_length=25, blank=True, null=True)
    created_at = models.DateTimeField('Дата добавления', auto_now_add=True)

    department = models.CharField(
        'Подразделение',
        max_length=50,
        choices=DEPARTMENT_CHOICES,
        default='it'
    )

    status = models.CharField(
        'Текущий статус',
        max_length=20,
        choices=STATUS_CHOICES,
        default='active'
    )


    class Meta:
        verbose_name = 'Сотрудник'
        verbose_name_plural = 'Сотрудники'
        ordering = ['tabel_number']

    def __str__(self):
        return f'{self.full_name} (таб. №{self.tabel_number})'

    def get_initials(self):
        """Возвращает 2 первые буквы для аватара (например, 'ИИ')."""
        parts = self.full_name.split()
        if len(parts) >= 2:
            return f'{parts[0][0]}{parts[1][0]}'.upper()
        return self.full_name[:2].upper()

    def get_formatted_rate(self):
        """Возвращает красивую строку с типом оплаты и суммой для таблицы."""
        amount = f'{int(self.rate_amount):,}'.replace(',',
                                                      ' ') if self.rate_amount % 1 == 0 else f'{self.rate_amount:,.2f}'.replace(
            ',', ' ')
        suffixes = {
            'salary': '₽ (оклад)',
            'hourly': '₽ / час',
            'daily': '₽ / сутки',
        }
        return f'{amount} {suffixes.get(self.payment_type, "₽")}'