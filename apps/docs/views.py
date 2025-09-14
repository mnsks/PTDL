from django.shortcuts import render
from django.contrib.auth.decorators import login_required

def admin_sections_guide(request):
    """
    Vue pour afficher la documentation interactive des sections admin (avec navbar dynamique)
    """
    return render(request, 'docs/admin_sections_guide.html')
