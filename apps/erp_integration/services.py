import requests
import json
import hashlib
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from django.utils import timezone
from django.conf import settings
from django.core.cache import cache
from .models import ERPConnection, ERPMapping, ERPSyncLog, ERPDataCache


logger = logging.getLogger(__name__)


class ERPConnectionError(Exception):
    """Exception pour les erreurs de connexion ERP"""
    pass


class ERPSyncError(Exception):
    """Exception pour les erreurs de synchronisation ERP"""
    pass


class BaseERPService:
    """Service de base pour l'intégration ERP"""
    
    def __init__(self, connection: ERPConnection):
        self.connection = connection
        self.session = requests.Session()
        self.session.timeout = connection.timeout
        
    def authenticate(self) -> bool:
        """Authentification avec l'ERP"""
        try:
            if self.connection.auth_type == 'api_key':
                self.session.headers.update({
                    'Authorization': f'Bearer {self.connection.api_key}',
                    'Content-Type': 'application/json'
                })
            elif self.connection.auth_type == 'basic':
                self.session.auth = (self.connection.username, self.connection.password)
            elif self.connection.auth_type == 'oauth':
                # Implémentation OAuth selon le type d'ERP
                return self._oauth_authenticate()
                
            return True
        except Exception as e:
            logger.error(f"Erreur d'authentification ERP {self.connection.name}: {e}")
            return False
    
    def _oauth_authenticate(self) -> bool:
        """Authentification OAuth (à implémenter par ERP)"""
        raise NotImplementedError("OAuth authentication must be implemented by specific ERP service")
    
    def test_connection(self) -> Dict[str, Any]:
        """Test de la connexion ERP"""
        try:
            if not self.authenticate():
                return {'success': False, 'error': 'Authentication failed'}
            
            # Test avec un endpoint simple
            response = self.session.get(f"{self.connection.base_url}/api/{self.connection.api_version}/ping")
            
            if response.status_code == 200:
                self.connection.status = 'active'
                self.connection.last_error = ''
                self.connection.save()
                return {'success': True, 'message': 'Connection successful'}
            else:
                error_msg = f"HTTP {response.status_code}: {response.text}"
                self.connection.status = 'error'
                self.connection.last_error = error_msg
                self.connection.save()
                return {'success': False, 'error': error_msg}
                
        except Exception as e:
            error_msg = str(e)
            self.connection.status = 'error'
            self.connection.last_error = error_msg
            self.connection.save()
            return {'success': False, 'error': error_msg}
    
    def get_data(self, model: str, filters: Dict = None, limit: int = 100) -> List[Dict]:
        """Récupération de données depuis l'ERP"""
        try:
            url = f"{self.connection.base_url}/api/{self.connection.api_version}/{model}"
            params = {'limit': limit}
            
            if filters:
                params.update(filters)
            
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            return response.json().get('data', [])
            
        except Exception as e:
            logger.error(f"Erreur récupération données {model}: {e}")
            raise ERPConnectionError(f"Failed to get data from {model}: {e}")
    
    def create_record(self, model: str, data: Dict) -> Dict:
        """Création d'un enregistrement dans l'ERP"""
        try:
            url = f"{self.connection.base_url}/api/{self.connection.api_version}/{model}"
            response = self.session.post(url, json=data)
            response.raise_for_status()
            
            return response.json()
            
        except Exception as e:
            logger.error(f"Erreur création {model}: {e}")
            raise ERPConnectionError(f"Failed to create record in {model}: {e}")
    
    def update_record(self, model: str, record_id: str, data: Dict) -> Dict:
        """Mise à jour d'un enregistrement dans l'ERP"""
        try:
            url = f"{self.connection.base_url}/api/{self.connection.api_version}/{model}/{record_id}"
            response = self.session.put(url, json=data)
            response.raise_for_status()
            
            return response.json()
            
        except Exception as e:
            logger.error(f"Erreur mise à jour {model}/{record_id}: {e}")
            raise ERPConnectionError(f"Failed to update record {record_id} in {model}: {e}")
    
    def delete_record(self, model: str, record_id: str) -> bool:
        """Suppression d'un enregistrement dans l'ERP"""
        try:
            url = f"{self.connection.base_url}/api/{self.connection.api_version}/{model}/{record_id}"
            response = self.session.delete(url)
            response.raise_for_status()
            
            return True
            
        except Exception as e:
            logger.error(f"Erreur suppression {model}/{record_id}: {e}")
            raise ERPConnectionError(f"Failed to delete record {record_id} in {model}: {e}")


