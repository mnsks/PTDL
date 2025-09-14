from django.urls import path

app_name = 'collaboration'

from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
]
