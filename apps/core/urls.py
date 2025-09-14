"""
URLs pour les vues core de PTDL
"""
from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('docs/<str:filename>/', views.render_markdown_doc, name='render_markdown_doc'),
    path('offline/', views.offline_view, name='offline'),
]
