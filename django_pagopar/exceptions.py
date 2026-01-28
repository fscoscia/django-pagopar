"""Excepciones personalizadas para django-pagopar."""


class PagoParException(Exception):
    """Excepción base para errores de PagoPar."""
    pass


class PagoParAPIException(PagoParException):
    """Excepción para errores de la API de PagoPar."""
    
    def __init__(self, message, status_code=None, response_data=None):
        self.message = message
        self.status_code = status_code
        self.response_data = response_data
        super().__init__(self.message)


class PagoParAuthenticationException(PagoParException):
    """Excepción para errores de autenticación."""
    pass


class PagoParConfigurationException(PagoParException):
    """Excepción para errores de configuración."""
    pass


class PagoParValidationException(PagoParException):
    """Excepción para errores de validación de datos."""
    pass


class PagoParPaymentException(PagoParException):
    """Excepción para errores en pagos."""
    
    def __init__(self, message, transaction_id=None, error_code=None):
        self.message = message
        self.transaction_id = transaction_id
        self.error_code = error_code
        super().__init__(self.message)


class PagoParCardException(PagoParException):
    """Excepción para errores relacionados con tarjetas."""
    pass


class PagoParPreauthorizationException(PagoParException):
    """Excepción para errores en preautorizaciones."""
    pass
