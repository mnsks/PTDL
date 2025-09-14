from celery import shared_task
from django.core.mail import EmailMessage
from django.conf import settings
from django.utils import timezone
import os

@shared_task
def send_hr_report_email(annee, mois):
    """
    Envoie le PDF du rapport RH par email aux RH/Managers.
    """
    from django.contrib.auth import get_user_model
    User = get_user_model()
    rh_emails = list(User.objects.filter(is_active=True, is_staff=True).values_list('email', flat=True))
    if not rh_emails:
        return 'Aucun destinataire RH trouvé.'

    output_dir = settings.MEDIA_ROOT / 'hr_reports'
    pdf_path = output_dir / f"rapport_rh_{annee}_{mois:02d}.pdf"
    if not pdf_path.exists():
        return f"PDF non trouvé: {pdf_path}"

    subject = f"Rapport RH mensuel {mois:02d}/{annee}"
    body = f"Bonjour,\n\nVeuillez trouver ci-joint le rapport RH mensuel généré automatiquement pour la période {mois:02d}/{annee}.\n\nCordialement,\nL'équipe PTDL"
    email = EmailMessage(subject, body, settings.DEFAULT_FROM_EMAIL, rh_emails)
    email.attach_file(str(pdf_path))
    email.send()
    return f"Rapport envoyé à {', '.join(rh_emails)}"
