"""
Services pour le module IA/ML
"""
import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from django.conf import settings
from django.utils import timezone
from django.db.models import Q, Count, Avg
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import accuracy_score, classification_report
import joblib
import logging

from apps.tasks.models import Task, Comment
from apps.users.models import UserProfile
from apps.audit_log.models import AuditEntry
from .models import PredictionModel, TaskDelayPrediction, SentimentAnalysis, MLTrainingJob

logger = logging.getLogger(__name__)


class DelayPredictionService:
    """
    Service pour la prédiction des retards de tâches
    """
    
    @staticmethod
    def extract_features_for_task(task):
        """
        Extrait les features d'une tâche pour la prédiction
        """
        features = {}
        
        # Features temporelles
        if task.due_date:
            days_until_due = (task.due_date - timezone.now().date()).days
            features['days_until_due'] = days_until_due
            features['is_overdue'] = days_until_due < 0
        else:
            features['days_until_due'] = 999  # Valeur par défaut
            features['is_overdue'] = False
        
        # Features de la tâche
        features['priority_encoded'] = {'LOW': 1, 'MED': 2, 'HIGH': 3, 'CRIT': 4}.get(task.priority, 2)
        features['type_encoded'] = {'FEATURE': 1, 'BUG': 2, 'CHORE': 3, 'TASK': 4}.get(task.type, 4)
        features['estimated_hours'] = float(task.estimated_hours or 0)
        features['progress_percent'] = float(task.progress_percent)
        features['is_blocked'] = task.is_blocked
        
        # Features de l'assigné
        if hasattr(task, 'assignees') and task.assignees.exists():
            assignee = task.assignees.first()
            if hasattr(assignee, 'userprofile'):
                profile = assignee.userprofile
                features['assignee_role_encoded'] = {'MEMBER': 1, 'LEAD': 2, 'ADMIN': 3}.get(profile.role, 1)
                
                # Historique de performance de l'assigné
                completed_tasks = Task.objects.filter(
                    assignees=assignee,
                    status='DONE',
                    completed_at__isnull=False
                ).count()
                features['assignee_completed_tasks'] = completed_tasks
        else:
            features['assignee_role_encoded'] = 1
            features['assignee_completed_tasks'] = 0
        
        # Features du projet
        if task.project:
            features['project_risk_level'] = {'low': 1, 'normal': 2, 'high': 3}.get(task.project.risk_level, 2)
            features['project_completion'] = float(task.project.percent_complete)
        else:
            features['project_risk_level'] = 2
            features['project_completion'] = 0
        
        # Features de dépendances
        features['dependency_count'] = task.dependencies.count()
        features['blocking_count'] = task.blocking_tasks.count()
        
        # Features de commentaires/activité
        features['comment_count'] = task.comments.count()
        
        # Historique des changements de statut
        status_changes = AuditEntry.objects.filter(
            content_type__model='task',
            object_id=task.id,
            action='UPDATE',
            changes__has_key='status'
        ).count()
        features['status_changes_count'] = status_changes
        
        return features
    
    @staticmethod
    def prepare_training_data():
        """
        Prépare les données d'entraînement à partir des tâches historiques
        """
        # Récupérer les tâches terminées avec des dates
        completed_tasks = Task.objects.filter(
            status='DONE',
            completed_at__isnull=False,
            due_date__isnull=False
        ).select_related('project').prefetch_related('assignees', 'dependencies', 'comments')
        
        data = []
        for task in completed_tasks:
            features = DelayPredictionService.extract_features_for_task(task)
            
            # Label : 1 si en retard, 0 sinon
            is_delayed = task.completed_at.date() > task.due_date
            features['is_delayed'] = is_delayed
            
            data.append(features)
        
        if not data:
            logger.warning("Aucune donnée d'entraînement disponible")
            return None, None
        
        df = pd.DataFrame(data)
        
        # Séparer features et labels
        feature_columns = [col for col in df.columns if col != 'is_delayed']
        X = df[feature_columns]
        y = df['is_delayed']
        
        return X, y
    
    @staticmethod
    def train_delay_prediction_model(job_id=None):
        """
        Entraîne un modèle de prédiction des retards
        """
        try:
            # Mettre à jour le job si fourni
            if job_id:
                job = MLTrainingJob.objects.get(id=job_id)
                job.status = 'RUNNING'
                job.save()
            
            # Préparer les données
            X, y = DelayPredictionService.prepare_training_data()
            
            if X is None or len(X) < 10:
                error_msg = "Pas assez de données pour l'entraînement (minimum 10 tâches)"
                logger.error(error_msg)
                if job_id:
                    job.status = 'FAILED'
                    job.error_message = error_msg
                    job.save()
                return None
            
            # Division train/test
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42, stratify=y
            )
            
            # Normalisation
            scaler = StandardScaler()
            X_train_scaled = scaler.fit_transform(X_train)
            X_test_scaled = scaler.transform(X_test)
            
            # Entraînement du modèle
            model = RandomForestClassifier(
                n_estimators=100,
                random_state=42,
                class_weight='balanced'
            )
            model.fit(X_train_scaled, y_train)
            
            # Évaluation
            y_pred = model.predict(X_test_scaled)
            accuracy = accuracy_score(y_test, y_pred)
            
            # Sauvegarde du modèle
            model_dir = os.path.join(settings.MEDIA_ROOT, 'ml_models')
            os.makedirs(model_dir, exist_ok=True)
            
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            model_filename = f'delay_prediction_{timestamp}.joblib'
            model_path = os.path.join(model_dir, model_filename)
            
            # Sauvegarder le modèle et le scaler ensemble
            joblib.dump({
                'model': model,
                'scaler': scaler,
                'feature_columns': list(X.columns),
                'accuracy': accuracy
            }, model_path)
            
            # Enregistrer en base
            prediction_model = PredictionModel.objects.create(
                name=f'DelayPredictor_{timestamp}',
                version='1.0',
                model_type='delay_prediction',
                file_path=model_path,
                accuracy_score=accuracy,
                training_data_count=len(X),
                features_used=list(X.columns)
            )
            
            # Désactiver les anciens modèles
            PredictionModel.objects.filter(
                model_type='delay_prediction',
                is_active=True
            ).exclude(id=prediction_model.id).update(is_active=False)
            
            # Mettre à jour le job
            if job_id:
                job.status = 'COMPLETED'
                job.accuracy_score = accuracy
                job.training_samples = len(X_train)
                job.test_samples = len(X_test)
                job.completed_at = timezone.now()
                job.logs = f"Modèle entraîné avec succès. Précision: {accuracy:.3f}"
                job.save()
            
            logger.info(f"Modèle entraîné avec succès. Précision: {accuracy:.3f}")
            return prediction_model
            
        except Exception as e:
            error_msg = f"Erreur lors de l'entraînement: {str(e)}"
            logger.error(error_msg)
            if job_id:
                job.status = 'FAILED'
                job.error_message = error_msg
                job.completed_at = timezone.now()
                job.save()
            return None
    
    @staticmethod
    def predict_task_delay(task):
        """
        Prédit la probabilité de retard pour une tâche
        """
        try:
            # Récupérer le modèle actif
            model_record = PredictionModel.objects.filter(
                model_type='delay_prediction',
                is_active=True
            ).first()
            
            if not model_record:
                logger.warning("Aucun modèle de prédiction actif trouvé")
                return None
            
            # Charger le modèle
            model_data = joblib.load(model_record.file_path)
            model = model_data['model']
            scaler = model_data['scaler']
            feature_columns = model_data['feature_columns']
            
            # Extraire les features
            features = DelayPredictionService.extract_features_for_task(task)
            
            # Créer un DataFrame avec les bonnes colonnes
            feature_df = pd.DataFrame([features])
            
            # S'assurer que toutes les colonnes sont présentes
            for col in feature_columns:
                if col not in feature_df.columns:
                    feature_df[col] = 0
            
            feature_df = feature_df[feature_columns]
            
            # Normaliser
            features_scaled = scaler.transform(feature_df)
            
            # Prédiction
            delay_probability = model.predict_proba(features_scaled)[0][1]  # Probabilité de retard
            confidence = max(model.predict_proba(features_scaled)[0])
            
            # Déterminer le niveau de risque
            if delay_probability < 0.3:
                risk_level = 'LOW'
            elif delay_probability < 0.6:
                risk_level = 'MEDIUM'
            elif delay_probability < 0.8:
                risk_level = 'HIGH'
            else:
                risk_level = 'CRITICAL'
            
            # Sauvegarder la prédiction
            prediction, created = TaskDelayPrediction.objects.update_or_create(
                task=task,
                defaults={
                    'model': model_record,
                    'delay_probability': delay_probability,
                    'risk_level': risk_level,
                    'confidence_score': confidence,
                    'features_snapshot': features
                }
            )
            
            return prediction
            
        except Exception as e:
            logger.error(f"Erreur lors de la prédiction pour la tâche {task.id}: {str(e)}")
            return None


