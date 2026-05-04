import re
from datetime import date
from django import forms
from django.core.exceptions import ValidationError

# ==========================================
# КАСТОМНЫЕ ВАЛИДАТОРЫ
# ==========================================

def validate_cyrillic(value):
    """Только кириллица (допускаются пробелы, дефисы и точки)"""
    if value and not re.match(r'^[А-Яа-яЁё\s\-.,]+$', str(value)):
        raise ValidationError('В данных допускается только кириллица.')

def validate_no_four_identical_digits(value):
    """Проверка: не может быть 4 одинаковых цифры подряд"""
    clean_value = str(value).replace(' ', '').replace('-', '')
    if re.search(r'(\d)\1{3}', clean_value):
        raise ValidationError('Не допускается наличие 4 одинаковых цифр подряд.')

def validate_inn_custom(value):
    """ИНН: только проверка по длине (10 или 12) и отсутствие 4 одинаковых цифр"""
    value_str = str(value).strip()
    if not value_str.isdigit() or len(value_str) not in (10, 12):
        raise ValidationError('ИНН должен состоять из 10 или 12 цифр.')
    validate_no_four_identical_digits(value_str)

def validate_snils_custom(value):
    """СНИЛС: только проверка по длине (11) и отсутствие 4 одинаковых цифр"""
    value_str = str(value).replace(' ', '').replace('-', '')
    if not value_str.isdigit() or len(value_str) != 11:
        raise ValidationError('СНИЛС должен состоять из 11 цифр.')
    validate_no_four_identical_digits(value_str)

def validate_passport_series_custom(value):
    """Серия паспорта: длина (4) и отсутствие 4 одинаковых цифр"""
    value_str = str(value).replace(' ', '')
    if not value_str.isdigit() or len(value_str) != 4:
        raise ValidationError('Серия паспорта должна состоять из 4 цифр.')
    validate_no_four_identical_digits(value_str)

def validate_passport_number_custom(value):
    """Номер паспорта: длина (6) и отсутствие 4 одинаковых цифр"""
    value_str = str(value).replace(' ', '')
    if not value_str.isdigit() or len(value_str) != 6:
        raise ValidationError('Номер паспорта должен состоять из 6 цифр.')
    validate_no_four_identical_digits(value_str)


# ==========================================
# WIZARD ФОРМЫ (ШАГИ КОНВЕЙЕРА)
# ==========================================

class PersonalDataForm(forms.Form):
    """ Шаг 1: Личные данные. """
    last_name = forms.CharField(
        label='Фамилия',
        max_length=100,
        validators=[validate_cyrillic],
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Иванов',
            'id': 'id_last_name',
        })
    )
    first_name = forms.CharField(
        label='Имя',
        max_length=100,
        validators=[validate_cyrillic],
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
        validators=[validate_cyrillic],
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
        validators=[validate_passport_series_custom],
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
        validators=[validate_passport_number_custom],
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '123456',
            'maxlength': '6',
            'id': 'id_passport_number',
        })
    )
    passport_issued_by = forms.CharField(
        label='Кем выдан паспорт',
        max_length=300,
        validators=[validate_cyrillic],
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'УМВД г. Москвы',
            'id': 'id_passport_issued_by',
        })
    )
    passport_date = forms.DateField(
        label='Дата выдачи паспорта',
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date',
            'id': 'id_passport_date',
        })
    )
    snils = forms.CharField(
        label='СНИЛС',
        max_length=14,
        validators=[validate_snils_custom],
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
        validators=[validate_inn_custom],
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '123456789012',
            'maxlength': '12',
            'id': 'id_inn',
            'data-validate': 'inn',
        })
    )

    def clean_birth_date(self):
        value = self.cleaned_data.get('birth_date')
        if value:
            if value >= date.today():
                raise forms.ValidationError('Дата рождения не может быть в будущем.')
            age = (date.today() - value).days // 365
            if age < 18:
                raise forms.ValidationError('Возраст должен быть не менее 18 лет.')
        return value

    def clean(self):
        """ Комплексная проверка дат паспорта """
        cleaned_data = super().clean()
        birth_date = cleaned_data.get('birth_date')
        passport_date = cleaned_data.get('passport_date')

        if birth_date and passport_date:
            today = date.today()

            if passport_date > today:
                self.add_error('passport_date', 'Дата выдачи паспорта не может быть в будущем.')

            if passport_date <= today and birth_date <= today:
                # 1. Возраст на момент выдачи паспорта
                age_at_issue = passport_date.year - birth_date.year - ((passport_date.month, passport_date.day) < (birth_date.month, birth_date.day))

                if age_at_issue < 14:
                    self.add_error('passport_date', 'Паспорт не может быть выдан до достижения 14 лет.')

                # 2. Текущий возраст человека
                current_age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))

                # 3. Проверка на просроченность по законам РФ (смена в 20 и 45 лет)
                if current_age >= 20 and age_at_issue < 20:
                    self.add_error('passport_date', 'Паспорт просрочен. Требуется замена по достижении 20 лет.')
                if current_age >= 45 and age_at_issue < 45:
                    self.add_error('passport_date', 'Паспорт просрочен. Требуется замена по достижении 45 лет.')

        return cleaned_data


class FinancialDataForm(forms.Form):
    """ Шаг 2: Финансовые данные. """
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
        label='Состоит в браке',
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input',
            'id': 'id_has_spouse',
        })
    )
    spouse_income = forms.DecimalField(
        label='Доход супруга/и (руб.)',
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
        label='Существующие кредитные платежи (руб.)',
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
        if not has_spouse:
            cleaned['spouse_income'] = 0
        return cleaned


class FamilyDataForm(forms.Form):
    """ Шаг 3: Данные о семье. """
    family_members = forms.IntegerField(
        label='Количество членов семьи',
        min_value=1,
        max_value=20,
        initial=1,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'id': 'id_family_members',
        })
    )
    children_count = forms.IntegerField(
        label='Количество детей',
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
                'Количество детей не может быть больше или равно количеству членов семьи.'
            )
        return cleaned


class CreditParamsForm(forms.Form):
    """ Шаг 4: Параметры кредита. """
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
        label='Процентная ставка (%)',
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
    """ Форма корректировки ставки (для инспектора). """
    interest_rate = forms.DecimalField(
        label='Новая процентная ставка (%)',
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
            ('manual', 'Ручное рассмотрение'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-select',
            'id': 'id_decision',
        })
    )
    decision_comment = forms.CharField(
        label='Комментарий к решению',
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'id': 'id_comment',
        })
    )