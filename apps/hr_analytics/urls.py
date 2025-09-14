from django.urls import path
from . import views

app_name = 'hr_analytics'

urlpatterns = [
    # Dashboard principal
    path('', views.hr_dashboard, name='dashboard'),
    
    # Vue rapports RH (génération, consultation, archives, filtres, export)
    path('rapport/', views.rapport_mensuel_view, name='rapport_mensuel'),
    path('rapport_generation/', views.rapport_generation_view, name='rapport_generation'),
    
    # APIs pour données
    path('api/team-metrics/', views.team_metrics_api, name='team_metrics_api'),
    path('api/burnout-analysis/', views.burnout_analysis_api, name='burnout_analysis_api'),
    path('api/recommendations/', views.recommendations_api, name='recommendations_api'),
    path('api/performance-trends/', views.performance_trends_api, name='performance_trends_api'),
    
    # Pages spécialisées
    path('workload-analysis/', views.workload_analysis, name='workload_analysis'),
    path('team-comparison/', views.team_comparison, name='team_comparison'),
    path('settings/', views.settings_view, name='settings'),
]

