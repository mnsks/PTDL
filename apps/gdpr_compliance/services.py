import os
import json
import csv
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from django.conf import settings
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils import timezone
from django.apps import apps
from django.db import models
from django.core.files.storage import default_storage
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
import logging

from .models import (
    UserConsent, ConsentCategory, DataSubjectRequest, 
    DataProcessingLog, DataExportRequest, DataRetentionPolicy, GDPRSettings
)

logger = logging.getLogger(__name__)


class ConsentService:
    """Service de gestion des consentements RGPD"""
    
    @staticmethod
    def grant_consent(user: User, category_slug: str, ip_address: str, user_agent: str = '') -> UserConsent:
        """Accorder un consentement"""
        try:
            category = ConsentCategory.objects.get(slug=category_slug, is_active=True)
            
            consent, created = UserConsent.objects.update_or_create(
                user=user,
                category=category,
                defaults={
                    'status': 'granted',
                    'granted_at': timezone.now(),
                    'withdrawn_at': None,
                    'ip_address': ip_address,
                    'user_agent': user_agent
                }
            )
            
            # Log du traitement
            DataProcessingLog.objects.create(
                user=user,
                processing_type='create',
                model_name='UserConsent',
                object_id=str(consent.id),
                legal_basis='Consentement',
                processing_details=f'Consentement accordé pour {category.name}',
                ip_address=ip_address,
                user_agent=user_agent
            )
            
            return consent
            
        except ConsentCategory.DoesNotExist:
            raise ValueError(f"Catégorie de consentement '{category_slug}' non trouvée")
    
    @staticmethod
    def withdraw_consent(user: User, category_slug: str) -> bool:
        """Retirer un consentement"""
        try:
            consent = UserConsent.objects.get(
                user=user,
                category__slug=category_slug,
                status='granted'
            )
            
            consent.withdraw()
            
            # Log du traitement
            DataProcessingLog.objects.create(
                user=user,
                processing_type='update',
                model_name='UserConsent',
                object_id=str(consent.id),
                legal_basis='Consentement',
                processing_details=f'Consentement retiré pour {consent.category.name}'
            )
            
            return True
            
        except UserConsent.DoesNotExist:
            return False
    
    @staticmethod
    def check_consent(user: User, category_slug: str) -> bool:
        """Vérifier un consentement"""
        try:
            consent = UserConsent.objects.get(
                user=user,
                category__slug=category_slug
            )
            return consent.is_active
        except UserConsent.DoesNotExist:
            return False
    
    @staticmethod
    def get_user_consents(user: User) -> Dict[str, bool]:
        """Obtenir tous les consentements d'un utilisateur"""
        consents = {}
        categories = ConsentCategory.objects.filter(is_active=True)
        
        for category in categories:
            try:
                consent = UserConsent.objects.get(user=user, category=category)
                consents[category.slug] = consent.is_active
            except UserConsent.DoesNotExist:
                consents[category.slug] = False
        
        return consents


