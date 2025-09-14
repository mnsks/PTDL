from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from django.http import HttpResponse
from .models import (
    ConsentCategory, UserConsent, DataProcessingPurpose, 
    DataSubjectRequest, DataRetentionPolicy, DataProcessingLog,
    DataExportRequest, GDPRSettings
)
from .services import GDPRComplianceService


@admin.register(ConsentCategory)
class ConsentCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'is_required', 'is_active', 'created_at']
    list_filter = ['is_required', 'is_active', 'created_at']
    search_fields = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}
    
    fieldsets = (
        ('Informations générales', {
            'fields': ('name', 'slug', 'description')
        }),
        ('Configuration', {
            'fields': ('is_required', 'is_active')
        })
    )


@admin.register(UserConsent)
class UserConsentAdmin(admin.ModelAdmin):
    list_display = ['user', 'category', 'status', 'status_display', 'granted_at', 'expires_at']
    list_filter = ['status', 'category', 'granted_at', 'expires_at']
    search_fields = ['user__username', 'user__email', 'category__name']
    readonly_fields = ['consent_version', 'ip_address', 'user_agent', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Consentement', {
            'fields': ('user', 'category', 'status')
        }),
        ('Dates', {
            'fields': ('granted_at', 'withdrawn_at', 'expires_at')
        }),
        ('Métadonnées', {
            'fields': ('consent_version', 'ip_address', 'user_agent', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def status_display(self, obj):
        if obj.status == 'granted' and obj.is_active:
            return format_html('<span style="color: green;">●</span> Actif')
        elif obj.status == 'granted' and not obj.is_active:
            return format_html('<span style="color: orange;">●</span> Expiré')
        elif obj.status == 'withdrawn':
            return format_html('<span style="color: red;">●</span> Retiré')
        else:
            return format_html('<span style="color: gray;">●</span> Refusé')
    status_display.short_description = 'Statut détaillé'


@admin.register(DataSubjectRequest)
class DataSubjectRequestAdmin(admin.ModelAdmin):
    list_display = ['request_id', 'user', 'request_type', 'status', 'status_display', 'days_remaining_display', 'created_at']
    list_filter = ['request_type', 'status', 'created_at', 'due_date']
    search_fields = ['request_id', 'user__username', 'user__email', 'email']
    readonly_fields = ['request_id', 'days_remaining_display', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Demande', {
            'fields': ('request_id', 'user', 'request_type', 'description', 'status')
        }),
        ('Contact', {
            'fields': ('email', 'phone')
        }),
        ('Traitement', {
            'fields': ('assigned_to', 'processed_at', 'response_message')
        }),
        ('Délais', {
            'fields': ('due_date', 'days_remaining_display', 'reminder_sent')
        }),
        ('Fichiers', {
            'fields': ('supporting_documents', 'response_files'),
            'classes': ('collapse',)
        })
    )
    
    def status_display(self, obj):
        if obj.status == 'completed':
            return format_html('<span style="color: green;">●</span> Terminé')
        elif obj.status == 'in_progress':
            return format_html('<span style="color: blue;">●</span> En cours')
        elif obj.status == 'pending' and obj.is_overdue:
            return format_html('<span style="color: red;">●</span> En retard')
        elif obj.status == 'pending':
            return format_html('<span style="color: orange;">●</span> En attente')
        else:
            return format_html('<span style="color: gray;">●</span> Rejeté')
    status_display.short_description = 'Statut'
    
    def days_remaining_display(self, obj):
        days = obj.days_remaining
        if obj.status in ['completed', 'rejected']:
            return "Terminé"
        elif days == 0:
            return format_html('<span style="color: red;">Expiré</span>')
        elif days <= 5:
            return format_html('<span style="color: orange;">{} jours</span>', days)
        else:
            return f"{days} jours"
    days_remaining_display.short_description = 'Temps restant'


@admin.register(DataProcessingPurpose)
class DataProcessingPurposeAdmin(admin.ModelAdmin):
    list_display = ['name', 'legal_basis', 'retention_period', 'is_active']
    list_filter = ['is_active', 'legal_basis']
    search_fields = ['name', 'description']
    
    fieldsets = (
        ('Finalité', {
            'fields': ('name', 'description', 'legal_basis')
        }),
        ('Configuration', {
            'fields': ('retention_period', 'is_active')
        })
    )


@admin.register(DataProcessingLog)
class DataProcessingLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'processing_type', 'model_name', 'purpose', 'legal_basis', 'timestamp']
    list_filter = ['processing_type', 'model_name', 'legal_basis', 'timestamp']
    search_fields = ['user__username', 'model_name', 'object_id']
    readonly_fields = ['timestamp']
    
    fieldsets = (
        ('Traitement', {
            'fields': ('user', 'processor', 'processing_type', 'model_name', 'object_id')
        }),
        ('Finalité', {
            'fields': ('purpose', 'legal_basis')
        }),
        ('Détails', {
            'fields': ('fields_processed', 'processing_details')
        }),
        ('Métadonnées', {
            'fields': ('ip_address', 'user_agent', 'timestamp'),
            'classes': ('collapse',)
        })
    )