class OdooERPService(BaseERPService):
    """Service spécialisé pour Odoo"""
    
    def authenticate(self) -> bool:
        """Authentification Odoo avec XML-RPC"""
        try:
            import xmlrpc.client
            
            # Connexion au service d'authentification
            common = xmlrpc.client.ServerProxy(f'{self.connection.base_url}/xmlrpc/2/common')
            
            # Authentification
            self.uid = common.authenticate(
                self.connection.database_name,
                self.connection.username,
                self.connection.password,
                {}
            )
            
            if self.uid:
                # Connexion au service d'objets
                self.models = xmlrpc.client.ServerProxy(f'{self.connection.base_url}/xmlrpc/2/object')
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Erreur authentification Odoo: {e}")
            return False
    
    def get_data(self, model: str, filters: List = None, limit: int = 100) -> List[Dict]:
        """Récupération de données Odoo"""
        try:
            if not hasattr(self, 'models'):
                if not self.authenticate():
                    raise ERPConnectionError("Authentication failed")
            
            # Recherche des IDs
            domain = filters or []
            ids = self.models.execute_kw(
                self.connection.database_name, self.uid, self.connection.password,
                model, 'search', [domain], {'limit': limit}
            )
            
            # Lecture des données
            if ids:
                records = self.models.execute_kw(
                    self.connection.database_name, self.uid, self.connection.password,
                    model, 'read', [ids]
                )
                return records
            
            return []
            
        except Exception as e:
            logger.error(f"Erreur récupération données Odoo {model}: {e}")
            raise ERPConnectionError(f"Failed to get Odoo data from {model}: {e}")
    
    def create_record(self, model: str, data: Dict) -> Dict:
        """Création d'un enregistrement Odoo"""
        try:
            if not hasattr(self, 'models'):
                if not self.authenticate():
                    raise ERPConnectionError("Authentication failed")
            
            record_id = self.models.execute_kw(
                self.connection.database_name, self.uid, self.connection.password,
                model, 'create', [data]
            )
            
            return {'id': record_id, 'success': True}
            
        except Exception as e:
            logger.error(f"Erreur création Odoo {model}: {e}")
            raise ERPConnectionError(f"Failed to create Odoo record in {model}: {e}")


