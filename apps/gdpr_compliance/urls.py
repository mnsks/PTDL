from django.urls import path
from . import views

app_name = 'gdpr_compliance'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('consent/', views.consent_management, name='consent'),
    path('requests/', views.data_requests, name='requests'),
    path('export/<str:token>/', views.download_export, name='download_export'),
]
