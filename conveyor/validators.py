import re
from django.core.exceptions import ValidationError

def validate_cyrillic(value):
    """Проверка: только кириллица (допускаются пробелы и дефисы для ФИО)"""
    if not re.match(r'^[А-Яа-яЁё\s\-]+$', value):
        raise ValidationError('В данных допускается только кириллица.')

def validate_no_four_identical_digits(value):
    """Проверка: не может быть 4 одинаковых цифры подряд"""
    # Убираем пробелы и дефисы для корректной проверки
    clean_value = str(value).replace(' ', '').replace('-', '')
    if re.search(r'(\d)\1{3}', clean_value):
        raise ValidationError('Не допускается наличие 4 одинаковых цифр подряд.')

def validate_inn(value):
    """Проверка ИНН: только длина (10 или 12) и отсутствие 4 одинаковых цифр"""
    value_str = str(value)
    if not value_str.isdigit() or len(value_str) not in (10, 12):
        raise ValidationError('ИНН должен состоять из 10 или 12 цифр.')
    validate_no_four_identical_digits(value_str)

def validate_snils(value):
    """Проверка СНИЛС: только длина (11) и отсутствие 4 одинаковых цифр"""
    value_str = str(value).replace(' ', '').replace('-', '')
    if not value_str.isdigit() or len(value_str) != 11:
        raise ValidationError('СНИЛС должен состоять из 11 цифр.')
    validate_no_four_identical_digits(value_str)

def validate_passport_number(value):
    """Проверка паспорта (серия и номер): только длина (10) и отсутствие 4 одинаковых цифр"""
    value_str = str(value).replace(' ', '')
    if not value_str.isdigit() or len(value_str) != 10:
        raise ValidationError('Серия и номер паспорта должны состоять из 10 цифр.')
    validate_no_four_identical_digits(value_str)