from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from .models import ERPConnection, ERPMapping, ERPSyncLog, ERPWebhook, ERPDataCache


@admin.register(ERPConnection)
class ERPConnectionAdmin(admin.ModelAdmin):
    list_display = ['name', 'erp_type', 'status', 'last_sync', 'connection_status', 'action_buttons']
    list_filter = ['erp_type', 'status', 'created_at']
    search_fields = ['name', 'base_url']
    readonly_fields = ['last_sync', 'last_error', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Informations générales', {
            'fields': ('name', 'erp_type', 'base_url', 'api_version')
        }),
        ('Authentification', {
            'fields': ('auth_type', 'api_key', 'username', 'password', 'database_name'),
            'classes': ('collapse',)
        }),
        ('Configuration', {
            'fields': ('timeout', 'max_retries', 'status')
        }),
        ('Statut', {
            'fields': ('last_sync', 'last_error', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def connection_status(self, obj):
        if obj.status == 'active':
            return format_html('<span style="color: green;">●</span> Actif')
        elif obj.status == 'error':
            return format_html('<span style="color: red;">●</span> Erreur')
        elif obj.status == 'testing':
            return format_html('<span style="color: orange;">●</span> Test')
        else:
            return format_html('<span style="color: gray;">●</span> Inactif')
    connection_status.short_description = 'Statut'
    
    def action_buttons(self, obj):
        return format_html(
            '<a class="button" href="#" onclick="testConnection({})">Tester</a> '
            '<a class="button" href="#" onclick="syncNow({})">Synchroniser</a>',
            obj.pk, obj.pk
        )
    action_buttons.short_description = 'Actions'


@admin.register(ERPMapping)
class ERPMappingAdmin(admin.ModelAdmin):
    list_display = ['connection', 'ptdl_model', 'ptdl_field', 'erp_model', 'erp_field', 'sync_direction', 'is_required']
    list_filter = ['connection', 'ptdl_model', 'erp_model', 'sync_direction', 'field_type']
    search_fields = ['ptdl_field', 'erp_field']
    
    fieldsets = (
        ('Mappage', {
            'fields': ('connection', 'ptdl_model', 'ptdl_field', 'erp_model', 'erp_field')
        }),
        ('Configuration', {
            'fields': ('field_type', 'is_required', 'default_value', 'sync_direction')
        }),
        ('Transformation', {
            'fields': ('transformation_rule',),
            'classes': ('collapse',)
        })
    )


@admin.register(ERPSyncLog)
class ERPSyncLogAdmin(admin.ModelAdmin):
    list_display = ['connection', 'ptdl_model', 'sync_type', 'status', 'success_rate_display', 'duration_display', 'created_at']
    list_filter = ['connection', 'sync_type', 'status', 'direction', 'created_at']
    search_fields = ['ptdl_model', 'erp_model']
    readonly_fields = ['duration_display', 'success_rate_display', 'created_at']
    
    fieldsets = (
        ('Synchronisation', {
            'fields': ('connection', 'sync_type', 'direction', 'ptdl_model', 'erp_model')
        }),
        ('Résultats', {
            'fields': ('status', 'records_processed', 'records_success', 'records_failed', 'success_rate_display')
        }),
        ('Timing', {
            'fields': ('started_at', 'completed_at', 'duration_display')
        }),
        ('Détails', {
            'fields': ('error_message', 'details'),
            'classes': ('collapse',)
        })
    )
    
    def success_rate_display(self, obj):
        rate = obj.success_rate
        if rate == 100:
            color = 'green'
        elif rate >= 80:
            color = 'orange'
        else:
            color = 'red'
        return format_html('<span style="color: {};">{:.1f}%</span>', color, rate)
    success_rate_display.short_description = 'Taux de succès'
    
    def duration_display(self, obj):
        duration = obj.duration
        if duration:
            total_seconds = int(duration.total_seconds())
            minutes, seconds = divmod(total_seconds, 60)
            return f"{minutes}m {seconds}s"
        return "-"
    duration_display.short_description = 'Durée'


@admin.register(ERPWebhook)
class ERPWebhookAdmin(admin.ModelAdmin):
    list_display = ['name', 'connection', 'erp_model', 'event_type', 'is_active', 'success_rate_display', 'last_called']
    list_filter = ['connection', 'event_type', 'is_active']
    search_fields = ['name', 'erp_model']
    
    fieldsets = (
        ('Configuration', {
            'fields': ('connection', 'name', 'erp_model', 'event_type')
        }),
        ('URL et Sécurité', {
            'fields': ('webhook_url', 'secret_key')
        }),
        ('Paramètres', {
            'fields': ('is_active', 'retry_count', 'timeout')
        }),
        ('Filtres', {
            'fields': ('filter_conditions',),
            'classes': ('collapse',)
        }),
        ('Statistiques', {
            'fields': ('total_calls', 'success_calls', 'last_called'),
            'classes': ('collapse',)
        })
    )
    
    def success_rate_display(self, obj):
        if obj.total_calls > 0:
            rate = (obj.success_calls / obj.total_calls) * 100
            if rate == 100:
                color = 'green'
            elif rate >= 80:
                color = 'orange'
            else:
                color = 'red'
            return format_html('<span style="color: {};">{:.1f}%</span>', color, rate)
        return "-"
    success_rate_display.short_description = 'Taux de succès'


@admin.register(ERPDataCache)
class ERPDataCacheAdmin(admin.ModelAdmin):
    list_display = ['cache_key', 'connection', 'erp_model', 'expires_at', 'is_expired_display', 'access_count', 'last_accessed']
    list_filter = ['connection', 'erp_model', 'expires_at']
    search_fields = ['cache_key', 'erp_record_id']
    readonly_fields = ['checksum', 'created_at', 'updated_at', 'access_count', 'last_accessed']
    
    fieldsets = (
        ('Identification', {
            'fields': ('connection', 'cache_key', 'erp_model', 'erp_record_id')
        }),
        ('Données', {
            'fields': ('data', 'checksum'),
            'classes': ('collapse',)
        }),
        ('Expiration', {
            'fields': ('expires_at', 'created_at', 'updated_at')
        }),
        ('Utilisation', {
            'fields': ('access_count', 'last_accessed')
        })
    )
    
    def is_expired_display(self, obj):
        if obj.is_expired:
            return format_html('<span style="color: red;">●</span> Expiré')
        else:
            return format_html('<span style="color: green;">●</span> Valide')
    is_expired_display.short_description = 'Statut'
    
    def get_actions(self, request):
        actions = super().get_actions(request)
        actions['cleanup_expired_cache'] = (
            self.cleanup_expired_cache,
            'cleanup_expired_cache',
            "Nettoyer le cache expiré"
        )
        return actions
    
    def cleanup_expired_cache(self, request, queryset):
        expired_count = queryset.filter(expires_at__lt=timezone.now()).delete()[0]
        self.message_user(request, f"{expired_count} entrées de cache expirées supprimées.")
