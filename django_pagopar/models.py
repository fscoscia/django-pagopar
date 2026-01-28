"""Modelos de Django para django-pagopar."""

from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _


class PagoParCustomer(models.Model):
    """Modelo para clientes de PagoPar."""
    
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='pagopar_customer',
        verbose_name=_("Usuario"),
        null=True,
        blank=True
    )
    identifier = models.IntegerField(
        unique=True,
        verbose_name=_("Identificador"),
        help_text=_("ID único del cliente en tu sistema")
    )
    full_name = models.CharField(
        max_length=255,
        verbose_name=_("Nombre y Apellido")
    )
    email = models.EmailField(
        verbose_name=_("Email")
    )
    phone = models.CharField(
        max_length=20,
        verbose_name=_("Celular")
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Fecha de creación")
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Fecha de actualización")
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name=_("Activo")
    )
    
    class Meta:
        verbose_name = _("Cliente PagoPar")
        verbose_name_plural = _("Clientes PagoPar")
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['identifier']),
            models.Index(fields=['email']),
        ]
    
    def __str__(self):
        return f"{self.full_name} ({self.identifier})"


class PagoParCard(models.Model):
    """Modelo para tarjetas catastradas en PagoPar."""
    
    PROVIDER_CHOICES = [
        ('Bancard', 'Bancard'),
        ('uPay', 'uPay'),
    ]
    
    CARD_TYPE_CHOICES = [
        ('Crédito', 'Crédito'),
        ('Débito', 'Débito'),
        ('Prepaga', 'Prepaga'),
    ]
    
    customer = models.ForeignKey(
        PagoParCustomer,
        on_delete=models.CASCADE,
        related_name='cards',
        verbose_name=_("Cliente")
    )
    card_id = models.CharField(
        max_length=100,
        verbose_name=_("ID de Tarjeta"),
        help_text=_("ID de la tarjeta en PagoPar")
    )
    alias_token = models.CharField(
        max_length=255,
        unique=True,
        verbose_name=_("Token Alias"),
        help_text=_("Token temporal para operaciones")
    )
    card_number = models.CharField(
        max_length=20,
        verbose_name=_("Número de Tarjeta"),
        help_text=_("Número enmascarado de la tarjeta")
    )
    description = models.CharField(
        max_length=255,
        verbose_name=_("Descripción"),
        blank=True
    )
    card_type = models.CharField(
        max_length=20,
        choices=CARD_TYPE_CHOICES,
        verbose_name=_("Tipo de Tarjeta")
    )
    provider = models.CharField(
        max_length=20,
        choices=PROVIDER_CHOICES,
        default='Bancard',
        verbose_name=_("Proveedor")
    )
    url_logo = models.URLField(
        verbose_name=_("URL del Logo"),
        blank=True
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name=_("Activa")
    )
    is_confirmed = models.BooleanField(
        default=False,
        verbose_name=_("Confirmada")
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Fecha de creación")
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Fecha de actualización")
    )
    
    class Meta:
        verbose_name = _("Tarjeta PagoPar")
        verbose_name_plural = _("Tarjetas PagoPar")
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['customer', 'is_active']),
            models.Index(fields=['alias_token']),
        ]
    
    def __str__(self):
        return f"{self.card_number} - {self.customer.full_name}"


