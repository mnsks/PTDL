from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import json


class ERPConnection(models.Model):
    """Configuration de connexion ERP"""
    
    ERP_TYPES = [
        ('odoo', 'Odoo'),
        ('sap', 'SAP'),
        ('oracle', 'Oracle ERP'),
        ('microsoft', 'Microsoft Dynamics'),
        ('custom', 'API Personnalisée')
    ]
    
    STATUS_CHOICES = [
        ('active', 'Actif'),
        ('inactive', 'Inactif'),
        ('error', 'Erreur'),
        ('testing', 'Test')
    ]
    
    name = models.CharField(max_length=100, verbose_name="Nom de la connexion")
    erp_type = models.CharField(max_length=20, choices=ERP_TYPES, verbose_name="Type d'ERP")
    base_url = models.URLField(verbose_name="URL de base")
    api_version = models.CharField(max_length=10, default="v1", verbose_name="Version API")
    
    # Authentification
    auth_type = models.CharField(max_length=20, default='api_key', 
                                choices=[('api_key', 'Clé API'), ('oauth', 'OAuth'), ('basic', 'Basic Auth')])
    api_key = models.CharField(max_length=191, blank=True, verbose_name="Clé API")
    username = models.CharField(max_length=100, blank=True, verbose_name="Nom d'utilisateur")
    password = models.CharField(max_length=191, blank=True, verbose_name="Mot de passe")
    
    # Configuration
    database_name = models.CharField(max_length=100, blank=True, verbose_name="Base de données")
    timeout = models.IntegerField(default=30, verbose_name="Timeout (secondes)")
    max_retries = models.IntegerField(default=3, verbose_name="Tentatives max")
    
    # Statut
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='inactive')
    last_sync = models.DateTimeField(null=True, blank=True, verbose_name="Dernière synchronisation")
    last_error = models.TextField(blank=True, verbose_name="Dernière erreur")
    
    # Métadonnées
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Créé par")
    
    class Meta:
        verbose_name = "Connexion ERP"
        verbose_name_plural = "Connexions ERP"
        
    def __str__(self):
        return f"{self.name} ({self.get_erp_type_display()})"


class ERPMapping(models.Model):
    """Mappage des champs entre PTDL et ERP"""
    
    connection = models.ForeignKey(ERPConnection, on_delete=models.CASCADE, related_name='mappings')
    
    # Entité PTDL
    ptdl_model = models.CharField(max_length=50, verbose_name="Modèle PTDL")
    ptdl_field = models.CharField(max_length=50, verbose_name="Champ PTDL")
    
    # Entité ERP
    erp_model = models.CharField(max_length=50, verbose_name="Modèle ERP")
    erp_field = models.CharField(max_length=50, verbose_name="Champ ERP")
    
    # Configuration du mappage
    field_type = models.CharField(max_length=20, default='string',
                                 choices=[('string', 'Texte'), ('integer', 'Entier'), 
                                         ('float', 'Décimal'), ('boolean', 'Booléen'),
                                         ('date', 'Date'), ('datetime', 'Date/Heure')])
    is_required = models.BooleanField(default=False, verbose_name="Obligatoire")
    default_value = models.CharField(max_length=191, blank=True, verbose_name="Valeur par défaut")
    transformation_rule = models.TextField(blank=True, verbose_name="Règle de transformation")
    
    # Direction de synchronisation
    sync_direction = models.CharField(max_length=20, default='both',
                                    choices=[('ptdl_to_erp', 'PTDL → ERP'), 
                                            ('erp_to_ptdl', 'ERP → PTDL'),
                                            ('both', 'Bidirectionnel')])
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Mappage ERP"
        verbose_name_plural = "Mappages ERP"
        unique_together = ['connection', 'ptdl_model', 'ptdl_field']
        
    def __str__(self):
        return f"{self.ptdl_model}.{self.ptdl_field} ↔ {self.erp_model}.{self.erp_field}"


