"""
Формы для пошагового wizard-процесса ввода кредитной заявки.
4 шага: персональные данные → финансы → семья → параметры кредита.
"""
from django import forms
from datetime import date
from .validators import (
    validate_snils, validate_inn,
    validate_passport_series, validate_passport_number,
)


class PersonalDataForm(forms.Form):
    """Шаг 1: Персональные данные."""

    last_name = forms.CharField(
        label='Фамилия',
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Иванов',
            'id': 'id_last_name',
        })
    )
    first_name = forms.CharField(
        label='Имя',
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Иван',
            'id': 'id_first_name',
        })
    )
    patronymic = forms.CharField(
        label='Отчество',
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Иванович',
            'id': 'id_patronymic',
        })
    )
    birth_date = forms.DateField(
        label='Дата рождения',
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date',
            'id': 'id_birth_date',
        })
    )
    passport_series = forms.CharField(
        label='Серия паспорта',
        max_length=4,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '7500',
            'maxlength': '4',
            'id': 'id_passport_series',
        })
    )
    passport_number = forms.CharField(
        label='Номер паспорта',
        max_length=6,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '123456',
            'maxlength': '6',
            'id': 'id_passport_number',
        })
    )
    passport_issued_by = forms.CharField(
        label='Кем выдан',
        max_length=300,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'ОВД г. Чита',
            'id': 'id_passport_issued_by',
        })
    )
    passport_date = forms.DateField(
        label='Дата выдачи',
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date',
            'id': 'id_passport_date',
        })
    )
    snils = forms.CharField(
        label='СНИЛС',
        max_length=14,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'XXX-XXX-XXX XX',
            'id': 'id_snils',
            'data-validate': 'snils',
        })
    )
    inn = forms.CharField(
        label='ИНН',
        max_length=12,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '123456789012',
            'maxlength': '12',
            'id': 'id_inn',
            'data-validate': 'inn',
        })
    )

    def clean_snils(self):
        value = self.cleaned_data['snils']
        return validate_snils(value)

    def clean_inn(self):
        value = self.cleaned_data['inn']
        return validate_inn(value)

    def clean_passport_series(self):
        value = self.cleaned_data['passport_series']
        return validate_passport_series(value)

    def clean_passport_number(self):
        value = self.cleaned_data['passport_number']
        return validate_passport_number(value)

    def clean_birth_date(self):
        value = self.cleaned_data['birth_date']
        if value >= date.today():
            raise forms.ValidationError('Дата рождения не может быть в будущем.')
        age = (date.today() - value).days // 365
        if age < 18:
            raise forms.ValidationError('Заёмщик должен быть старше 18 лет.')
        return value


class FinancialDataForm(forms.Form):
    """Шаг 2: Финансовые данные."""

    monthly_income = forms.DecimalField(
        label='Ежемесячный доход (руб.)',
        max_digits=12,
        decimal_places=2,
        min_value=0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': '50000.00',
            'step': '0.01',
            'id': 'id_monthly_income',
        })
    )
    has_spouse = forms.BooleanField(
        label='Есть супруг/супруга',
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input',
            'id': 'id_has_spouse',
        })
    )
    spouse_income = forms.DecimalField(
        label='Доход супруга/супруги (руб.)',
        max_digits=12,
        decimal_places=2,
        min_value=0,
        required=False,
        initial=0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': '0.00',
            'step': '0.01',
            'id': 'id_spouse_income',
        })
    )
    existing_monthly_payments = forms.DecimalField(
        label='Текущие ежемесячные платежи по другим кредитам (руб.)',
        max_digits=12,
        decimal_places=2,
        min_value=0,
        initial=0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': '0.00',
            'step': '0.01',
            'id': 'id_existing_payments',
        })
    )

    def clean(self):
        cleaned = super().clean()
        has_spouse = cleaned.get('has_spouse')
        spouse_income = cleaned.get('spouse_income')
        if not has_spouse:
            cleaned['spouse_income'] = 0
        return cleaned


class FamilyDataForm(forms.Form):
    """Шаг 3: Данные о семье."""

    family_members = forms.IntegerField(
        label='Количество членов семьи (включая заёмщика)',
        min_value=1,
        max_value=20,
        initial=1,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'id': 'id_family_members',
        })
    )
    children_count = forms.IntegerField(
        label='Количество несовершеннолетних детей',
        min_value=0,
        max_value=15,
        initial=0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'id': 'id_children_count',
        })
    )

    def clean(self):
        cleaned = super().clean()
        members = cleaned.get('family_members', 1)
        children = cleaned.get('children_count', 0)
        if children >= members:
            raise forms.ValidationError(
                'Количество детей не может быть больше '
                'или равно количеству членов семьи.'
            )
        return cleaned


class CreditParamsForm(forms.Form):
    """Шаг 4: Параметры кредита."""

    credit_amount = forms.DecimalField(
        label='Сумма кредита (руб.)',
        max_digits=12,
        decimal_places=2,
        min_value=10000,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': '500000.00',
            'step': '1000',
            'id': 'id_credit_amount',
        })
    )
    credit_term_months = forms.IntegerField(
        label='Срок кредита (мес.)',
        min_value=1,
        max_value=360,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': '36',
            'id': 'id_credit_term',
        })
    )
    interest_rate = forms.DecimalField(
        label='Процентная ставка (% годовых)',
        max_digits=5,
        decimal_places=2,
        min_value=0.01,
        max_value=100,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': '15.00',
            'step': '0.01',
            'id': 'id_interest_rate',
        })
    )


class RateAdjustForm(forms.Form):
    """Форма для ручного изменения процентной ставки инспектором."""

    interest_rate = forms.DecimalField(
        label='Новая ставка (% годовых)',
        max_digits=5,
        decimal_places=2,
        min_value=0.01,
        max_value=100,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01',
            'id': 'id_new_rate',
        })
    )
    decision = forms.ChoiceField(
        label='Решение',
        choices=[
            ('approved', 'Одобрить'),
            ('rejected', 'Отказать'),
            ('manual', 'Оставить на рассмотрении'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-select',
            'id': 'id_decision',
        })
    )
    decision_comment = forms.CharField(
        label='Комментарий',
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'id': 'id_comment',
        })
    )