class PagoParTransaction(models.Model):
    """Modelo para transacciones de PagoPar."""
    
    TRANSACTION_TYPE_CHOICES = [
        ('payment', 'Pago'),
        ('preauthorization', 'Preautorización'),
        ('confirmation', 'Confirmación'),
        ('cancellation', 'Cancelación'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pendiente'),
        ('processing', 'Procesando'),
        ('completed', 'Completada'),
        ('failed', 'Fallida'),
        ('cancelled', 'Cancelada'),
        ('refunded', 'Reembolsada'),
    ]
    
    customer = models.ForeignKey(
        PagoParCustomer,
        on_delete=models.CASCADE,
        related_name='transactions',
        verbose_name=_("Cliente")
    )
    card = models.ForeignKey(
        PagoParCard,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='transactions',
        verbose_name=_("Tarjeta")
    )
    transaction_type = models.CharField(
        max_length=20,
        choices=TRANSACTION_TYPE_CHOICES,
        verbose_name=_("Tipo de Transacción")
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name=_("Estado")
    )
    transaction_id = models.IntegerField(
        verbose_name=_("ID Transacción"),
        help_text=_("ID de la transacción en tu sistema")
    )
    pagopar_transaction_id = models.CharField(
        max_length=100,
        verbose_name=_("ID Transacción PagoPar"),
        blank=True,
        null=True
    )
    internal_receipt = models.CharField(
        max_length=100,
        verbose_name=_("Comprobante Interno"),
        blank=True,
        null=True
    )
    order_hash = models.CharField(
        max_length=255,
        verbose_name=_("Hash del Pedido"),
        blank=True
    )
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name=_("Monto"),
        help_text=_("Monto en guaraníes")
    )
    description = models.TextField(
        verbose_name=_("Descripción"),
        blank=True
    )
    response_data = models.JSONField(
        verbose_name=_("Datos de Respuesta"),
        blank=True,
        null=True,
        help_text=_("Respuesta completa de la API")
    )
    error_message = models.TextField(
        verbose_name=_("Mensaje de Error"),
        blank=True
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Fecha de creación")
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Fecha de actualización")
    )
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Fecha de completado")
    )
    
    class Meta:
        verbose_name = _("Transacción PagoPar")
        verbose_name_plural = _("Transacciones PagoPar")
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['customer', 'status']),
            models.Index(fields=['transaction_id']),
            models.Index(fields=['pagopar_transaction_id']),
            models.Index(fields=['status', 'created_at']),
        ]
    
    def __str__(self):
        return f"Transacción {self.transaction_id} - {self.customer.full_name} - {self.get_status_display()}"
    
    def mark_as_completed(self):
        """Marca la transacción como completada."""
        from django.utils import timezone
        self.status = 'completed'
        self.completed_at = timezone.now()
        self.save()
    
    def mark_as_failed(self, error_message: str):
        """Marca la transacción como fallida."""
        self.status = 'failed'
        self.error_message = error_message
        self.save()


class PagoParWebhook(models.Model):
    """Modelo para registrar webhooks de PagoPar."""
    
    EVENT_TYPE_CHOICES = [
        ('payment.success', 'Pago Exitoso'),
        ('payment.failed', 'Pago Fallido'),
        ('card.added', 'Tarjeta Agregada'),
        ('card.deleted', 'Tarjeta Eliminada'),
        ('preauth.created', 'Preautorización Creada'),
        ('preauth.confirmed', 'Preautorización Confirmada'),
        ('preauth.cancelled', 'Preautorización Cancelada'),
    ]
    
    event_type = models.CharField(
        max_length=50,
        choices=EVENT_TYPE_CHOICES,
        verbose_name=_("Tipo de Evento")
    )
    payload = models.JSONField(
        verbose_name=_("Payload"),
        help_text=_("Datos completos del webhook")
    )
    transaction = models.ForeignKey(
        PagoParTransaction,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='webhooks',
        verbose_name=_("Transacción")
    )
    processed = models.BooleanField(
        default=False,
        verbose_name=_("Procesado")
    )
    processed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_("Fecha de procesamiento")
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Fecha de recepción")
    )
    
    class Meta:
        verbose_name = _("Webhook PagoPar")
        verbose_name_plural = _("Webhooks PagoPar")
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['event_type', 'processed']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.get_event_type_display()} - {self.created_at}"
    
    def mark_as_processed(self):
        """Marca el webhook como procesado."""
        from django.utils import timezone
        self.processed = True
        self.processed_at = timezone.now()
        self.save()


# ============================================================================
# MODELOS PARA INTEGRACIÓN DE MEDIOS DE PAGOS (CHECKOUT)
# ============================================================================

class PagoParPaymentMethod(models.Model):
    """Modelo para métodos de pago disponibles en PagoPar."""
    
    method_id = models.CharField(
        max_length=50,
        unique=True,
        verbose_name=_("ID Método de Pago")
    )
    title = models.CharField(
        max_length=255,
        verbose_name=_("Título")
    )
    description = models.TextField(
        verbose_name=_("Descripción"),
        blank=True
    )
    minimum_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name=_("Monto Mínimo")
    )
    commission_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        verbose_name=_("Porcentaje de Comisión")
    )
    supports_international = models.BooleanField(
        default=False,
        verbose_name=_("Soporta Pagos Internacionales")
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name=_("Activo")
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Fecha de creación")
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Fecha de actualización")
    )
    
    class Meta:
        verbose_name = _("Método de Pago PagoPar")
        verbose_name_plural = _("Métodos de Pago PagoPar")
        ordering = ['method_id']
        indexes = [
            models.Index(fields=['method_id']),
            models.Index(fields=['is_active']),
        ]
    
    def __str__(self):
        return f"{self.title} ({self.method_id})"


