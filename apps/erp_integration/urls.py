from django.urls import path
from . import views

app_name = 'erp_integration'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('connections/', views.connections, name='connections'),
    path('sync/', views.sync_data, name='sync'),
    path('mappings/', views.mappings, name='mappings'),
    path('logs/', views.sync_logs, name='logs'),
]