class ERPSyncLog(models.Model):
    """Journal de synchronisation ERP"""
    
    SYNC_TYPES = [
        ('manual', 'Manuel'),
        ('scheduled', 'Planifié'),
        ('webhook', 'Webhook'),
        ('realtime', 'Temps réel')
    ]
    
    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('running', 'En cours'),
        ('completed', 'Terminé'),
        ('failed', 'Échoué'),
        ('partial', 'Partiel')
    ]
    
    connection = models.ForeignKey(ERPConnection, on_delete=models.CASCADE, related_name='sync_logs')
    
    # Informations de synchronisation
    sync_type = models.CharField(max_length=20, choices=SYNC_TYPES, verbose_name="Type de sync")
    direction = models.CharField(max_length=20, 
                               choices=[('import', 'Import'), ('export', 'Export'), ('both', 'Bidirectionnel')])
    
    # Entités concernées
    ptdl_model = models.CharField(max_length=50, verbose_name="Modèle PTDL")
    erp_model = models.CharField(max_length=50, verbose_name="Modèle ERP")
    
    # Statut et résultats
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    records_processed = models.IntegerField(default=0, verbose_name="Enregistrements traités")
    records_success = models.IntegerField(default=0, verbose_name="Succès")
    records_failed = models.IntegerField(default=0, verbose_name="Échecs")
    
    # Détails
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True, verbose_name="Message d'erreur")
    details = models.JSONField(default=dict, verbose_name="Détails")
    
    # Métadonnées
    created_at = models.DateTimeField(auto_now_add=True)
    initiated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name="Initié par")
    
    class Meta:
        verbose_name = "Log de synchronisation"
        verbose_name_plural = "Logs de synchronisation"
        ordering = ['-created_at']
        
    def __str__(self):
        return f"Sync {self.ptdl_model} - {self.get_status_display()} ({self.created_at})"
    
    @property
    def duration(self):
        """Durée de la synchronisation"""
        if self.started_at and self.completed_at:
            return self.completed_at - self.started_at
        return None
    
    @property
    def success_rate(self):
        """Taux de succès"""
        if self.records_processed > 0:
            return (self.records_success / self.records_processed) * 100
        return 0


class ERPWebhook(models.Model):
    """Configuration des webhooks ERP"""
    
    EVENT_TYPES = [
        ('create', 'Création'),
        ('update', 'Modification'),
        ('delete', 'Suppression'),
        ('status_change', 'Changement de statut')
    ]
    
    connection = models.ForeignKey(ERPConnection, on_delete=models.CASCADE, related_name='webhooks')
    
    # Configuration webhook
    name = models.CharField(max_length=100, verbose_name="Nom du webhook")
    erp_model = models.CharField(max_length=50, verbose_name="Modèle ERP")
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES, verbose_name="Type d'événement")
    
    # URL et sécurité
    webhook_url = models.URLField(verbose_name="URL du webhook")
    secret_key = models.CharField(max_length=191, verbose_name="Clé secrète")
    
    # Configuration
    is_active = models.BooleanField(default=True, verbose_name="Actif")
    retry_count = models.IntegerField(default=3, verbose_name="Tentatives")
    timeout = models.IntegerField(default=30, verbose_name="Timeout")
    
    # Filtres
    filter_conditions = models.JSONField(default=dict, verbose_name="Conditions de filtre")
    
    # Statistiques
    total_calls = models.IntegerField(default=0, verbose_name="Appels totaux")
    success_calls = models.IntegerField(default=0, verbose_name="Appels réussis")
    last_called = models.DateTimeField(null=True, blank=True, verbose_name="Dernier appel")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Webhook ERP"
        verbose_name_plural = "Webhooks ERP"
        
    def __str__(self):
        return f"{self.name} - {self.erp_model} ({self.get_event_type_display()})"


class ERPDataCache(models.Model):
    """Cache des données ERP"""
    
    connection = models.ForeignKey(ERPConnection, on_delete=models.CASCADE, related_name='cache_entries')
    
    # Identification
    cache_key = models.CharField(max_length=191, verbose_name="Clé de cache")
    erp_model = models.CharField(max_length=50, verbose_name="Modèle ERP")
    erp_record_id = models.CharField(max_length=100, verbose_name="ID enregistrement ERP")
    
    # Données
    data = models.JSONField(verbose_name="Données")
    checksum = models.CharField(max_length=64, verbose_name="Checksum")
    
    # Métadonnées
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    expires_at = models.DateTimeField(verbose_name="Expire le")
    access_count = models.IntegerField(default=0, verbose_name="Nombre d'accès")
    last_accessed = models.DateTimeField(null=True, blank=True, verbose_name="Dernier accès")
    
    class Meta:
        verbose_name = "Cache ERP"
        verbose_name_plural = "Cache ERP"
        unique_together = ['connection', 'cache_key']
        indexes = [
            models.Index(fields=['cache_key']),
            models.Index(fields=['expires_at']),
            models.Index(fields=['erp_model', 'erp_record_id'])
        ]
        
    def __str__(self):
        return f"Cache {self.erp_model} - {self.cache_key}"
    
    @property
    def is_expired(self):
        """Vérifie si le cache a expiré"""
        return timezone.now() > self.expires_at
    
    def touch(self):
        """Met à jour l'accès au cache"""
        self.access_count += 1
        self.last_accessed = timezone.now()
        self.save(update_fields=['access_count', 'last_accessed'])
