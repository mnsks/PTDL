from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import EmailValidator
import json
import uuid


class ConsentCategory(models.Model):
    """Catégories de consentement RGPD"""
    
    name = models.CharField(max_length=100, unique=True, verbose_name="Nom")
    slug = models.SlugField(unique=True, verbose_name="Slug")
    description = models.TextField(verbose_name="Description")
    
    # Configuration
    is_required = models.BooleanField(default=False, verbose_name="Obligatoire")
    is_active = models.BooleanField(default=True, verbose_name="Actif")
    
    # Métadonnées
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Catégorie de consentement"
        verbose_name_plural = "Catégories de consentement"
        ordering = ['name']
        
    def __str__(self):
        return self.name


class UserConsent(models.Model):
    """Consentements utilisateur RGPD"""
    
    CONSENT_STATUS = [
        ('granted', 'Accordé'),
        ('denied', 'Refusé'),
        ('withdrawn', 'Retiré'),
        ('expired', 'Expiré')
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='gdpr_consents')
    category = models.ForeignKey(ConsentCategory, on_delete=models.CASCADE)
    
    # Consentement
    status = models.CharField(max_length=20, choices=CONSENT_STATUS, verbose_name="Statut")
    granted_at = models.DateTimeField(null=True, blank=True, verbose_name="Accordé le")
    withdrawn_at = models.DateTimeField(null=True, blank=True, verbose_name="Retiré le")
    expires_at = models.DateTimeField(null=True, blank=True, verbose_name="Expire le")
    
    # Métadonnées
    ip_address = models.GenericIPAddressField(verbose_name="Adresse IP")
    user_agent = models.TextField(blank=True, verbose_name="User Agent")
    consent_version = models.CharField(max_length=10, default="1.0", verbose_name="Version")
    
    # Historique
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Consentement utilisateur"
        verbose_name_plural = "Consentements utilisateur"
        unique_together = ['user', 'category']
        ordering = ['-updated_at']
        
    def __str__(self):
        return f"{self.user.username} - {self.category.name} ({self.get_status_display()})"
    
    @property
    def is_active(self):
        """Vérifie si le consentement est actif"""
        if self.status != 'granted':
            return False
        if self.expires_at and timezone.now() > self.expires_at:
            return False
        return True
    
    def withdraw(self):
        """Retire le consentement"""
        self.status = 'withdrawn'
        self.withdrawn_at = timezone.now()
        self.save()


class DataProcessingPurpose(models.Model):
    """Finalités de traitement des données"""
    
    name = models.CharField(max_length=100, unique=True, verbose_name="Nom")
    description = models.TextField(verbose_name="Description")
    legal_basis = models.CharField(max_length=100, verbose_name="Base légale")
    
    # Configuration
    retention_period = models.IntegerField(help_text="Durée de conservation en jours", verbose_name="Durée de conservation")
    is_active = models.BooleanField(default=True, verbose_name="Actif")
    
    # Métadonnées
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Finalité de traitement"
        verbose_name_plural = "Finalités de traitement"
        ordering = ['name']
        
    def __str__(self):
        return self.name


