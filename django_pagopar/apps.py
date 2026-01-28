"""Configuración de la aplicación django-pagopar."""

from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class DjangoPagoparConfig(AppConfig):
    """Configuración de la aplicación PagoPar."""
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'django_pagopar'
    verbose_name = _('PagoPar')
    
    def ready(self):
        """Importa señales cuando la aplicación está lista."""
        try:
            import django_pagopar.signals  # noqa
        except ImportError:
            pass
