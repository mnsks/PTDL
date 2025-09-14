"""
URL configuration for PTDL project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.views.generic import RedirectView
redirect_hr_dashboard = path('hr/dashboard/', RedirectView.as_view(url='/hr-analytics/', permanent=True), name='redirect-hr-dashboard')
from django.contrib.auth import views as auth_views
from apps.core.views import admin_logout_view

urlpatterns = [
    redirect_hr_dashboard,
    # Redirection legacy underscore vers tiret pour RH analytics
    path('hr_analytics/rapport/', RedirectView.as_view(url='/hr-analytics/rapport/', permanent=True)),

    # Logout admin personnalisé AVANT admin/
    path('admin/logout/', admin_logout_view, name='admin_logout'),
    path('admin/', admin.site.urls),
    path('', include('apps.core.urls')),
    # Authentification utilisateur
    path('accounts/login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('accounts/password_reset/', auth_views.PasswordResetView.as_view(template_name='registration/password_reset_form.html'), name='password_reset'),
    path('accounts/password_reset/done/', auth_views.PasswordResetDoneView.as_view(template_name='registration/password_reset_done.html'), name='password_reset_done'),
    path('accounts/reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(template_name='registration/password_reset_confirm.html'), name='password_reset_confirm'),
    path('accounts/reset/done/', auth_views.PasswordResetCompleteView.as_view(template_name='registration/password_reset_complete.html'), name='password_reset_complete'),
    # Apps URLs
    path('dashboard/', include('apps.dashboard.urls')),
    path('tasks/', include('apps.tasks.urls')),
    path('workload/', include('apps.workload.urls')),
    path('feedback/', include('apps.feedback.urls')),
    path('analytics/', include('apps.analytics.urls')),
    path('ai/', include('apps.ai_engine.urls')),
    path('collaboration/', include('apps.collaboration.urls')),
    path('audit/', include('apps.audit_log.urls')),
    path('hr-analytics/', include('apps.hr_analytics.urls')),
    path('notifications/', include('apps.notifications.urls')),
    path('gdpr/', include('apps.gdpr_compliance.urls')),
    path('erp/', include('apps.erp_integration.urls')),
    path('users/', include('apps.users.urls', namespace='users')),
    path('docs/', include('apps.docs.urls')),
    path('accounts/profile/', __import__('apps.users.views', fromlist=['profile_view']).profile_view, name='profile'),
    path('accounts/profile/edit/', __import__('apps.users.views', fromlist=['edit_profile']).edit_profile, name='edit_profile'),
]

from django.conf import settings
from django.conf.urls.static import static

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Debug toolbar URLs for development (temporarily disabled)
# if settings.DEBUG:
#     urlpatterns = [
#         path('__debug__/', include('debug_toolbar.urls')),
#     ] + urlpatterns
