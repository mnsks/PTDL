"""
Services pour le système de feedback 360°
"""
from django.db.models import Avg, Count, Q
from django.utils import timezone
from django.contrib.auth import get_user_model
from collections import Counter
import re

from .models import (
    Feedback360Campaign, Feedback360Entry, Feedback360Response, 
    Feedback360Summary
)
from apps.users.models import UserProfile, Team

User = get_user_model()


class Feedback360Service:
    """
    Service pour gérer les campagnes de feedback 360°
    """
    
    @staticmethod
    def create_campaign_entries(campaign):
        """
        Crée automatiquement les entrées de feedback pour une campagne
        """
        entries_created = 0
        
        for target_user in campaign.target_users.all():
            target_profile = getattr(target_user, 'userprofile', None)
            if not target_profile:
                continue
            
            # Auto-évaluation
            if campaign.allow_self_feedback:
                Feedback360Entry.objects.get_or_create(
                    campaign=campaign,
                    evaluator=target_user,
                    target_user=target_user,
                    defaults={'feedback_type': 'SELF'}
                )
                entries_created += 1
            
            # Feedback du manager
            if campaign.require_manager_feedback and target_profile.manager:
                Feedback360Entry.objects.get_or_create(
                    campaign=campaign,
                    evaluator=target_profile.manager,
                    target_user=target_user,
                    defaults={'feedback_type': 'MANAGER'}
                )
                entries_created += 1
            
            # Feedback des pairs (membres de la même équipe)
            if target_profile.team:
                team_members = User.objects.filter(
                    userprofile__team=target_profile.team,
                    userprofile__is_active=True
                ).exclude(id=target_user.id)
                
                for peer in team_members[:campaign.min_peer_feedbacks]:
                    Feedback360Entry.objects.get_or_create(
                        campaign=campaign,
                        evaluator=peer,
                        target_user=target_user,
                        defaults={'feedback_type': 'PEER'}
                    )
                    entries_created += 1
            
            # Feedback des subordonnés (si c'est un lead)
            if target_profile.role in ['LEAD', 'ADMIN']:
                subordinates = User.objects.filter(
                    userprofile__manager=target_user,
                    userprofile__is_active=True
                )
                
                for subordinate in subordinates:
                    Feedback360Entry.objects.get_or_create(
                        campaign=campaign,
                        evaluator=subordinate,
                        target_user=target_user,
                        defaults={'feedback_type': 'SUBORDINATE'}
                    )
                    entries_created += 1
        
        return entries_created
    
    @staticmethod
    def generate_summary(campaign, target_user):
        """
        Génère un résumé agrégé et anonymisé pour un utilisateur
        """
        # Récupérer toutes les réponses complétées pour cet utilisateur
        responses = Feedback360Response.objects.filter(
            entry__campaign=campaign,
            entry__target_user=target_user,
            entry__status='COMPLETED'
        ).select_related('entry')
        
        if not responses.exists():
            return None
        
        # Calculer les moyennes par type de feedback
        type_averages = {}
        for feedback_type in ['SELF', 'MANAGER', 'PEER', 'SUBORDINATE']:
            type_responses = responses.filter(entry__feedback_type=feedback_type)
            if type_responses.exists():
                type_averages[f'{feedback_type.lower()}_avg_score'] = type_responses.aggregate(
                    avg=Avg('overall_rating')
                )['avg']
        
        # Calculer les moyennes par compétence
        skill_averages = {
            'technical_skills_avg': responses.aggregate(avg=Avg('technical_skills'))['avg'],
            'communication_avg': responses.aggregate(avg=Avg('communication'))['avg'],
            'teamwork_avg': responses.aggregate(avg=Avg('teamwork'))['avg'],
            'problem_solving_avg': responses.aggregate(avg=Avg('problem_solving'))['avg'],
            'reliability_avg': responses.aggregate(avg=Avg('reliability'))['avg'],
            'overall_avg': responses.aggregate(avg=Avg('overall_rating'))['avg'],
        }
        
        # Leadership (peut être null)
        leadership_responses = responses.exclude(leadership__isnull=True)
        if leadership_responses.exists():
            skill_averages['leadership_avg'] = leadership_responses.aggregate(
                avg=Avg('leadership')
            )['avg']
        
        # Analyser les commentaires pour extraire les thèmes récurrents
        all_strengths = []
        all_improvements = []
        
        for response in responses:
            if response.strengths:
                all_strengths.extend(Feedback360Service._extract_keywords(response.strengths))
            if response.areas_for_improvement:
                all_improvements.extend(Feedback360Service._extract_keywords(response.areas_for_improvement))
        
        # Top 5 des forces et améliorations les plus mentionnées
        top_strengths = [item[0] for item in Counter(all_strengths).most_common(5)]
        top_improvements = [item[0] for item in Counter(all_improvements).most_common(5)]
        
        # Calculer le taux de réponse
        total_expected = Feedback360Entry.objects.filter(
            campaign=campaign,
            target_user=target_user
        ).count()
        
        response_rate = (responses.count() / total_expected * 100) if total_expected > 0 else 0
        
        # Créer ou mettre à jour le résumé
        summary_data = {
            **type_averages,
            **skill_averages,
            'total_responses': responses.count(),
            'response_rate': response_rate,
            'top_strengths': top_strengths,
            'top_improvements': top_improvements,
        }
        
        summary, created = Feedback360Summary.objects.update_or_create(
            campaign=campaign,
            target_user=target_user,
            defaults=summary_data
        )
        
        return summary
    
    @staticmethod
    def _extract_keywords(text):
        """
        Extrait les mots-clés d'un texte de commentaire
        """
        # Nettoyage basique du texte
        text = text.lower()
        text = re.sub(r'[^\w\s]', ' ', text)
        
        # Mots vides à ignorer
        stop_words = {
            'le', 'la', 'les', 'un', 'une', 'des', 'du', 'de', 'et', 'ou', 'mais',
            'car', 'donc', 'or', 'ni', 'que', 'qui', 'quoi', 'dont', 'où', 'il',
            'elle', 'on', 'nous', 'vous', 'ils', 'elles', 'ce', 'cette', 'ces',
            'son', 'sa', 'ses', 'mon', 'ma', 'mes', 'ton', 'ta', 'tes', 'notre',
            'votre', 'leur', 'leurs', 'dans', 'sur', 'avec', 'sans', 'pour',
            'par', 'vers', 'chez', 'très', 'plus', 'moins', 'bien', 'mal',
            'beaucoup', 'peu', 'assez', 'trop', 'encore', 'déjà', 'toujours',
            'jamais', 'souvent', 'parfois', 'est', 'sont', 'était', 'étaient',
            'a', 'ont', 'avait', 'avaient', 'être', 'avoir', 'faire', 'aller'
        }
        
        # Extraire les mots significatifs (longueur >= 3)
        words = [word for word in text.split() 
                if len(word) >= 3 and word not in stop_words]
        
        return words
    
    @staticmethod
    def get_user_pending_feedbacks(user):
        """
        Récupère les feedbacks en attente pour un utilisateur
        """
        return Feedback360Entry.objects.filter(
            evaluator=user,
            status='PENDING',
            campaign__status='ACTIVE'
        ).select_related('campaign', 'target_user')
    
    @staticmethod
    def get_campaign_statistics(campaign):
        """
        Calcule les statistiques d'une campagne
        """
        total_entries = campaign.feedback360_entries.count()
        completed_entries = campaign.feedback360_entries.filter(status='COMPLETED').count()
        
        stats = {
            'total_entries': total_entries,
            'completed_entries': completed_entries,
            'completion_rate': (completed_entries / total_entries * 100) if total_entries > 0 else 0,
            'pending_entries': campaign.feedback360_entries.filter(status='PENDING').count(),
            'in_progress_entries': campaign.feedback360_entries.filter(status='IN_PROGRESS').count(),
        }
        
        # Statistiques par type de feedback
        for feedback_type in ['SELF', 'MANAGER', 'PEER', 'SUBORDINATE']:
            type_entries = campaign.feedback360_entries.filter(feedback_type=feedback_type)
            type_completed = type_entries.filter(status='COMPLETED').count()
            stats[f'{feedback_type.lower()}_completion_rate'] = (
                type_completed / type_entries.count() * 100
            ) if type_entries.count() > 0 else 0
        
        return stats


