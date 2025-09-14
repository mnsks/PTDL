# Importation de Celery pour que Django le trouve
from .celery import app as celery_app

__all__ = ('celery_app',)