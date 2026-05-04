"""
Представления (views) для кредитного конвейера.
Wizard-форма ввода, дашборд инспектора, детали заявки,
генерация договора, AJAX-пересчёт.
"""
import json
from decimal import Decimal

from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required

from .models import CreditApplication
from .forms import (
    PersonalDataForm, FinancialDataForm,
    FamilyDataForm, CreditParamsForm, RateAdjustForm,
)
from .pdn import (
    calculate_family_expenses, calculate_annuity_payment,
    calculate_pdn, build_payment_schedule,
)
from .scoring import calculate_scoring
from .document_gen import generate_contract


# ========================
# WIZARD: Пошаговая форма
# ========================

WIZARD_FORMS = {
    '1': PersonalDataForm,
    '2': FinancialDataForm,
    '3': FamilyDataForm,
    '4': CreditParamsForm,
}

WIZARD_TITLES = {
    '1': 'Персональные данные',
    '2': 'Финансовые данные',
    '3': 'Семейное положение',
    '4': 'Параметры кредита',
}


@login_required
def wizard_step(request, step='1'):
    """Обработка шага wizard-формы."""
    if step not in WIZARD_FORMS:
        return redirect('conveyor:wizard_step', step='1')

    form_class = WIZARD_FORMS[step]
    wizard_data = request.session.get('wizard_data', {})

    if request.method == 'POST':
        form = form_class(request.POST)
        if form.is_valid():
            # Сохраняем данные шага в сессию
            wizard_data[step] = form.cleaned_data

            # Сериализуем даты для сессии
            for key, value in wizard_data[step].items():
                from datetime import date as date_type
                if isinstance(value, date_type):
                    wizard_data[step][key] = value.isoformat()
                elif isinstance(value, Decimal):
                    wizard_data[step][key] = str(value)

            request.session['wizard_data'] = wizard_data
            request.session.modified = True

            next_step = str(int(step) + 1)
            if next_step in WIZARD_FORMS:
                return redirect('conveyor:wizard_step', step=next_step)
            else:
                # Все шаги заполнены — создаём заявку
                return redirect('conveyor:process_application')
        # форма с ошибками — отображаем снова
    else:
        # GET: предзаполняем из сессии если данные есть
        initial = wizard_data.get(step, {})
        form = form_class(initial=initial)

    return render(request, f'conveyor/step{step}.html', {
        'form': form,
        'step': step,
        'prev_step': str(int(step) - 1) if int(step) > 1 else None,
        'total_steps': len(WIZARD_FORMS),
        'step_title': WIZARD_TITLES[step],
        'progress': int(step) / len(WIZARD_FORMS) * 100,
    })


