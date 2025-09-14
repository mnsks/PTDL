from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import ERPConnection, ERPSyncLog
from .services import ERPSyncService

@login_required
def dashboard(request):
    """Dashboard ERP avec vue d'ensemble des intégrations"""
    connections = ERPConnection.objects.filter(status='active')
    recent_logs = ERPSyncLog.objects.select_related('connection').order_by('-created_at')[:10]
    
    return render(request, 'erp_integration/dashboard.html', {
        'title': 'Intégration ERP',
        'connections': connections,
        'recent_logs': recent_logs,
        'description': 'Gestion des connexions et synchronisations ERP'
    })

@login_required
def connections(request):
    """Gestion des connexions ERP"""
    connections = ERPConnection.objects.all()
    return render(request, 'erp_integration/connections.html', {
        'title': 'Connexions ERP',
        'connections': connections
    })

@login_required
def sync_data(request):
    """Synchronisation manuelle des données ERP"""
    if request.method == 'POST':
        connection_id = request.POST.get('connection_id')
        if connection_id:
            try:
                connection = ERPConnection.objects.get(id=connection_id)
                sync_service = ERPSyncService()
                # Lancer la synchronisation
                messages.success(request, f'Synchronisation lancée pour {connection.name}')
            except ERPConnection.DoesNotExist:
                messages.error(request, 'Connexion ERP non trouvée')
        return redirect('erp_integration:sync')
    
    connections = ERPConnection.objects.filter(status='active')
    return render(request, 'erp_integration/sync.html', {
        'title': 'Synchronisation ERP',
        'connections': connections
    })

@login_required
def mappings(request):
    """Gestion des mappages de données"""
    return render(request, 'erp_integration/mappings.html', {
        'title': 'Mappages de Données'
    })

@login_required
def sync_logs(request):
    """Historique des synchronisations"""
    logs = ERPSyncLog.objects.select_related('connection').order_by('-created_at')[:50]
    return render(request, 'erp_integration/logs.html', {
        'title': 'Logs de Synchronisation',
        'logs': logs
    })
