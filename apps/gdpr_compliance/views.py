from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, Http404
from django.contrib import messages
from .models import GDPRSettings, DataExportRequest
from .services import GDPRComplianceService

@login_required
def dashboard(request):
    """Dashboard RGPD avec vue d'ensemble des fonctionnalités"""
    return render(request, 'gdpr_compliance/dashboard.html', {
        'title': 'Conformité RGPD',
        'description': 'Gestion de la conformité RGPD et protection des données'
    })

@login_required
def consent_management(request):
    """Gestion des consentements utilisateur"""
    return render(request, 'gdpr_compliance/consent.html', {
        'title': 'Gestion des Consentements'
    })

@login_required
def data_requests(request):
    """Gestion des demandes de données (accès, rectification, effacement)"""
    return render(request, 'gdpr_compliance/requests.html', {
        'title': 'Demandes de Données'
    })

def download_export(request, token):
    """Téléchargement sécurisé des exports de données"""
    try:
        export_request = DataExportRequest.objects.get(
            download_token=token,
            status='COMPLETED'
        )
        
        if export_request.is_expired():
            raise Http404("Lien de téléchargement expiré")
        
        # Ici vous pourriez implémenter le téléchargement du fichier
        return HttpResponse("Export de données - Fonctionnalité en développement")
        
    except DataExportRequest.DoesNotExist:
        raise Http404("Export non trouvé")
