"""
Валидаторы документов: СНИЛС, ИНН.
Алгоритмическая проверка контрольных чисел.
"""
import re
from django.core.exceptions import ValidationError


def validate_snils(value: str) -> str:
    """
    Проверка СНИЛС по контрольному числу.
    Формат: XXX-XXX-XXX XX или 11 цифр.
    Алгоритм: сумма произведений первых 9 цифр на обратные
    порядковые номера (9,8,7,...,1). Результат сравнивается
    с контрольным числом (последние 2 цифры).
    """
    digits = re.sub(r'[\s\-]', '', value)
    if not digits.isdigit() or len(digits) != 11:
        raise ValidationError(
            'СНИЛС должен содержать 11 цифр (формат: XXX-XXX-XXX XX).'
        )

    # Первые 9 цифр — основной номер
    number_digits = [int(d) for d in digits[:9]]
    check_digits = int(digits[9:11])

    # Сумма произведений на обратные порядковые номера
    control_sum = sum(
        d * (9 - i) for i, d in enumerate(number_digits)
    )

    # Определяем контрольное число
    if control_sum < 100:
        expected = control_sum
    elif control_sum == 100 or control_sum == 101:
        expected = 0
    else:
        remainder = control_sum % 101
        expected = remainder if remainder < 100 else 0

    if check_digits != expected:
        raise ValidationError(
            'Неверное контрольное число СНИЛС. Проверьте правильность ввода.'
        )

    return digits


def validate_inn(value: str) -> str:
    """
    Проверка ИНН физического лица (12 цифр).
    Расчёт 11-й и 12-й контрольных цифр по весовым коэффициентам.
    """
    digits = re.sub(r'[\s\-]', '', value)
    if not digits.isdigit() or len(digits) != 12:
        raise ValidationError(
            'ИНН физического лица должен содержать 12 цифр.'
        )

    inn_digits = [int(d) for d in digits]

    # Весовые коэффициенты для расчёта 11-й цифры (n1)
    weights_11 = [7, 2, 4, 10, 3, 5, 9, 4, 6, 8]
    n1 = sum(inn_digits[i] * weights_11[i] for i in range(10)) % 11
    if n1 > 9:
        n1 = 0

    # Весовые коэффициенты для расчёта 12-й цифры (n2)
    weights_12 = [3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8]
    n2 = sum(inn_digits[i] * weights_12[i] for i in range(11)) % 11
    if n2 > 9:
        n2 = 0

    if inn_digits[10] != n1 or inn_digits[11] != n2:
        raise ValidationError(
            'Неверное контрольное число ИНН. Проверьте правильность ввода.'
        )

    return digits


def validate_passport_series(value: str) -> str:
    """Проверка серии паспорта: 4 цифры."""
    digits = re.sub(r'\s', '', value)
    if not digits.isdigit() or len(digits) != 4:
        raise ValidationError('Серия паспорта должна содержать 4 цифры.')
    return digits


def validate_passport_number(value: str) -> str:
    """Проверка номера паспорта: 6 цифр."""
    digits = re.sub(r'\s', '', value)
    if not digits.isdigit() or len(digits) != 6:
        raise ValidationError('Номер паспорта должен содержать 6 цифр.')
    return digits