@login_required
def process_application(request):
    """
    Обработка заполненных данных: создание заявки,
    расчёт ПДН и скоринг.
    """
    wizard_data = request.session.get('wizard_data', {})

    # Проверяем, что все шаги заполнены
    if not all(str(s) in wizard_data for s in range(1, 5)):
        return redirect('conveyor:wizard_step', step='1')

    # Собираем данные из всех шагов
    data = {}
    for step_data in wizard_data.values():
        data.update(step_data)

    # Восстанавливаем типы из сессии
    from datetime import date as date_type
    for key in ['birth_date', 'passport_date']:
        if isinstance(data.get(key), str):
            data[key] = date_type.fromisoformat(data[key])

    for key in ['monthly_income', 'spouse_income', 'existing_monthly_payments',
                'credit_amount', 'interest_rate']:
        if isinstance(data.get(key), str):
            data[key] = Decimal(data[key])

    # Убеждаемся, что числовые значения не None
    data.setdefault('spouse_income', Decimal('0'))
    data.setdefault('existing_monthly_payments', Decimal('0'))

    # Расчёты
    family_expenses = calculate_family_expenses(data['family_members'])
    annuity = calculate_annuity_payment(
        data['credit_amount'],
        data['interest_rate'],
        data['credit_term_months']
    )
    pdn_value = calculate_pdn(
        data['monthly_income'],
        data.get('spouse_income', Decimal('0')),
        data.get('existing_monthly_payments', Decimal('0')),
        annuity,
        data.get('has_spouse', False)
    )

    # Скоринг
    scoring_result = calculate_scoring(
        birth_date=data['birth_date'],
        monthly_income=data['monthly_income'],
        pdn_value=pdn_value,
        has_spouse=data.get('has_spouse', False),
        spouse_income=data.get('spouse_income', Decimal('0')),
        family_members=data['family_members'],
    )

    # Создание записи в БД
    application = CreditApplication.objects.create(
        last_name=data['last_name'],
        first_name=data['first_name'],
        patronymic=data.get('patronymic', ''),
        passport_series=data['passport_series'],
        passport_number=data['passport_number'],
        passport_issued_by=data['passport_issued_by'],
        passport_date=data['passport_date'],
        snils=data['snils'],
        inn=data['inn'],
        birth_date=data['birth_date'],
        monthly_income=data['monthly_income'],
        has_spouse=data.get('has_spouse', False),
        spouse_income=data.get('spouse_income', Decimal('0')),
        family_members=data['family_members'],
        children_count=data.get('children_count', 0),
        existing_monthly_payments=data.get(
            'existing_monthly_payments', Decimal('0')
        ),
        credit_amount=data['credit_amount'],
        credit_term_months=data['credit_term_months'],
        interest_rate=data['interest_rate'],
        scoring_score=scoring_result['total_score'],
        pdn_value=pdn_value,
        family_expenses=family_expenses,
        monthly_payment=annuity,
        decision=scoring_result['decision'],
        decision_comment=scoring_result['comment'],
    )

    # Очищаем данные wizard из сессии
    if 'wizard_data' in request.session:
        del request.session['wizard_data']

    return redirect('conveyor:result', pk=application.pk)


@login_required
def result(request, pk):
    """Страница результата скоринга."""
    application = get_object_or_404(CreditApplication, pk=pk)

    # Пересчитываем скоринг для отображения факторов
    scoring_result = calculate_scoring(
        birth_date=application.birth_date,
        monthly_income=application.monthly_income,
        pdn_value=application.pdn_value,
        has_spouse=application.has_spouse,
        spouse_income=application.spouse_income,
        family_members=application.family_members,
    )

    # Определяем цвет ПДН
    pdn = float(application.pdn_value)
    if pdn < 30:
        pdn_color = 'success'
    elif pdn <= 50:
        pdn_color = 'warning'
    else:
        pdn_color = 'danger'

    return render(request, 'conveyor/result.html', {
        'app': application,
        'scoring': scoring_result,
        'pdn_color': pdn_color,
        'pdn_width': min(pdn, 100),
    })


# ========================
# DASHBOARD: АРМ инспектора
# ========================

@login_required
def dashboard(request):
    """Дашборд кредитного инспектора — список всех заявок."""
    applications = CreditApplication.objects.all()

    # Фильтрация по статусу
    status_filter = request.GET.get('status', '')
    if status_filter:
        applications = applications.filter(decision=status_filter)

    # Подготовка данных для отображения
    apps_data = []
    for app in applications:
        pdn = float(app.pdn_value) if app.pdn_value else 0
        if pdn < 30:
            pdn_color = 'success'
        elif pdn <= 50:
            pdn_color = 'warning'
        else:
            pdn_color = 'danger'
        apps_data.append({
            'obj': app,
            'pdn_color': pdn_color,
        })

    return render(request, 'conveyor/dashboard.html', {
        'apps_data': apps_data,
        'status_filter': status_filter,
        'statuses': CreditApplication.Decision.choices,
    })


