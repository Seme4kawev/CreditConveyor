from django.contrib import admin
from .models import CreditApplication


@admin.register(CreditApplication)
class CreditApplicationAdmin(admin.ModelAdmin):
    list_display = [
        'pk', 'last_name', 'first_name', 'credit_amount',
        'interest_rate', 'pdn_value', 'scoring_score',
        'decision', 'created_at',
    ]
    list_filter = ['decision', 'created_at']
    search_fields = ['last_name', 'first_name', 'snils', 'inn']
    readonly_fields = [
        'scoring_score', 'pdn_value', 'family_expenses',
        'monthly_payment', 'created_at', 'updated_at',
    ]
    fieldsets = [
        ('Персональные данные', {
            'fields': [
                'last_name', 'first_name', 'patronymic',
                'birth_date', 'passport_series', 'passport_number',
                'passport_issued_by', 'passport_date',
                'snils', 'inn',
            ]
        }),
        ('Финансы', {
            'fields': [
                'monthly_income', 'has_spouse', 'spouse_income',
                'existing_monthly_payments',
            ]
        }),
        ('Семья', {
            'fields': ['family_members', 'children_count']
        }),
        ('Параметры кредита', {
            'fields': [
                'credit_amount', 'credit_term_months', 'interest_rate',
            ]
        }),
        ('Результаты', {
            'fields': [
                'scoring_score', 'pdn_value', 'family_expenses',
                'monthly_payment', 'decision', 'decision_comment',
            ]
        }),
        ('Метаданные', {
            'fields': ['created_at', 'updated_at'],
            'classes': ['collapse'],
        }),
    ]
