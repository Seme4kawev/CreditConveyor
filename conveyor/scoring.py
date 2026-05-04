"""
Скоринговая модель (Scorecard) на основе экспертных весов.
Балльная оценка кредитного риска заёмщика.
"""
from datetime import date
from decimal import Decimal


def calculate_age(birth_date: date) -> int:
    """Вычисление возраста на текущую дату."""
    today = date.today()
    age = today.year - birth_date.year
    if (today.month, today.day) < (birth_date.month, birth_date.day):
        age -= 1
    return age


def score_age(birth_date: date) -> tuple[int, str]:
    """Оценка по возрасту."""
    age = calculate_age(birth_date)
    if age < 18 or age > 65:
        return -20, f'Возраст {age} лет (вне допустимого диапазона)'
    elif 25 <= age <= 45:
        return 20, f'Возраст {age} лет (оптимальный)'
    else:
        return 10, f'Возраст {age} лет (допустимый)'


def score_income(monthly_income: Decimal) -> tuple[int, str]:
    """Оценка по уровню дохода."""
    if monthly_income >= 80000:
        return 25, f'Доход {monthly_income:,.0f} ₽ (высокий)'
    elif monthly_income >= 40000:
        return 15, f'Доход {monthly_income:,.0f} ₽ (средний)'
    else:
        return 5, f'Доход {monthly_income:,.0f} ₽ (низкий)'


def score_pdn(pdn_value: Decimal) -> tuple[int, str]:
    """Оценка по показателю долговой нагрузки."""
    if pdn_value < 30:
        return 30, f'ПДН {pdn_value:.1f}% (низкий)'
    elif pdn_value <= 50:
        return 10, f'ПДН {pdn_value:.1f}% (умеренный)'
    else:
        return -20, f'ПДН {pdn_value:.1f}% (высокий)'


def score_spouse(has_spouse: bool, spouse_income: Decimal) -> tuple[int, str]:
    """Оценка наличия дохода супруга."""
    if has_spouse and spouse_income > 0:
        return 15, f'Доход супруга {spouse_income:,.0f} ₽'
    elif has_spouse:
        return 5, 'Супруг(а) без дохода'
    else:
        return 0, 'Без супруга'


def score_family(family_members: int) -> tuple[int, str]:
    """Оценка по размеру семьи."""
    if family_members <= 3:
        return 10, f'{family_members} чел. в семье'
    elif family_members <= 5:
        return 5, f'{family_members} чел. в семье'
    else:
        return 0, f'{family_members} чел. в семье (большая семья)'


def calculate_scoring(
    birth_date: date,
    monthly_income: Decimal,
    pdn_value: Decimal,
    has_spouse: bool,
    spouse_income: Decimal,
    family_members: int
) -> dict:
    """
    Полная скоринговая оценка.
    Возвращает словарь с общим баллом, решением и деталями.
    """
    factors = []
    total_score = 0

    # Оценка по каждому фактору
    scoring_functions = [
        score_age(birth_date),
        score_income(monthly_income),
        score_pdn(pdn_value),
        score_spouse(has_spouse, spouse_income),
        score_family(family_members),
    ]

    for points, description in scoring_functions:
        total_score += points
        factors.append({
            'description': description,
            'points': points,
        })

    # Определение решения
    if pdn_value > 60:
        decision = 'rejected'
        comment = f'Автоматический отказ: ПДН {pdn_value:.1f}% превышает 60%.'
    elif total_score >= 60:
        decision = 'approved'
        comment = f'Заявка одобрена. Скоринговый балл: {total_score}.'
    elif total_score >= 40:
        decision = 'manual'
        comment = (
            f'Направлено на ручное рассмотрение. '
            f'Скоринговый балл: {total_score}.'
        )
    else:
        decision = 'rejected'
        comment = (
            f'Отказ по результатам скоринга. '
            f'Скоринговый балл: {total_score} (менее 40).'
        )

    return {
        'total_score': total_score,
        'decision': decision,
        'comment': comment,
        'factors': factors,
    }
