"""
Vues core pour PTDL incluant la page offline PWA
"""
from django.shortcuts import render, redirect
from django.contrib.auth import logout
from django.contrib import messages

import os
from django.conf import settings
from django.http import Http404
import markdown


def render_markdown_doc(request, filename):
    """
    Vue générique pour afficher un fichier Markdown de documentation en HTML stylé.
    """
    docs_dir = os.path.join(settings.BASE_DIR, 'docs')
    filepath = os.path.join(docs_dir, filename)
    if not os.path.isfile(filepath):
        raise Http404(f"Le fichier {filename} n'existe pas.")
    with open(filepath, encoding='utf-8') as f:
        md_content = f.read()
    html_content = markdown.markdown(md_content, extensions=['fenced_code', 'tables', 'toc'])
    return render(request, 'docs/markdown_doc.html', {
        'doc_html': html_content,
        'doc_filename': filename
    })


def offline_view(request):
    """
    Page affichée en mode hors ligne par le Service Worker
    """
    return render(request, 'offline.html')


def admin_logout_view(request):
    """
    Vue personnalisée pour la déconnexion admin
    """
    logout(request)
    messages.success(request, 'Vous avez été déconnecté avec succès.')
    return redirect('/accounts/login/')
