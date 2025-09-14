from django.urls import path
from .views import admin_sections_guide

urlpatterns = [
    path('admin-sections-guide/', admin_sections_guide, name='admin_sections_guide'),
]