@admin.register(DataExportRequest)
class DataExportRequestAdmin(admin.ModelAdmin):
    list_display = ['export_id', 'user', 'export_format', 'status', 'progress_display', 'can_download_display', 'created_at']
    list_filter = ['status', 'export_format', 'created_at']
    search_fields = ['export_id', 'user__username']
    readonly_fields = ['export_id', 'download_token', 'file_size', 'records_count', 'created_at', 'completed_at']
    
    fieldsets = (
        ('Export', {
            'fields': ('export_id', 'user', 'data_types', 'export_format', 'include_metadata')
        }),
        ('Statut', {
            'fields': ('status', 'progress', 'error_message')
        }),
        ('Résultats', {
            'fields': ('file_path', 'file_size', 'records_count')
        }),
        ('Sécurité', {
            'fields': ('download_token', 'expires_at', 'download_count', 'max_downloads')
        }),
        ('Dates', {
            'fields': ('created_at', 'completed_at')
        })
    )
    
    def progress_display(self, obj):
        if obj.status == 'completed':
            return format_html('<span style="color: green;">100%</span>')
        elif obj.status == 'failed':
            return format_html('<span style="color: red;">Échec</span>')
        else:
            return f"{obj.progress}%"
    progress_display.short_description = 'Progression'
    
    def can_download_display(self, obj):
        if obj.can_download:
            return format_html('<span style="color: green;">●</span> Oui')
        else:
            return format_html('<span style="color: red;">●</span> Non')
    can_download_display.short_description = 'Téléchargeable'


@admin.register(DataRetentionPolicy)
class DataRetentionPolicyAdmin(admin.ModelAdmin):
    list_display = ['name', 'model_name', 'retention_period', 'action_on_expiry', 'is_active']
    list_filter = ['action_on_expiry', 'is_active']
    search_fields = ['name', 'model_name']
    
    fieldsets = (
        ('Politique', {
            'fields': ('name', 'description', 'model_name')
        }),
        ('Configuration', {
            'fields': ('retention_period', 'action_on_expiry', 'conditions')
        }),
        ('Statut', {
            'fields': ('is_active',)
        })
    )


@admin.register(GDPRSettings)
class GDPRSettingsAdmin(admin.ModelAdmin):
    list_display = ['dpo_name', 'dpo_email', 'default_response_time', 'enable_notifications']
    
    fieldsets = (
        ('Délais', {
            'fields': ('default_response_time', 'reminder_days_before')
        }),
        ('Conservation', {
            'fields': ('default_retention_period', 'log_retention_period')
        }),
        ('Contact DPO', {
            'fields': ('dpo_name', 'dpo_email', 'dpo_phone')
        }),
        ('Notifications', {
            'fields': ('enable_notifications', 'notification_email')
        }),
        ('Sécurité', {
            'fields': ('require_identity_verification', 'max_export_size')
        })
    )
    
    def has_add_permission(self, request):
        # Permettre seulement une instance
        return not GDPRSettings.objects.exists()
    
    def has_delete_permission(self, request, obj=None):
        # Ne pas permettre la suppression
        return False


# Actions personnalisées pour l'admin
class GDPRAdminMixin:
    """Mixin pour ajouter des actions RGPD communes"""
    
    def generate_compliance_report(self, request, queryset):
        """Générer un rapport de conformité"""
        report = GDPRComplianceService.generate_compliance_report()
        
        response = HttpResponse(report, content_type='text/plain')
        response['Content-Disposition'] = 'attachment; filename="rapport_conformite_rgpd.txt"'
        return response
    
    generate_compliance_report.short_description = "Générer un rapport de conformité RGPD"


# Ajouter l'action aux modèles principaux
DataSubjectRequestAdmin.actions = ['generate_compliance_report']
UserConsentAdmin.actions = ['generate_compliance_report']
