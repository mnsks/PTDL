"""
Commande Django pour analyser le sentiment des commentaires
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from django.db.models import Count
from apps.tasks.models import Comment
from apps.ai_engine.services import SentimentAnalysisService


class Command(BaseCommand):
    help = 'Analyse le sentiment des commentaires'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=7,
            help='Nombre de jours en arrière pour analyser les commentaires',
        )
        parser.add_argument(
            '--comment-id',
            type=int,
            help='ID d\'un commentaire spécifique à analyser',
        )
        parser.add_argument(
            '--reanalyze',
            action='store_true',
            help='Re-analyser les commentaires déjà analysés',
        )

    def handle(self, *args, **options):
        if options['comment_id']:
            # Analyse d'un commentaire spécifique
            try:
                comment = Comment.objects.get(id=options['comment_id'])
                self.stdout.write(f'Analyse du commentaire: "{comment.content[:50]}..."')
                
                analysis = SentimentAnalysisService.analyze_comment_sentiment(comment)
                if analysis:
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'Sentiment détecté: {analysis.sentiment_label} '
                            f'(score: {analysis.sentiment_score:.2f}, '
                            f'confiance: {analysis.confidence_score:.2f})'
                        )
                    )
                    if analysis.keywords:
                        self.stdout.write(f'Mots-clés: {", ".join(analysis.keywords)}')
                else:
                    self.stdout.write(
                        self.style.ERROR('Impossible d\'analyser le commentaire')
                    )
            except Comment.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'Commentaire {options["comment_id"]} non trouvé')
                )
        else:
            # Analyse en lot
            days_back = options['days']
            since_date = timezone.now() - timedelta(days=days_back)
            
            comments_query = Comment.objects.filter(created_at__gte=since_date)
            
            if not options['reanalyze']:
                # Exclure les commentaires déjà analysés
                comments_query = comments_query.exclude(
                    sentimentanalysis__isnull=False
                )
            
            comments = comments_query.order_by('-created_at')
            total_count = comments.count()
            
            self.stdout.write(
                f'Analyse de {total_count} commentaires des {days_back} derniers jours...'
            )
            
            success_count = 0
            for i, comment in enumerate(comments, 1):
                if i % 10 == 0:
                    self.stdout.write(f'Progression: {i}/{total_count}')
                
                analysis = SentimentAnalysisService.analyze_comment_sentiment(comment)
                if analysis:
                    success_count += 1
                    self.stdout.write(
                        f'✓ {comment.content[:30]}... → {analysis.sentiment_label}'
                    )
                else:
                    self.stdout.write(f'✗ Échec pour: {comment.content[:30]}...')
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'Analyses terminées: {success_count}/{total_count} réussies'
                )
            )
            
            # Statistiques finales
            if success_count > 0:
                from apps.ai_engine.models import SentimentAnalysis
                recent_analyses = SentimentAnalysis.objects.filter(
                    created_at__gte=since_date
                ).values('sentiment_label').annotate(
                    count=Count('id')
                ).order_by('sentiment_label')
                
                self.stdout.write('\nRépartition des sentiments:')
                for stat in recent_analyses:
                    self.stdout.write(
                        f'  {stat["sentiment_label"]}: {stat["count"]} commentaires'
                    )