class DataSubjectRequest(models.Model):
    """Demandes des personnes concernées (droits RGPD)"""
    
    REQUEST_TYPES = [
        ('access', 'Droit d\'accès'),
        ('rectification', 'Droit de rectification'),
        ('erasure', 'Droit à l\'effacement'),
        ('portability', 'Droit à la portabilité'),
        ('restriction', 'Droit à la limitation'),
        ('objection', 'Droit d\'opposition')
    ]
    
    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('in_progress', 'En cours'),
        ('completed', 'Terminé'),
        ('rejected', 'Rejeté'),
        ('partially_completed', 'Partiellement terminé')
    ]
    
    # Identification
    request_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name="ID de demande")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='gdpr_requests')
    
    # Demande
    request_type = models.CharField(max_length=20, choices=REQUEST_TYPES, verbose_name="Type de demande")
    description = models.TextField(blank=True, verbose_name="Description")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="Statut")
    
    # Contact
    email = models.EmailField(validators=[EmailValidator()], verbose_name="Email de contact")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Téléphone")
    
    # Traitement
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, 
                                   related_name='assigned_gdpr_requests', verbose_name="Assigné à")
    processed_at = models.DateTimeField(null=True, blank=True, verbose_name="Traité le")
    response_message = models.TextField(blank=True, verbose_name="Message de réponse")
    
    # Fichiers
    supporting_documents = models.JSONField(default=list, verbose_name="Documents justificatifs")
    response_files = models.JSONField(default=list, verbose_name="Fichiers de réponse")
    
    # Délais
    due_date = models.DateTimeField(verbose_name="Date limite")
    reminder_sent = models.BooleanField(default=False, verbose_name="Rappel envoyé")
    
    # Métadonnées
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Demande RGPD"
        verbose_name_plural = "Demandes RGPD"
        ordering = ['-created_at']
        
    def __str__(self):
        return f"{self.get_request_type_display()} - {self.user.username} ({self.request_id})"
    
    def save(self, *args, **kwargs):
        # Définir la date limite (30 jours par défaut)
        if not self.due_date:
            self.due_date = timezone.now() + timezone.timedelta(days=30)
        super().save(*args, **kwargs)
    
    @property
    def is_overdue(self):
        """Vérifie si la demande est en retard"""
        return timezone.now() > self.due_date and self.status not in ['completed', 'rejected']
    
    @property
    def days_remaining(self):
        """Nombre de jours restants"""
        if self.status in ['completed', 'rejected']:
            return 0
        delta = self.due_date - timezone.now()
        return max(0, delta.days)


class DataRetentionPolicy(models.Model):
    """Politiques de conservation des données"""
    
    name = models.CharField(max_length=100, unique=True, verbose_name="Nom")
    description = models.TextField(verbose_name="Description")
    
    # Configuration
    model_name = models.CharField(max_length=100, verbose_name="Modèle concerné")
    retention_period = models.IntegerField(verbose_name="Durée de conservation (jours)")
    
    # Conditions
    conditions = models.JSONField(default=dict, verbose_name="Conditions d'application")
    
    # Actions
    action_on_expiry = models.CharField(max_length=20, default='delete',
                                       choices=[('delete', 'Supprimer'), ('anonymize', 'Anonymiser'), 
                                               ('archive', 'Archiver')], verbose_name="Action à l'expiration")
    
    # Statut
    is_active = models.BooleanField(default=True, verbose_name="Actif")
    
    # Métadonnées
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Politique de conservation"
        verbose_name_plural = "Politiques de conservation"
        ordering = ['name']
        
    def __str__(self):
        return f"{self.name} ({self.retention_period} jours)"


class DataProcessingLog(models.Model):
    """Journal des traitements de données"""
    
    PROCESSING_TYPES = [
        ('create', 'Création'),
        ('read', 'Lecture'),
        ('update', 'Modification'),
        ('delete', 'Suppression'),
        ('export', 'Export'),
        ('anonymize', 'Anonymisation')
    ]
    
    # Identification
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='processing_logs')
    processor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, 
                                 related_name='processed_logs', verbose_name="Responsable du traitement")
    
    # Traitement
    processing_type = models.CharField(max_length=20, choices=PROCESSING_TYPES, verbose_name="Type de traitement")
    model_name = models.CharField(max_length=100, verbose_name="Modèle")
    object_id = models.CharField(max_length=100, verbose_name="ID objet")
    
    # Finalité
    purpose = models.ForeignKey(DataProcessingPurpose, on_delete=models.SET_NULL, null=True, verbose_name="Finalité")
    legal_basis = models.CharField(max_length=100, verbose_name="Base légale")
    
    # Détails
    fields_processed = models.JSONField(default=list, verbose_name="Champs traités")
    processing_details = models.TextField(blank=True, verbose_name="Détails du traitement")
    
    # Métadonnées
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name="Adresse IP")
    user_agent = models.TextField(blank=True, verbose_name="User Agent")
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name="Horodatage")
    
    class Meta:
        verbose_name = "Log de traitement"
        verbose_name_plural = "Logs de traitement"
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['model_name', 'object_id']),
            models.Index(fields=['processing_type'])
        ]
        
    def __str__(self):
        return f"{self.get_processing_type_display()} - {self.user.username} ({self.timestamp})"


