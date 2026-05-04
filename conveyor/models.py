from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class CreditApplication(models.Model):
    """Модель кредитной заявки физического лица."""

    class Decision(models.TextChoices):
        APPROVED = 'approved', 'Одобрено'
        REJECTED = 'rejected', 'Отказ'
        MANUAL = 'manual', 'Ручное рассмотрение'
        PENDING = 'pending', 'На рассмотрении'

    # === Персональные данные ===
    last_name = models.CharField('Фамилия', max_length=100)
    first_name = models.CharField('Имя', max_length=100)
    patronymic = models.CharField('Отчество', max_length=100, blank=True)

    passport_series = models.CharField('Серия паспорта', max_length=4)
    passport_number = models.CharField('Номер паспорта', max_length=6)
    passport_issued_by = models.CharField('Кем выдан', max_length=300)
    passport_date = models.DateField('Дата выдачи')

    snils = models.CharField('СНИЛС', max_length=14,
                             help_text='Формат: XXX-XXX-XXX XX')
    inn = models.CharField('ИНН', max_length=12,
                           help_text='12 цифр для физического лица')
    birth_date = models.DateField('Дата рождения')

    # === Финансовые данные ===
    monthly_income = models.DecimalField(
        'Ежемесячный доход (руб.)',
        max_digits=12, decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    has_spouse = models.BooleanField('Наличие супруга/супруги', default=False)
    spouse_income = models.DecimalField(
        'Доход супруга/супруги (руб.)',
        max_digits=12, decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)]
    )

    # === Семья ===
    family_members = models.PositiveIntegerField(
        'Количество членов семьи (включая заёмщика)',
        default=1,
        validators=[MinValueValidator(1)]
    )
    children_count = models.PositiveIntegerField(
        'Количество несовершеннолетних детей',
        default=0
    )

    # === Кредитная нагрузка ===
    existing_monthly_payments = models.DecimalField(
        'Текущие ежемесячные платежи по кредитам (руб.)',
        max_digits=12, decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)]
    )

    # === Параметры кредита ===
    credit_amount = models.DecimalField(
        'Сумма кредита (руб.)',
        max_digits=12, decimal_places=2,
        validators=[MinValueValidator(10000)]
    )
    credit_term_months = models.PositiveIntegerField(
        'Срок кредита (мес.)',
        validators=[MinValueValidator(1), MaxValueValidator(360)]
    )
    interest_rate = models.DecimalField(
        'Процентная ставка (% годовых)',
        max_digits=5, decimal_places=2,
        validators=[MinValueValidator(0.01), MaxValueValidator(100)]
    )

    # === Результаты скоринга (заполняются автоматически) ===
    scoring_score = models.IntegerField('Скоринговый балл', null=True, blank=True)
    pdn_value = models.DecimalField(
        'ПДН (%)', max_digits=6, decimal_places=2,
        null=True, blank=True
    )
    family_expenses = models.DecimalField(
        'Расходы на содержание семьи (руб.)',
        max_digits=12, decimal_places=2,
        null=True, blank=True
    )
    monthly_payment = models.DecimalField(
        'Ежемесячный платёж по кредиту (руб.)',
        max_digits=12, decimal_places=2,
        null=True, blank=True
    )
    decision = models.CharField(
        'Решение',
        max_length=10,
        choices=Decision.choices,
        default=Decision.PENDING
    )
    decision_comment = models.TextField('Комментарий к решению', blank=True)

    # === Метаданные ===
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)

    class Meta:
        verbose_name = 'Кредитная заявка'
        verbose_name_plural = 'Кредитные заявки'
        ordering = ['-created_at']

    def __str__(self):
        return f'Заявка #{self.pk} — {self.last_name} {self.first_name}'

    @property
    def full_name(self):
        parts = [self.last_name, self.first_name]
        if self.patronymic:
            parts.append(self.patronymic)
        return ' '.join(parts)

    @property
    def total_income(self):
        """Совокупный доход (заёмщик + супруг)."""
        income = self.monthly_income
        if self.has_spouse and self.spouse_income:
            income += self.spouse_income
        return income