class DataSubjectService:
    """Service de gestion des demandes des personnes concernées"""
    
    @staticmethod
    def create_request(user: User, request_type: str, description: str = '', email: str = '') -> DataSubjectRequest:
        """Créer une demande RGPD"""
        if not email:
            email = user.email
        
        request = DataSubjectRequest.objects.create(
            user=user,
            request_type=request_type,
            description=description,
            email=email
        )
        
        # Notification à l'équipe RGPD
        DataSubjectService._send_request_notification(request)
        
        return request
    
    @staticmethod
    def process_request(request_id: str, processor: User, response_message: str = '') -> DataSubjectRequest:
        """Traiter une demande RGPD"""
        try:
            request = DataSubjectRequest.objects.get(request_id=request_id)
            
            if request.request_type == 'access':
                DataSubjectService._process_access_request(request)
            elif request.request_type == 'erasure':
                DataSubjectService._process_erasure_request(request)
            elif request.request_type == 'portability':
                DataSubjectService._process_portability_request(request)
            elif request.request_type == 'rectification':
                DataSubjectService._process_rectification_request(request)
            
            request.status = 'completed'
            request.processed_at = timezone.now()
            request.assigned_to = processor
            request.response_message = response_message
            request.save()
            
            # Notification à l'utilisateur
            DataSubjectService._send_completion_notification(request)
            
            return request
            
        except DataSubjectRequest.DoesNotExist:
            raise ValueError(f"Demande '{request_id}' non trouvée")
    
    @staticmethod
    def _process_access_request(request: DataSubjectRequest):
        """Traiter une demande d'accès"""
        # Créer un export des données
        export_request = DataExportService.create_export(
            user=request.user,
            data_types=['all'],
            export_format='json'
        )
        
        # Lier l'export à la demande
        request.response_files = [{'export_id': str(export_request.export_id)}]
        request.save()
    
    @staticmethod
    def _process_erasure_request(request: DataSubjectRequest):
        """Traiter une demande d'effacement"""
        user = request.user
        
        # Anonymiser les données au lieu de supprimer complètement
        DataAnonymizationService.anonymize_user_data(user)
        
        # Marquer l'utilisateur comme supprimé
        user.is_active = False
        user.email = f"deleted_{user.id}@example.com"
        user.first_name = "Utilisateur"
        user.last_name = "Supprimé"
        user.save()
    
    @staticmethod
    def _process_portability_request(request: DataSubjectRequest):
        """Traiter une demande de portabilité"""
        # Créer un export complet
        export_request = DataExportService.create_export(
            user=request.user,
            data_types=['all'],
            export_format='json',
            include_metadata=True
        )
        
        request.response_files = [{'export_id': str(export_request.export_id)}]
        request.save()
    
    @staticmethod
    def _process_rectification_request(request: DataSubjectRequest):
        """Traiter une demande de rectification"""
        # Cette méthode nécessite une intervention manuelle
        # Les détails de rectification doivent être traités au cas par cas
        pass
    
    @staticmethod
    def _send_request_notification(request: DataSubjectRequest):
        """Envoyer une notification de nouvelle demande"""
        try:
            settings_obj = GDPRSettings.objects.first()
            if settings_obj and settings_obj.enable_notifications:
                subject = f"Nouvelle demande RGPD - {request.get_request_type_display()}"
                message = render_to_string('gdpr/request_notification.html', {
                    'request': request
                })
                
                send_mail(
                    subject=subject,
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[settings_obj.notification_email],
                    fail_silently=True
                )
        except Exception as e:
            logger.error(f"Erreur envoi notification demande RGPD: {e}")
    
    @staticmethod
    def _send_completion_notification(request: DataSubjectRequest):
        """Envoyer une notification de traitement terminé"""
        try:
            subject = f"Votre demande RGPD a été traitée - {request.request_id}"
            message = render_to_string('gdpr/completion_notification.html', {
                'request': request
            })
            
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[request.email],
                fail_silently=True
            )
        except Exception as e:
            logger.error(f"Erreur envoi notification completion RGPD: {e}")


