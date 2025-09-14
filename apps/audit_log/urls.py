from django.urls import path
from . import views

app_name = 'audit_log'

urlpatterns = [
    path('', views.audit_list, name='list'),
    path('object/<int:content_type_id>/<int:object_id>/', views.object_audit_history, name='object_history'),
]
