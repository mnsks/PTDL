from django import forms
from django.contrib.auth import get_user_model
from .models import Notification

User = get_user_model()


class NotificationForm(forms.ModelForm):
    recipient = forms.ModelChoiceField(
        queryset=User.objects.all(),
        label="Destinataire",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    verb = forms.CharField(
        label="Message",
        max_length=255,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Entrez votre message...'
        })
    )
    
    channel = forms.ChoiceField(
        choices=Notification.CHANNEL_CHOICES,
        label="Canal",
        initial='IN_APP',
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    priority = forms.ChoiceField(
        choices=Notification.PRIORITY_CHOICES,
        label="Priorité",
        initial='NORMAL',
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    class Meta:
        model = Notification
        fields = ['verb', 'channel', 'priority']
    
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        from apps.users.models import UserProfile
        if user:
            try:
                user_profile = user.profile
            except Exception:
                user_profile = None
            if user.is_superuser or (user_profile and user_profile.role == 'ADMIN'):
                qs = User.objects.filter(profile__is_active=True).exclude(id=user.id)
            elif user_profile and user_profile.role == 'LEAD' and user_profile.team:
                qs = User.objects.filter(profile__team=user_profile.team, profile__is_active=True).exclude(id=user.id)
            elif user_profile and user_profile.role == 'MEMBER' and user_profile.team:
                qs = User.objects.filter(profile__team=user_profile.team, profile__is_active=True).exclude(id=user.id)
            else:
                qs = User.objects.none()
            self.fields['recipient'].queryset = qs.order_by('username')
    
    def save(self, commit=True, sender=None):
        notification = super().save(commit=False)
        
        if sender:
            # Le destinataire est défini via le champ recipient
            notification.user = self.cleaned_data['recipient']
            
            # Ajouter des informations sur l'expéditeur dans le payload
            notification.payload = {
                'sender_id': sender.id,
                'sender_username': sender.username,
                'sender_full_name': sender.get_full_name() or sender.username,
                'manual_notification': True
            }
        
        if commit:
            notification.save()
        
        return notification
