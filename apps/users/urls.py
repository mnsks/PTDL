from django.urls import path
from . import views

app_name = 'users'

urlpatterns = [
    path('profile/', views.profile_view, name='profile'),
    path('teams/', views.team_list, name='team_list'),
    path('teams/<int:pk>/', views.team_detail, name='team_detail'),
    path('teams/<int:pk>/edit/', views.team_edit, name='team_edit'),
    path('teams/<int:pk>/members/', views.team_members_edit, name='team_members_edit'),
    path('profile/skills/', views.user_skills_edit, name='user_skills_edit'),
    path('user/<int:user_id>/skills/', views.user_skills_edit_any, name='user_skills_edit_any'),
    path('skilltags/', views.skilltag_list, name='skilltag_list'),
    path('skilltags/<int:pk>/edit/', views.skilltag_edit, name='skilltag_edit'),
    path('skilltags/<int:pk>/delete/', views.skilltag_delete, name='skilltag_delete'),
]