class PagoParBuyer(models.Model):
    """Modelo para información del comprador."""
    
    DOCUMENT_TYPE_CHOICES = [
        ('CI', 'Cédula de Identidad'),
        ('RUC', 'RUC'),
        ('PASSPORT', 'Pasaporte'),
        ('OTHER', 'Otro'),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pagopar_buyer_profile',
        verbose_name=_("Usuario")
    )
    document_type = models.CharField(
        max_length=20,
        choices=DOCUMENT_TYPE_CHOICES,
        verbose_name=_("Tipo de Documento")
    )
    document_number = models.CharField(
        max_length=50,
        verbose_name=_("Número de Documento")
    )
    ruc = models.CharField(
        max_length=50,
        verbose_name=_("RUC"),
        blank=True
    )
    full_name = models.CharField(
        max_length=255,
        verbose_name=_("Nombre Completo")
    )
    business_name = models.CharField(
        max_length=255,
        verbose_name=_("Razón Social"),
        blank=True
    )
    email = models.EmailField(
        verbose_name=_("Email")
    )
    phone = models.CharField(
        max_length=20,
        verbose_name=_("Teléfono")
    )
    address = models.TextField(
        verbose_name=_("Dirección"),
        blank=True
    )
    address_reference = models.TextField(
        verbose_name=_("Referencia de Dirección"),
        blank=True
    )
    city = models.CharField(
        max_length=100,
        verbose_name=_("Ciudad"),
        blank=True
    )
    coordinates = models.CharField(
        max_length=100,
        verbose_name=_("Coordenadas"),
        blank=True,
        help_text=_("Formato: latitud,longitud")
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Fecha de creación")
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Fecha de actualización")
    )
    
    class Meta:
        verbose_name = _("Comprador PagoPar")
        verbose_name_plural = _("Compradores PagoPar")
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['document_number']),
            models.Index(fields=['email']),
        ]
    
    def __str__(self):
        return f"{self.full_name} ({self.document_number})"