class DataExportRequest(models.Model):
    """Demandes d'export de données (portabilité)"""
    
    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('processing', 'En cours'),
        ('completed', 'Terminé'),
        ('failed', 'Échoué')
    ]
    
    FORMAT_CHOICES = [
        ('json', 'JSON'),
        ('csv', 'CSV'),
        ('xml', 'XML'),
        ('pdf', 'PDF')
    ]
    
    # Identification
    export_id = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name="ID d'export")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='data_exports')
    
    # Configuration
    data_types = models.JSONField(default=list, verbose_name="Types de données")
    export_format = models.CharField(max_length=10, choices=FORMAT_CHOICES, default='json', verbose_name="Format")
    include_metadata = models.BooleanField(default=True, verbose_name="Inclure métadonnées")
    
    # Statut
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="Statut")
    progress = models.IntegerField(default=0, verbose_name="Progression (%)")
    
    # Résultats
    file_path = models.CharField(max_length=500, blank=True, verbose_name="Chemin du fichier")
    file_size = models.BigIntegerField(null=True, blank=True, verbose_name="Taille du fichier")
    records_count = models.IntegerField(default=0, verbose_name="Nombre d'enregistrements")
    
    # Sécurité
    download_token = models.UUIDField(default=uuid.uuid4, verbose_name="Token de téléchargement")
    expires_at = models.DateTimeField(verbose_name="Expire le")
    download_count = models.IntegerField(default=0, verbose_name="Nombre de téléchargements")
    max_downloads = models.IntegerField(default=3, verbose_name="Téléchargements max")
    
    # Métadonnées
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name="Terminé le")
    error_message = models.TextField(blank=True, verbose_name="Message d'erreur")
    
    class Meta:
        verbose_name = "Demande d'export"
        verbose_name_plural = "Demandes d'export"
        ordering = ['-created_at']
        
    def __str__(self):
        return f"Export {self.export_format.upper()} - {self.user.username} ({self.export_id})"
    
    def save(self, *args, **kwargs):
        # Définir la date d'expiration (7 jours par défaut)
        if not self.expires_at:
            self.expires_at = timezone.now() + timezone.timedelta(days=7)
        super().save(*args, **kwargs)
    
    @property
    def is_expired(self):
        """Vérifie si l'export a expiré"""
        return timezone.now() > self.expires_at
    
    @property
    def can_download(self):
        """Vérifie si le téléchargement est possible"""
        return (self.status == 'completed' and 
                not self.is_expired and 
                self.download_count < self.max_downloads)


class GDPRSettings(models.Model):
    """Configuration globale RGPD"""
    
    # Délais
    default_response_time = models.IntegerField(default=30, verbose_name="Délai de réponse par défaut (jours)")
    reminder_days_before = models.IntegerField(default=5, verbose_name="Rappel avant échéance (jours)")
    
    # Conservation
    default_retention_period = models.IntegerField(default=365, verbose_name="Durée de conservation par défaut (jours)")
    log_retention_period = models.IntegerField(default=1095, verbose_name="Conservation des logs (jours)")
    
    # Contact DPO
    dpo_name = models.CharField(max_length=100, verbose_name="Nom du DPO")
    dpo_email = models.EmailField(verbose_name="Email du DPO")
    dpo_phone = models.CharField(max_length=20, blank=True, verbose_name="Téléphone du DPO")
    
    # Notifications
    enable_notifications = models.BooleanField(default=True, verbose_name="Activer les notifications")
    notification_email = models.EmailField(verbose_name="Email de notification")
    
    # Sécurité
    require_identity_verification = models.BooleanField(default=True, verbose_name="Vérification d'identité requise")
    max_export_size = models.BigIntegerField(default=104857600, verbose_name="Taille max export (bytes)")  # 100MB
    
    # Métadonnées
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Configuration RGPD"
        verbose_name_plural = "Configuration RGPD"
        
    def __str__(self):
        return "Configuration RGPD"
    
    def save(self, *args, **kwargs):
        # Assurer qu'il n'y ait qu'une seule instance
        if not self.pk and GDPRSettings.objects.exists():
            raise ValueError("Il ne peut y avoir qu'une seule configuration RGPD")
        super().save(*args, **kwargs)