class ERPSyncService:
    """Service de synchronisation ERP"""
    
    def __init__(self, connection: ERPConnection):
        self.connection = connection
        self.erp_service = self._get_erp_service()
        
    def _get_erp_service(self) -> BaseERPService:
        """Factory pour obtenir le service ERP approprié"""
        if self.connection.erp_type == 'odoo':
            return OdooERPService(self.connection)
        else:
            return BaseERPService(self.connection)
    
    def sync_model(self, ptdl_model: str, erp_model: str, direction: str = 'both') -> ERPSyncLog:
        """Synchronisation d'un modèle"""
        sync_log = ERPSyncLog.objects.create(
            connection=self.connection,
            sync_type='manual',
            direction=direction,
            ptdl_model=ptdl_model,
            erp_model=erp_model,
            status='pending'
        )
        
        try:
            sync_log.status = 'running'
            sync_log.started_at = timezone.now()
            sync_log.save()
            
            # Récupération des mappages
            mappings = ERPMapping.objects.filter(
                connection=self.connection,
                ptdl_model=ptdl_model,
                erp_model=erp_model
            )
            
            if not mappings.exists():
                raise ERPSyncError(f"No mappings found for {ptdl_model} -> {erp_model}")
            
            success_count = 0
            error_count = 0
            
            if direction in ['erp_to_ptdl', 'both']:
                # Import depuis ERP vers PTDL
                success, errors = self._import_from_erp(ptdl_model, erp_model, mappings)
                success_count += success
                error_count += errors
            
            if direction in ['ptdl_to_erp', 'both']:
                # Export depuis PTDL vers ERP
                success, errors = self._export_to_erp(ptdl_model, erp_model, mappings)
                success_count += success
                error_count += errors
            
            sync_log.records_success = success_count
            sync_log.records_failed = error_count
            sync_log.records_processed = success_count + error_count
            sync_log.status = 'completed' if error_count == 0 else 'partial'
            sync_log.completed_at = timezone.now()
            sync_log.save()
            
            # Mise à jour de la connexion
            self.connection.last_sync = timezone.now()
            self.connection.save()
            
            return sync_log
            
        except Exception as e:
            sync_log.status = 'failed'
            sync_log.error_message = str(e)
            sync_log.completed_at = timezone.now()
            sync_log.save()
            
            logger.error(f"Erreur synchronisation {ptdl_model}: {e}")
            raise ERPSyncError(f"Sync failed: {e}")
    
    def _import_from_erp(self, ptdl_model: str, erp_model: str, mappings) -> tuple:
        """Import des données depuis l'ERP"""
        try:
            # Récupération des données ERP
            erp_data = self.erp_service.get_data(erp_model)
            
            success_count = 0
            error_count = 0
            
            for record in erp_data:
                try:
                    # Transformation des données selon les mappages
                    ptdl_data = self._transform_data(record, mappings, 'erp_to_ptdl')
                    
                    # Création/mise à jour dans PTDL
                    self._create_or_update_ptdl_record(ptdl_model, ptdl_data)
                    success_count += 1
                    
                except Exception as e:
                    logger.error(f"Erreur import record {record.get('id', 'unknown')}: {e}")
                    error_count += 1
            
            return success_count, error_count
            
        except Exception as e:
            logger.error(f"Erreur import depuis ERP: {e}")
            return 0, 1
    
    def _export_to_erp(self, ptdl_model: str, erp_model: str, mappings) -> tuple:
        """Export des données vers l'ERP"""
        try:
            # Récupération des données PTDL
            ptdl_data = self._get_ptdl_data(ptdl_model)
            
            success_count = 0
            error_count = 0
            
            for record in ptdl_data:
                try:
                    # Transformation des données selon les mappages
                    erp_data = self._transform_data(record, mappings, 'ptdl_to_erp')
                    
                    # Création/mise à jour dans l'ERP
                    self.erp_service.create_record(erp_model, erp_data)
                    success_count += 1
                    
                except Exception as e:
                    logger.error(f"Erreur export record {record.get('id', 'unknown')}: {e}")
                    error_count += 1
            
            return success_count, error_count
            
        except Exception as e:
            logger.error(f"Erreur export vers ERP: {e}")
            return 0, 1
    
    def _transform_data(self, data: Dict, mappings, direction: str) -> Dict:
        """Transformation des données selon les mappages"""
        transformed = {}
        
        for mapping in mappings:
            if mapping.sync_direction not in [direction, 'both']:
                continue
            
            source_field = mapping.erp_field if direction == 'erp_to_ptdl' else mapping.ptdl_field
            target_field = mapping.ptdl_field if direction == 'erp_to_ptdl' else mapping.erp_field
            
            value = data.get(source_field)
            
            if value is None and mapping.default_value:
                value = mapping.default_value
            
            # Application des règles de transformation
            if mapping.transformation_rule:
                value = self._apply_transformation_rule(value, mapping.transformation_rule)
            
            # Conversion de type
            value = self._convert_field_type(value, mapping.field_type)
            
            transformed[target_field] = value
        
        return transformed
    
    def _apply_transformation_rule(self, value: Any, rule: str) -> Any:
        """Application d'une règle de transformation"""
        try:
            # Règles simples supportées
            if rule.startswith('upper'):
                return str(value).upper() if value else value
            elif rule.startswith('lower'):
                return str(value).lower() if value else value
            elif rule.startswith('multiply:'):
                factor = float(rule.split(':')[1])
                return float(value) * factor if value else value
            elif rule.startswith('prefix:'):
                prefix = rule.split(':', 1)[1]
                return f"{prefix}{value}" if value else value
            
            return value
            
        except Exception as e:
            logger.error(f"Erreur transformation rule '{rule}': {e}")
            return value
    
    def _convert_field_type(self, value: Any, field_type: str) -> Any:
        """Conversion de type de champ"""
        if value is None:
            return None
        
        try:
            if field_type == 'integer':
                return int(float(value))
            elif field_type == 'float':
                return float(value)
            elif field_type == 'boolean':
                return bool(value)
            elif field_type == 'string':
                return str(value)
            elif field_type in ['date', 'datetime']:
                if isinstance(value, str):
                    return datetime.fromisoformat(value.replace('Z', '+00:00'))
                return value
            
            return value
            
        except Exception as e:
            logger.error(f"Erreur conversion type {field_type}: {e}")
            return value
    
    def _get_ptdl_data(self, model_name: str) -> List[Dict]:
        """Récupération des données PTDL"""
        # Implémentation basique - à adapter selon les modèles
        from django.apps import apps
        
        try:
            model = apps.get_model('tasks', model_name)  # Exemple avec le modèle Task
            return list(model.objects.values())
        except Exception as e:
            logger.error(f"Erreur récupération données PTDL {model_name}: {e}")
            return []
    
    def _create_or_update_ptdl_record(self, model_name: str, data: Dict):
        """Création ou mise à jour d'un enregistrement PTDL"""
        # Implémentation basique - à adapter selon les modèles
        from django.apps import apps
        
        try:
            model = apps.get_model('tasks', model_name)
            obj, created = model.objects.update_or_create(
                external_id=data.get('external_id'),
                defaults=data
            )
            return obj
        except Exception as e:
            logger.error(f"Erreur création/mise à jour PTDL {model_name}: {e}")
            raise