class PagoParOrder(models.Model):
    """Modelo para pedidos/órdenes de PagoPar."""
    
    ORDER_TYPE_CHOICES = [
        ('VENTA-COMERCIO', 'Venta Comercio'),
        ('SERVICIO', 'Servicio'),
        ('DONACION', 'Donación'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pendiente'),
        ('paid', 'Pagado'),
        ('cancelled', 'Cancelado'),
        ('reversed', 'Reversado'),
        ('expired', 'Expirado'),
    ]
    
    buyer = models.ForeignKey(
        PagoParBuyer,
        on_delete=models.CASCADE,
        related_name='orders',
        verbose_name=_("Comprador")
    )
    order_id = models.CharField(
        max_length=100,
        unique=True,
        verbose_name=_("ID de Pedido"),
        help_text=_("ID único del pedido en tu sistema")
    )
    pagopar_order_number = models.CharField(
        max_length=100,
        verbose_name=_("Número de Pedido PagoPar"),
        blank=True,
        null=True
    )
    order_hash = models.CharField(
        max_length=255,
        verbose_name=_("Hash del Pedido"),
        blank=True,
        help_text=_("Hash devuelto por PagoPar")
    )
    order_type = models.CharField(
        max_length=50,
        choices=ORDER_TYPE_CHOICES,
        default='VENTA-COMERCIO',
        verbose_name=_("Tipo de Pedido")
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name=_("Estado")
    )
    payment_method = models.ForeignKey(
        PagoParPaymentMethod,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='orders',
        verbose_name=_("Método de Pago")
    )
    pagopar_payment_method_id = models.CharField(
        max_length=50,
        verbose_name=_("ID Método de Pago en PagoPar"),
        blank=True,
        help_text=_("ID del método de pago devuelto por PagoPar")
    )
    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name=_("Monto Total")
    )
    summary_description = models.TextField(
        verbose_name=_("Descripción Resumen"),
        blank=True
    )
    max_payment_date = models.DateTimeField(
        verbose_name=_("Fecha Máxima de Pago"),
        null=True,
        blank=True
    )
    payment_date = models.DateTimeField(
        verbose_name=_("Fecha de Pago"),
        null=True,
        blank=True
    )
    authorization_number = models.CharField(
        max_length=100,
        verbose_name=_("Número de Autorización"),
        blank=True
    )
    ticket_number = models.CharField(
        max_length=100,
        verbose_name=_("Número de Ticket"),
        blank=True
    )
    response_data = models.JSONField(
        verbose_name=_("Datos de Respuesta"),
        blank=True,
        null=True,
        help_text=_("Respuesta completa de la API")
    )
    checkout_url = models.URLField(
        verbose_name=_("URL de Checkout"),
        blank=True,
        help_text=_("URL para redirigir al usuario al checkout")
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Fecha de creación")
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_("Fecha de actualización")
    )
    
    class Meta:
        verbose_name = _("Pedido PagoPar")
        verbose_name_plural = _("Pedidos PagoPar")
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['order_id']),
            models.Index(fields=['order_hash']),
            models.Index(fields=['status']),
            models.Index(fields=['buyer', 'status']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"Pedido {self.order_id} - {self.buyer.full_name} - {self.get_status_display()}"
    
    def mark_as_paid(self, payment_date=None):
        """Marca el pedido como pagado."""
        from django.utils import timezone
        self.status = 'paid'
        self.payment_date = payment_date or timezone.now()
        self.save()
    
    def mark_as_cancelled(self):
        """Marca el pedido como cancelado."""
        self.status = 'cancelled'
        self.save()
    
    def mark_as_reversed(self):
        """Marca el pedido como reversado."""
        self.status = 'reversed'
        self.save()
    
    def get_checkout_url(self):
        """Genera la URL de checkout de PagoPar."""
        if self.order_hash:
            return f"https://checkout.pagopar.com/{self.order_hash}"
        return None


class PagoParOrderItem(models.Model):
    """Modelo para items de un pedido."""
    
    order = models.ForeignKey(
        PagoParOrder,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name=_("Pedido")
    )
    product_id = models.CharField(
        max_length=100,
        verbose_name=_("ID del Producto")
    )
    name = models.CharField(
        max_length=255,
        verbose_name=_("Nombre")
    )
    description = models.TextField(
        verbose_name=_("Descripción"),
        blank=True
    )
    quantity = models.IntegerField(
        verbose_name=_("Cantidad"),
        default=1
    )
    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name=_("Precio Unitario")
    )
    total_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name=_("Precio Total")
    )
    category = models.CharField(
        max_length=100,
        verbose_name=_("Categoría"),
        blank=True
    )
    city = models.CharField(
        max_length=100,
        verbose_name=_("Ciudad"),
        blank=True
    )
    image_url = models.URLField(
        verbose_name=_("URL de Imagen"),
        blank=True
    )
    seller_phone = models.CharField(
        max_length=20,
        verbose_name=_("Teléfono del Vendedor"),
        blank=True
    )
    seller_address = models.TextField(
        verbose_name=_("Dirección del Vendedor"),
        blank=True
    )
    seller_address_reference = models.TextField(
        verbose_name=_("Referencia de Dirección del Vendedor"),
        blank=True
    )
    seller_coordinates = models.CharField(
        max_length=100,
        verbose_name=_("Coordenadas del Vendedor"),
        blank=True
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_("Fecha de creación")
    )
    
    class Meta:
        verbose_name = _("Item de Pedido PagoPar")
        verbose_name_plural = _("Items de Pedido PagoPar")
        ordering = ['order', 'id']
        indexes = [
            models.Index(fields=['order']),
            models.Index(fields=['product_id']),
        ]
    
    def __str__(self):
        return f"{self.name} x{self.quantity} - {self.order.order_id}"
    
    def save(self, *args, **kwargs):
        """Calcula el precio total antes de guardar."""
        self.total_price = self.unit_price * self.quantity
        super().save(*args, **kwargs)