class SentimentAnalysisService:
    """
    Service pour l'analyse de sentiment des commentaires
    """
    
    @staticmethod
    def analyze_comment_sentiment(comment):
        """
        Analyse le sentiment d'un commentaire avec spaCy et règles métier
        """
        try:
            # Récupérer le modèle actif pour l'analyse de sentiment
            model_record = PredictionModel.objects.filter(
                model_type='sentiment_analysis',
                is_active=True
            ).first()
            
            if model_record:
                return SentimentAnalysisService._analyze_with_model(comment, model_record)
            else:
                return SentimentAnalysisService._analyze_with_rules(comment)
                
        except Exception as e:
            logger.error(f"Erreur lors de l'analyse de sentiment: {str(e)}")
            return None
    
    @staticmethod
    def _analyze_with_rules(comment):
        """
        Analyse basée sur des règles métier (fallback)
        """
        # Dictionnaires de mots-clés étendus
        positive_indicators = {
            'excellent': 3, 'parfait': 3, 'génial': 3, 'fantastique': 3,
            'bon': 2, 'bien': 2, 'super': 2, 'satisfait': 2, 'content': 2,
            'réussi': 2, 'efficace': 2, 'rapide': 2, 'clair': 2,
            'ok': 1, 'correct': 1, 'acceptable': 1, 'convenable': 1
        }
        
        negative_indicators = {
            'terrible': -3, 'horrible': -3, 'catastrophique': -3, 'désastreux': -3,
            'mauvais': -2, 'problème': -2, 'erreur': -2, 'bug': -2, 'difficile': -2,
            'impossible': -2, 'frustrant': -2, 'inquiétant': -2, 'bloqué': -2,
            'retard': -1, 'lent': -1, 'compliqué': -1, 'confus': -1
        }
        
        # Modificateurs
        intensifiers = {'très': 1.5, 'vraiment': 1.5, 'extrêmement': 2.0, 'assez': 1.2}
        negations = ['ne', 'pas', 'non', 'aucun', 'jamais', 'rien']
        
        text = comment.content.lower()
        words = text.split()
        
        sentiment_score = 0.0
        found_keywords = []
        
        for i, word in enumerate(words):
            # Vérifier les négations
            is_negated = any(neg in words[max(0, i-2):i] for neg in negations)
            
            # Vérifier les intensificateurs
            intensifier = 1.0
            for intense_word, factor in intensifiers.items():
                if intense_word in words[max(0, i-2):i]:
                    intensifier = factor
                    break
            
            # Analyser le sentiment du mot
            word_score = 0
            if word in positive_indicators:
                word_score = positive_indicators[word] * intensifier
                found_keywords.append(f"+{word}")
            elif word in negative_indicators:
                word_score = negative_indicators[word] * intensifier
                found_keywords.append(f"-{word}")
            
            # Appliquer la négation
            if is_negated:
                word_score *= -1
                if word_score != 0:
                    found_keywords[-1] = "NOT_" + found_keywords[-1]
            
            sentiment_score += word_score
        
        # Normaliser le score entre -1 et 1
        max_possible_score = len(words) * 3  # Score maximum théorique
        if max_possible_score > 0:
            sentiment_score = max(-1, min(1, sentiment_score / max_possible_score))
        
        # Déterminer le label
        if sentiment_score > 0.2:
            sentiment_label = 'POSITIVE'
        elif sentiment_score < -0.2:
            sentiment_label = 'NEGATIVE'
        else:
            sentiment_label = 'NEUTRAL'
        
        # Calculer la confiance
        confidence = min(1.0, len(found_keywords) / 3)
        
        # Créer ou récupérer un modèle par défaut pour l'analyse de sentiment
        default_model, created = PredictionModel.objects.get_or_create(
            name='RuleBasedSentiment',
            model_type='sentiment_analysis',
            defaults={
                'version': '1.0',
                'file_path': 'rule_based',
                'accuracy_score': 0.75,  # Score estimé pour les règles
                'training_data_count': 0,
                'features_used': ['keywords', 'negation', 'intensifiers'],
                'is_active': True
            }
        )
        
        # Créer l'analyse
        analysis = SentimentAnalysis.objects.create(
            content_object=comment,
            model=default_model,
            text_analyzed=comment.content,
            sentiment_score=sentiment_score,
            sentiment_label=sentiment_label,
            confidence_score=confidence,
            keywords=found_keywords
        )
        
        return analysis
    
    @staticmethod
    def _analyze_with_model(comment, model_record):
        """
        Analyse avec un modèle ML entraîné (à implémenter avec spaCy)
        """
        # Pour l'instant, utiliser l'analyse par règles
        # TODO: Implémenter avec spaCy quand le modèle sera entraîné
        return SentimentAnalysisService._analyze_with_rules(comment)
    
    @staticmethod
    def analyze_text_batch(texts):
        """
        Analyse en lot de textes pour optimiser les performances
        """
        results = []
        for text in texts:
            # Créer un objet temporaire pour l'analyse
            class TempComment:
                def __init__(self, content):
                    self.content = content
            
            temp_comment = TempComment(text)
            # Analyser sans sauvegarder en base
            result = SentimentAnalysisService._analyze_sentiment_only(temp_comment)
            results.append(result)
        
        return results
    
    @staticmethod
    def _analyze_sentiment_only(comment):
        """
        Analyse le sentiment sans sauvegarder en base (pour les analyses en lot)
        """
        # Réutiliser la logique d'analyse par règles
        positive_indicators = {
            'excellent': 3, 'parfait': 3, 'génial': 3, 'fantastique': 3,
            'bon': 2, 'bien': 2, 'super': 2, 'satisfait': 2, 'content': 2,
            'réussi': 2, 'efficace': 2, 'rapide': 2, 'clair': 2,
            'ok': 1, 'correct': 1, 'acceptable': 1, 'convenable': 1
        }
        
        negative_indicators = {
            'terrible': -3, 'horrible': -3, 'catastrophique': -3, 'désastreux': -3,
            'mauvais': -2, 'problème': -2, 'erreur': -2, 'bug': -2, 'difficile': -2,
            'impossible': -2, 'frustrant': -2, 'inquiétant': -2, 'bloqué': -2,
            'retard': -1, 'lent': -1, 'compliqué': -1, 'confus': -1
        }
        
        text = comment.content.lower()
        words = text.split()
        
        sentiment_score = 0.0
        found_keywords = []
        
        for word in words:
            if word in positive_indicators:
                sentiment_score += positive_indicators[word]
                found_keywords.append(f"+{word}")
            elif word in negative_indicators:
                sentiment_score += negative_indicators[word]
                found_keywords.append(f"-{word}")
        
        # Normaliser
        max_possible_score = len(words) * 3
        if max_possible_score > 0:
            sentiment_score = max(-1, min(1, sentiment_score / max_possible_score))
        
        # Label
        if sentiment_score > 0.2:
            sentiment_label = 'POSITIVE'
        elif sentiment_score < -0.2:
            sentiment_label = 'NEGATIVE'
        else:
            sentiment_label = 'NEUTRAL'
        
        return {
            'sentiment_score': sentiment_score,
            'sentiment_label': sentiment_label,
            'confidence_score': min(1.0, len(found_keywords) / 3),
            'keywords': found_keywords
        }
