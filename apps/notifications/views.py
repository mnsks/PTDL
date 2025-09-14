from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, render, redirect
from django.urls import reverse
from django.core.paginator import Paginator
from django.contrib import messages

from .models import Notification, NotificationPreference
from .forms import NotificationForm
from .services import notify


def can_view_notifications(user):
    # Tous les utilisateurs authentifiés peuvent voir LEURS notifications
    return user.is_authenticated

@user_passes_test(can_view_notifications)
@login_required
def list_notifications(request: HttpRequest) -> HttpResponse:
    qs = Notification.objects.filter(user=request.user).order_by('-created_at')
    filter_unread = request.GET.get('unread')
    if filter_unread == '1':
        qs = qs.filter(status__in=['QUEUED', 'SENT'])

    paginator = Paginator(qs, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(
        request,
        'notifications/list.html',
        {
            'notifications': page_obj.object_list,
            'page_obj': page_obj,
            'filter_unread': filter_unread,
        },
    )


@user_passes_test(can_view_notifications)
@login_required
def mark_read(request: HttpRequest, pk: int) -> HttpResponse:
    notif = get_object_or_404(Notification, pk=pk, user=request.user)
    if notif.status != 'READ':
        notif.status = 'READ'
        notif.save(update_fields=['status'])
    next_url = request.GET.get('next') or reverse('notifications:list')
    return HttpResponseRedirect(next_url)


@user_passes_test(can_view_notifications)
@login_required
def mark_all_read(request: HttpRequest) -> HttpResponse:
    qs = Notification.objects.filter(user=request.user).exclude(status='read')
    qs.update(status='read')
    next_url = request.GET.get('next') or reverse('notifications:list')
    return HttpResponseRedirect(next_url)


@login_required
def notification_preferences(request: HttpRequest) -> HttpResponse:
    """Manage user notification preferences"""
    preferences = {}
    
    # Get existing preferences
    for pref in NotificationPreference.objects.filter(user=request.user):
        preferences[pref.event_type] = {
            'email_enabled': pref.email_enabled,
            'in_app_enabled': pref.in_app_enabled,
        }
    
    # Available event types
    event_types = [
        ('task_assigned', 'Tâche assignée'),
        ('task_overdue', 'Tâche en retard'),
        ('evaluation_received', 'Évaluation reçue'),
        ('escalated_task_assigned', 'Escalade de tâche'),
    ]
    
    if request.method == 'POST':
        # Update preferences
        for event_type, _ in event_types:
            email_enabled = request.POST.get(f'{event_type}_email') == 'on'
            in_app_enabled = request.POST.get(f'{event_type}_in_app') == 'on'
            
            pref, created = NotificationPreference.objects.get_or_create(
                user=request.user,
                event_type=event_type,
                defaults={
                    'email_enabled': email_enabled,
                    'in_app_enabled': in_app_enabled,
                }
            )
            
            if not created:
                pref.email_enabled = email_enabled
                pref.in_app_enabled = in_app_enabled
                pref.save()
        
        messages.success(request, 'Préférences de notification mises à jour.')
        return redirect('notifications:preferences')
    
    # Prepare context with current preferences
    preferences_data = []
    for event_type, display_name in event_types:
        current = preferences.get(event_type, {'email_enabled': True, 'in_app_enabled': True})
        preferences_data.append({
            'event_type': event_type,
            'display_name': display_name,
            'email_enabled': current['email_enabled'],
            'in_app_enabled': current['in_app_enabled'],
        })
    
    return render(request, 'notifications/preferences.html', {
        'preferences': preferences_data,
    })


@login_required
def create_notification(request: HttpRequest) -> HttpResponse:
    """Create a manual notification to send to another user"""
    if request.method == 'POST':
        form = NotificationForm(request.POST, user=request.user)
        if form.is_valid():
            notification = form.save(commit=False, sender=request.user)
            notification.save()
            
            # La notification est créée et sera traitée par le système
            messages.success(
                request, 
                f'Notification envoyée avec succès à {notification.user.username}'
            )
            
            return redirect('notifications:list')
    else:
        form = NotificationForm(user=request.user)
    
    return render(request, 'notifications/create.html', {
        'form': form,
    })