class ERPCacheService:
    """Service de cache pour les données ERP"""
    
    def __init__(self, connection: ERPConnection):
        self.connection = connection
    
    def get_cached_data(self, cache_key: str) -> Optional[Dict]:
        """Récupération des données en cache"""
        try:
            cache_entry = ERPDataCache.objects.get(
                connection=self.connection,
                cache_key=cache_key
            )
            
            if cache_entry.is_expired:
                cache_entry.delete()
                return None
            
            cache_entry.touch()
            return cache_entry.data
            
        except ERPDataCache.DoesNotExist:
            return None
    
    def set_cached_data(self, cache_key: str, data: Dict, ttl_hours: int = 24):
        """Mise en cache des données"""
        try:
            # Calcul du checksum
            data_str = json.dumps(data, sort_keys=True)
            checksum = hashlib.sha256(data_str.encode()).hexdigest()
            
            # Expiration
            expires_at = timezone.now() + timedelta(hours=ttl_hours)
            
            # Création ou mise à jour du cache
            cache_entry, created = ERPDataCache.objects.update_or_create(
                connection=self.connection,
                cache_key=cache_key,
                defaults={
                    'data': data,
                    'checksum': checksum,
                    'expires_at': expires_at
                }
            )
            
            return cache_entry
            
        except Exception as e:
            logger.error(f"Erreur mise en cache {cache_key}: {e}")
            return None
    
    def invalidate_cache(self, pattern: str = None):
        """Invalidation du cache"""
        try:
            queryset = ERPDataCache.objects.filter(connection=self.connection)
            
            if pattern:
                queryset = queryset.filter(cache_key__icontains=pattern)
            
            deleted_count = queryset.delete()[0]
            logger.info(f"Cache invalidé: {deleted_count} entrées supprimées")
            
        except Exception as e:
            logger.error(f"Erreur invalidation cache: {e}")
    
    def cleanup_expired_cache(self):
        """Nettoyage du cache expiré"""
        try:
            deleted_count = ERPDataCache.objects.filter(
                connection=self.connection,
                expires_at__lt=timezone.now()
            ).delete()[0]
            
            logger.info(f"Cache nettoyé: {deleted_count} entrées expirées supprimées")
            
        except Exception as e:
            logger.error(f"Erreur nettoyage cache: {e}")