class HRDashboardService:
    """
    Service pour le dashboard RH avec données agrégées et anonymisées
    """
    
    @staticmethod
    def get_team_performance_overview():
        """
        Vue d'ensemble des performances par équipe (anonymisée)
        """
        teams_data = []
        
        for team in Team.objects.filter(is_active=True):
            # Récupérer les derniers résumés 360° pour l'équipe
            recent_summaries = Feedback360Summary.objects.filter(
                target_user__userprofile__team=team,
                generated_at__gte=timezone.now() - timezone.timedelta(days=90)
            )
            
            if recent_summaries.exists():
                team_stats = {
                    'team_name': team.name,
                    'member_count': team.members.filter(is_active=True).count(),
                    'avg_overall_score': recent_summaries.aggregate(
                        avg=Avg('overall_avg')
                    )['avg'],
                    'avg_technical_skills': recent_summaries.aggregate(
                        avg=Avg('technical_skills_avg')
                    )['avg'],
                    'avg_communication': recent_summaries.aggregate(
                        avg=Avg('communication_avg')
                    )['avg'],
                    'avg_teamwork': recent_summaries.aggregate(
                        avg=Avg('teamwork_avg')
                    )['avg'],
                    'response_rate': recent_summaries.aggregate(
                        avg=Avg('response_rate')
                    )['avg'],
                }
                teams_data.append(team_stats)
        
        return teams_data
    
    @staticmethod
    def get_skill_trends():
        """
        Tendances des compétences sur les 6 derniers mois
        """
        from datetime import timedelta
        
        months_data = []
        for i in range(6):
            month_start = timezone.now() - timedelta(days=30 * (i + 1))
            month_end = timezone.now() - timedelta(days=30 * i)
            
            month_summaries = Feedback360Summary.objects.filter(
                generated_at__gte=month_start,
                generated_at__lt=month_end
            )
            
            if month_summaries.exists():
                month_stats = {
                    'month': month_start.strftime('%Y-%m'),
                    'technical_skills': month_summaries.aggregate(avg=Avg('technical_skills_avg'))['avg'],
                    'communication': month_summaries.aggregate(avg=Avg('communication_avg'))['avg'],
                    'teamwork': month_summaries.aggregate(avg=Avg('teamwork_avg'))['avg'],
                    'leadership': month_summaries.exclude(leadership_avg__isnull=True).aggregate(
                        avg=Avg('leadership_avg')
                    )['avg'],
                    'problem_solving': month_summaries.aggregate(avg=Avg('problem_solving_avg'))['avg'],
                    'reliability': month_summaries.aggregate(avg=Avg('reliability_avg'))['avg'],
                }
                months_data.append(month_stats)
        
        return list(reversed(months_data))
    
    @staticmethod
    def get_engagement_metrics():
        """
        Métriques d'engagement des employés
        """
        # Taux de participation aux campagnes 360°
        active_campaigns = Feedback360Campaign.objects.filter(status='ACTIVE')
        
        total_expected_responses = 0
        total_actual_responses = 0
        
        for campaign in active_campaigns:
            stats = Feedback360Service.get_campaign_statistics(campaign)
            total_expected_responses += stats['total_entries']
            total_actual_responses += stats['completed_entries']
        
        participation_rate = (
            total_actual_responses / total_expected_responses * 100
        ) if total_expected_responses > 0 else 0
        
        # Analyse des sentiments récents (si disponible)
        from apps.ai_engine.models import SentimentAnalysis
        recent_sentiments = SentimentAnalysis.objects.filter(
            created_at__gte=timezone.now() - timezone.timedelta(days=30)
        )
        
        sentiment_distribution = {
            'positive': recent_sentiments.filter(sentiment_label='POSITIVE').count(),
            'neutral': recent_sentiments.filter(sentiment_label='NEUTRAL').count(),
            'negative': recent_sentiments.filter(sentiment_label='NEGATIVE').count(),
        }
        
        return {
            'participation_rate': participation_rate,
            'total_active_campaigns': active_campaigns.count(),
            'sentiment_distribution': sentiment_distribution,
            'total_feedback_responses': total_actual_responses,
        }
