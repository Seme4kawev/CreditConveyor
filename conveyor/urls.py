from django.urls import path
from . import views

app_name = 'conveyor'

urlpatterns = [
    path('', views.index, name='index'),
    path('wizard/<str:step>/', views.wizard_step, name='wizard_step'),
    path('process/', views.process_application, name='process_application'),
    path('result/<int:pk>/', views.result, name='result'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('application/<int:pk>/', views.application_detail,
         name='application_detail'),
    path('application/<int:pk>/contract/', views.download_contract,
         name='download_contract'),
    path('api/recalculate/', views.recalculate_ajax, name='recalculate_ajax'),
]