@login_required
def application_detail(request, pk):
    """Детальная страница заявки с возможностью изменения ставки."""
    application = get_object_or_404(CreditApplication, pk=pk)

    # График платежей
    schedule = build_payment_schedule(
        application.credit_amount,
        application.interest_rate,
        application.credit_term_months
    )

    # Скоринг-факторы
    scoring_result = calculate_scoring(
        birth_date=application.birth_date,
        monthly_income=application.monthly_income,
        pdn_value=application.pdn_value,
        has_spouse=application.has_spouse,
        spouse_income=application.spouse_income,
        family_members=application.family_members,
    )

    # ПДН цвет
    pdn = float(application.pdn_value) if application.pdn_value else 0
    if pdn < 30:
        pdn_color = 'success'
    elif pdn <= 50:
        pdn_color = 'warning'
    else:
        pdn_color = 'danger'

    # Форма изменения ставки
    rate_form = RateAdjustForm(initial={
        'interest_rate': application.interest_rate,
        'decision': application.decision,
        'decision_comment': application.decision_comment,
    })

    if request.method == 'POST':
        rate_form = RateAdjustForm(request.POST)
        if rate_form.is_valid():
            new_rate = rate_form.cleaned_data['interest_rate']
            application.interest_rate = new_rate
            application.decision = rate_form.cleaned_data['decision']
            application.decision_comment = rate_form.cleaned_data.get(
                'decision_comment', ''
            )

            # Пересчёт аннуитета и ПДН
            new_payment = calculate_annuity_payment(
                application.credit_amount, new_rate,
                application.credit_term_months
            )
            application.monthly_payment = new_payment
            application.pdn_value = calculate_pdn(
                application.monthly_income,
                application.spouse_income,
                application.existing_monthly_payments,
                new_payment,
                application.has_spouse,
            )
            application.save()
            return redirect('conveyor:application_detail', pk=pk)

    return render(request, 'conveyor/application_detail.html', {
        'app': application,
        'schedule': schedule,
        'scoring': scoring_result,
        'pdn_color': pdn_color,
        'rate_form': rate_form,
    })


# ========================
# AJAX: Пересчёт графика
# ========================

@login_required
def recalculate_ajax(request):
    """AJAX-эндпоинт пересчёта графика при изменении ставки."""
    try:
        credit_amount = Decimal(request.GET.get('amount', '0'))
        interest_rate = Decimal(request.GET.get('rate', '0'))
        term_months = int(request.GET.get('term', '0'))
        monthly_income = Decimal(request.GET.get('income', '0'))
        spouse_income = Decimal(request.GET.get('spouse_income', '0'))
        existing_payments = Decimal(request.GET.get('existing', '0'))
        has_spouse = request.GET.get('has_spouse', 'false') == 'true'
    except (ValueError, TypeError):
        return JsonResponse({'error': 'Некорректные данные'}, status=400)

    if credit_amount <= 0 or term_months <= 0:
        return JsonResponse({'error': 'Некорректные данные'}, status=400)

    payment = calculate_annuity_payment(credit_amount, interest_rate, term_months)
    pdn = calculate_pdn(
        monthly_income, spouse_income, existing_payments,
        payment, has_spouse
    )
    schedule = build_payment_schedule(credit_amount, interest_rate, term_months)

    return JsonResponse({
        'monthly_payment': str(payment),
        'pdn': str(pdn),
        'schedule': [
            {
                'month': s['month'],
                'payment': str(s['payment']),
                'interest': str(s['interest']),
                'principal': str(s['principal']),
                'balance': str(s['balance']),
            }
            for s in schedule
        ],
    })


# ========================
# ГЕНЕРАЦИЯ ДОГОВОРА
# ========================

@login_required
def download_contract(request, pk):
    """Скачивание кредитного договора в формате .docx."""
    application = get_object_or_404(CreditApplication, pk=pk)

    # Генерируем документ
    buffer = generate_contract(application)

    response = HttpResponse(
        buffer.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument'
                      '.wordprocessingml.document'
    )
    response['Content-Disposition'] = (
        f'attachment; filename="contract_{application.pk}.docx"'
    )
    return response


# ========================
# ГЛАВНАЯ
# ========================

@login_required
def index(request):
    """Главная страница."""
    total = CreditApplication.objects.count()
    approved = CreditApplication.objects.filter(decision='approved').count()
    rejected = CreditApplication.objects.filter(decision='rejected').count()
    manual = CreditApplication.objects.filter(decision='manual').count()
    pending = CreditApplication.objects.filter(decision='pending').count()

    return render(request, 'conveyor/index.html', {
        'total': total,
        'approved': approved,
        'rejected': rejected,
        'manual': manual,
        'pending': pending,
    })
