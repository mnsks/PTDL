from celery import shared_task
from django.core.management import call_command
from django.utils import timezone

@shared_task
def generate_hr_report_periodic():
    """
    Tâche périodique Celery pour générer automatiquement le rapport RH chaque 1er du mois.
    """
    now = timezone.now()
    mois = now.month
    annee = now.year
    call_command('generate_hr_report', mois=mois, annee=annee)