class DataExportService:
    """Service d'export des données utilisateur"""
    
    @staticmethod
    def create_export(user: User, data_types: List[str], export_format: str = 'json', 
                     include_metadata: bool = True) -> DataExportRequest:
        """Créer une demande d'export"""
        export_request = DataExportRequest.objects.create(
            user=user,
            data_types=data_types,
            export_format=export_format,
            include_metadata=include_metadata
        )
        
        # Traitement asynchrone recommandé pour les gros exports
        DataExportService._process_export(export_request)
        
        return export_request
    
    @staticmethod
    def _process_export(export_request: DataExportRequest):
        """Traiter l'export des données"""
        try:
            export_request.status = 'processing'
            export_request.save()
            
            # Collecter les données
            data = DataExportService._collect_user_data(export_request.user, export_request.data_types)
            
            # Générer le fichier
            file_path = DataExportService._generate_export_file(
                data, 
                export_request.export_format,
                export_request.export_id
            )
            
            # Mettre à jour la demande
            export_request.status = 'completed'
            export_request.completed_at = timezone.now()
            export_request.file_path = file_path
            export_request.file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
            export_request.records_count = len(data)
            export_request.progress = 100
            export_request.save()
            
        except Exception as e:
            export_request.status = 'failed'
            export_request.error_message = str(e)
            export_request.save()
            logger.error(f"Erreur export données utilisateur {export_request.user.id}: {e}")
    
    @staticmethod
    def _collect_user_data(user: User, data_types: List[str]) -> Dict[str, Any]:
        """Collecter les données utilisateur"""
        data = {
            'user_info': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'date_joined': user.date_joined.isoformat(),
                'last_login': user.last_login.isoformat() if user.last_login else None
            }
        }
        
        if 'all' in data_types or 'tasks' in data_types:
            # Exporter les tâches
            Task = apps.get_model('tasks', 'Task')
            tasks = Task.objects.filter(assigned_to=user).values()
            data['tasks'] = list(tasks)
        
        if 'all' in data_types or 'consents' in data_types:
            # Exporter les consentements
            consents = UserConsent.objects.filter(user=user).values()
            data['consents'] = list(consents)
        
        if 'all' in data_types or 'logs' in data_types:
            # Exporter les logs de traitement
            logs = DataProcessingLog.objects.filter(user=user).values()
            data['processing_logs'] = list(logs)
        
        return data
    
    @staticmethod
    def _generate_export_file(data: Dict[str, Any], export_format: str, export_id: str) -> str:
        """Générer le fichier d'export"""
        export_dir = os.path.join(settings.MEDIA_ROOT, 'gdpr_exports')
        os.makedirs(export_dir, exist_ok=True)
        
        filename = f"export_{export_id}.{export_format}"
        file_path = os.path.join(export_dir, filename)
        
        if export_format == 'json':
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False, default=str)
        
        elif export_format == 'csv':
            # Export CSV simplifié (données utilisateur uniquement)
            with open(file_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Field', 'Value'])
                for key, value in data['user_info'].items():
                    writer.writerow([key, value])
        
        elif export_format == 'xml':
            root = ET.Element('user_data')
            for key, value in data.items():
                if isinstance(value, dict):
                    section = ET.SubElement(root, key)
                    for k, v in value.items():
                        elem = ET.SubElement(section, k)
                        elem.text = str(v)
                elif isinstance(value, list):
                    section = ET.SubElement(root, key)
                    for item in value:
                        item_elem = ET.SubElement(section, 'item')
                        if isinstance(item, dict):
                            for k, v in item.items():
                                elem = ET.SubElement(item_elem, k)
                                elem.text = str(v)
            
            tree = ET.ElementTree(root)
            tree.write(file_path, encoding='utf-8', xml_declaration=True)
        
        elif export_format == 'pdf':
            DataExportService._generate_pdf_export(data, file_path)
        
        return file_path
    
    @staticmethod
    def _generate_pdf_export(data: Dict[str, Any], file_path: str):
        """Générer un export PDF"""
        c = canvas.Canvas(file_path, pagesize=letter)
        width, height = letter
        
        y_position = height - 50
        c.setFont("Helvetica-Bold", 16)
        c.drawString(50, y_position, "Export des données personnelles")
        
        y_position -= 40
        c.setFont("Helvetica", 12)
        
        for section, content in data.items():
            if y_position < 100:
                c.showPage()
                y_position = height - 50
            
            c.setFont("Helvetica-Bold", 14)
            c.drawString(50, y_position, section.replace('_', ' ').title())
            y_position -= 20
            
            c.setFont("Helvetica", 10)
            if isinstance(content, dict):
                for key, value in content.items():
                    if y_position < 50:
                        c.showPage()
                        y_position = height - 50
                    c.drawString(70, y_position, f"{key}: {value}")
                    y_position -= 15
            
            y_position -= 10
        
        c.save()


class DataAnonymizationService:
    """Service d'anonymisation des données"""
    
    @staticmethod
    def anonymize_user_data(user: User):
        """Anonymiser les données d'un utilisateur"""
        try:
            # Anonymiser les tâches
            Task = apps.get_model('tasks', 'Task')
            Task.objects.filter(assigned_to=user).update(
                assigned_to=None,
                description=Task.objects.filter(assigned_to=user).update(
                    description="[Données anonymisées]"
                )
            )
            
            # Anonymiser les commentaires
            TaskComment = apps.get_model('tasks', 'TaskComment')
            TaskComment.objects.filter(author=user).update(
                author=None,
                content="[Commentaire anonymisé]"
            )
            
            # Supprimer les consentements
            UserConsent.objects.filter(user=user).delete()
            
            # Anonymiser les logs de traitement
            DataProcessingLog.objects.filter(user=user).update(
                processing_details="[Données anonymisées]"
            )
            
            logger.info(f"Données utilisateur {user.id} anonymisées")
            
        except Exception as e:
            logger.error(f"Erreur anonymisation utilisateur {user.id}: {e}")
            raise


class DataRetentionService:
    """Service de gestion de la conservation des données"""
    
    @staticmethod
    def apply_retention_policies():
        """Appliquer les politiques de conservation"""
        policies = DataRetentionPolicy.objects.filter(is_active=True)
        
        for policy in policies:
            try:
                DataRetentionService._apply_policy(policy)
            except Exception as e:
                logger.error(f"Erreur application politique {policy.name}: {e}")
    
    @staticmethod
    def _apply_policy(policy: DataRetentionPolicy):
        """Appliquer une politique de conservation"""
        try:
            # Obtenir le modèle
            app_label, model_name = policy.model_name.split('.')
            model = apps.get_model(app_label, model_name)
            
            # Calculer la date limite
            cutoff_date = timezone.now() - timedelta(days=policy.retention_period)
            
            # Appliquer les conditions
            queryset = model.objects.filter(created_at__lt=cutoff_date)
            
            if policy.conditions:
                for field, value in policy.conditions.items():
                    queryset = queryset.filter(**{field: value})
            
            # Appliquer l'action
            if policy.action_on_expiry == 'delete':
                count = queryset.count()
                queryset.delete()
                logger.info(f"Politique {policy.name}: {count} enregistrements supprimés")
            
            elif policy.action_on_expiry == 'anonymize':
                count = queryset.count()
                # Anonymisation basique - à adapter selon le modèle
                queryset.update(
                    name="[Anonymisé]",
                    description="[Données anonymisées]"
                )
                logger.info(f"Politique {policy.name}: {count} enregistrements anonymisés")
            
        except Exception as e:
            logger.error(f"Erreur application politique {policy.name}: {e}")
            raise


class GDPRComplianceService:
    """Service principal de conformité RGPD"""
    
    @staticmethod
    def check_compliance() -> Dict[str, Any]:
        """Vérifier la conformité RGPD"""
        compliance_report = {
            'timestamp': timezone.now().isoformat(),
            'overall_status': 'compliant',
            'issues': [],
            'recommendations': []
        }
        
        # Vérifier les demandes en retard
        overdue_requests = DataSubjectRequest.objects.filter(
            due_date__lt=timezone.now(),
            status__in=['pending', 'in_progress']
        )
        
        if overdue_requests.exists():
            compliance_report['issues'].append({
                'type': 'overdue_requests',
                'count': overdue_requests.count(),
                'severity': 'high',
                'message': f"{overdue_requests.count()} demandes RGPD en retard"
            })
            compliance_report['overall_status'] = 'non_compliant'
        
        # Vérifier les consentements expirés
        expired_consents = UserConsent.objects.filter(
            expires_at__lt=timezone.now(),
            status='granted'
        )
        
        if expired_consents.exists():
            compliance_report['issues'].append({
                'type': 'expired_consents',
                'count': expired_consents.count(),
                'severity': 'medium',
                'message': f"{expired_consents.count()} consentements expirés"
            })
        
        # Vérifier la configuration DPO
        settings_obj = GDPRSettings.objects.first()
        if not settings_obj or not settings_obj.dpo_email:
            compliance_report['issues'].append({
                'type': 'missing_dpo',
                'severity': 'high',
                'message': "Contact DPO non configuré"
            })
            compliance_report['overall_status'] = 'non_compliant'
        
        return compliance_report
    
    @staticmethod
    def generate_compliance_report() -> str:
        """Générer un rapport de conformité"""
        report = GDPRComplianceService.check_compliance()
        
        # Statistiques générales
        total_users = User.objects.count()
        active_consents = UserConsent.objects.filter(status='granted').count()
        pending_requests = DataSubjectRequest.objects.filter(status='pending').count()
        
        report_content = f"""
        RAPPORT DE CONFORMITÉ RGPD
        ==========================
        
        Date: {report['timestamp']}
        Statut global: {report['overall_status'].upper()}
        
        STATISTIQUES
        ------------
        Utilisateurs total: {total_users}
        Consentements actifs: {active_consents}
        Demandes en attente: {pending_requests}
        
        PROBLÈMES DÉTECTÉS
        ------------------
        """
        
        if report['issues']:
            for issue in report['issues']:
                report_content += f"- {issue['message']} (Sévérité: {issue['severity']})\n"
        else:
            report_content += "Aucun problème détecté.\n"
        
        return report_content
