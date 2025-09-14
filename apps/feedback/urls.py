from django.urls import path
from . import views

app_name = "feedback"

urlpatterns = [
    path('accounts/profile/', views.profile, name='profile'),
    path('accounts/signup/', views.signup, name='signup'),
    path('new/', views.create_feedback, name='create'),
    
    # Feedback 360° URLs
    path('360/campaigns/', views.feedback360_campaigns, name='campaigns'),
    path('360/form/<int:entry_id>/', views.feedback360_form, name='360_form'),
    path('360/results/', views.feedback360_results, name='360_results'),
    path('360/create-campaign/', views.create_feedback360_campaign, name='create_campaign'),
    
    # Dashboard RH
    path('hr/dashboard/', views.hr_dashboard, name='hr_dashboard'),
    path('hr/api/', views.hr_dashboard_api, name='hr_dashboard_api'),
]
