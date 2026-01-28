default_app_config = "django_pagopar.apps.DjangoPagoparConfig"

__version__ = "1.0.0"
__author__ = "Fabrizio Coscia"
__email__ = "fabricoscia@gmail.com"

# Los modelos, cliente y excepciones se deben importar explícitamente:
# from django_pagopar.models import PagoParCustomer, PagoParOrder, etc.
# from django_pagopar.client import PagoParClient
# from django_pagopar.exceptions import PagoParException, etc.

# No importamos aquí para evitar errores de AppRegistryNotReady
