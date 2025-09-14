from django.urls import path
from . import views
from . import my_validations_view
from . import validation_views

app_name = 'tasks'

from . import views

urlpatterns = [
    path('evaluations/', views.evaluation_list, name='evaluation_list'),
    path('evaluations/create/', views.evaluation_create, name='evaluation_create'),
    path('', views.task_list, name='task_list'),
    path('dashboard/', views.dashboard_view, name='dashboard_view'),
    path('kanban/', views.kanban_board, name='kanban_board'),
    path('calendar/', views.calendar_view, name='calendar_view'),
    path('create/', views.task_create, name='task_create'),
    path('<int:pk>/', views.task_detail, name='task_detail'),
    path('<int:pk>/dependencies/edit/', views.task_dependencies_edit, name='task_dependencies_edit'),
    path('my-validations/', my_validations_view.my_validations, name='my_validations'),
    path('<int:pk>/approve/', validation_views.approve_task, name='task_approve'),
    path('<int:pk>/reject/', validation_views.reject_task, name='task_reject'),
    path('<int:pk>/edit/', views.task_edit, name='task_edit'),
    path('<int:pk>/upload/', views.upload_file, name='upload_file'),
    path('<int:pk>/delete_file/<int:file_id>/', views.delete_file, name='delete_file'),
]
