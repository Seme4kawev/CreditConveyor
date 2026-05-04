"""
Модуль расчёта ПДН (Показатель долговой нагрузки).
Прожиточный минимум 2025 г. — 17 733 руб./чел.
Аннуитетный способ погашения.
"""
from decimal import Decimal, ROUND_HALF_UP


# Прожиточный минимум на душу населения (2025 г., РФ)
LIVING_WAGE = Decimal('17733.00')


def calculate_family_expenses(family_members: int) -> Decimal:
    """
    Расходы на содержание семьи.
    = прожиточный минимум × кол-во членов семьи
    """
    return LIVING_WAGE * family_members


def calculate_annuity_payment(
    credit_amount: Decimal,
    annual_rate: Decimal,
    term_months: int
) -> Decimal:
    """
    Аннуитетный ежемесячный платёж.
    P = S × [r(1+r)^n / ((1+r)^n - 1)]
    где S = сумма, r = месячная ставка, n = срок в месяцах.
    """
    if annual_rate <= 0:
        # Беспроцентный кредит
        return (credit_amount / term_months).quantize(
            Decimal('0.01'), rounding=ROUND_HALF_UP
        )

    monthly_rate = annual_rate / Decimal('100') / Decimal('12')
    factor = (1 + monthly_rate) ** term_months
    payment = credit_amount * (monthly_rate * factor) / (factor - 1)
    return payment.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def calculate_pdn(
    monthly_income: Decimal,
    spouse_income: Decimal,
    existing_payments: Decimal,
    new_payment: Decimal,
    has_spouse: bool = False
) -> Decimal:
    """
    ПДН = (существующие_платежи + новый_платёж) / совокупный_доход × 100%.
    """
    total_income = monthly_income
    if has_spouse and spouse_income:
        total_income += spouse_income

    if total_income <= 0:
        return Decimal('100.00')

    total_payments = existing_payments + new_payment
    pdn = (total_payments / total_income) * Decimal('100')
    return pdn.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def build_payment_schedule(
    credit_amount: Decimal,
    annual_rate: Decimal,
    term_months: int
) -> list[dict]:
    """
    Формирование графика аннуитетных платежей.
    Возвращает список словарей с разбивкой:
    номер, дата, платёж, проценты, основной долг, остаток.
    """
    schedule = []
    monthly_rate = annual_rate / Decimal('100') / Decimal('12')
    payment = calculate_annuity_payment(credit_amount, annual_rate, term_months)
    balance = credit_amount

    for month in range(1, term_months + 1):
        interest_part = (balance * monthly_rate).quantize(
            Decimal('0.01'), rounding=ROUND_HALF_UP
        )
        principal_part = payment - interest_part

        # Последний платёж — корректировка остатка
        if month == term_months:
            principal_part = balance
            payment = principal_part + interest_part

        balance -= principal_part

        schedule.append({
            'month': month,
            'payment': payment,
            'interest': interest_part,
            'principal': principal_part,
            'balance': max(balance, Decimal('0.00')),
        })

    return schedule
