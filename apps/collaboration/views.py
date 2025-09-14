from django.shortcuts import render

# Create your views here.

def dashboard(request):
    """Vue dashboard collaboration basique"""
    return render(request, 'collaboration/dashboard.html', {
        'title': 'Collaboration',
        'description': 'Module de collaboration (vue de démonstration)'
    })
