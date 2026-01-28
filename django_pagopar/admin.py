"""Configuración del admin de Django para django-pagopar."""

from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .models import (
    PagoParCustomer,
    PagoParCard,
    PagoParTransaction,
    PagoParWebhook,
    PagoParPaymentMethod,
    PagoParBuyer,
    PagoParOrder,
    PagoParOrderItem,
)


@admin.register(PagoParCustomer)
class PagoParCustomerAdmin(admin.ModelAdmin):
    """Admin para clientes de PagoPar."""
    
    list_display = (
        'identifier',
        'full_name',
        'email',
        'phone',
        'is_active',
        'created_at',
    )
    list_filter = ('is_active', 'created_at')
    search_fields = ('identifier', 'full_name', 'email', 'phone')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('-created_at',)
    
    fieldsets = (
        (_("Información del Cliente"), {
            'fields': ('user', 'identifier', 'full_name', 'email', 'phone')
        }),
        (_("Estado"), {
            'fields': ('is_active',)
        }),
        (_("Fechas"), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


class PagoParCardInline(admin.TabularInline):
    """Inline para tarjetas en el admin de clientes."""
    model = PagoParCard
    extra = 0
    readonly_fields = ('tarjeta_numero', 'descripcion', 'tipo_tarjeta', 'is_confirmed', 'created_at')
    can_delete = False


@admin.register(PagoParCard)
class PagoParCardAdmin(admin.ModelAdmin):
    """Admin para tarjetas de PagoPar."""
    
    list_display = (
        'card_number',
        'customer',
        'card_type',
        'provider',
        'is_active',
        'is_confirmed',
        'created_at',
    )
    list_filter = ('is_active', 'is_confirmed', 'card_type', 'provider', 'created_at')
    search_fields = ('card_number', 'customer__full_name', 'description')
    readonly_fields = ('card_id', 'alias_token', 'card_number', 'created_at', 'updated_at')
    ordering = ('-created_at',)
    
    fieldsets = (
        (_("Información de la Tarjeta"), {
            'fields': ('customer', 'card_id', 'alias_token', 'card_number', 'description')
        }),
        (_("Detalles"), {
            'fields': ('card_type', 'provider', 'url_logo')
        }),
        (_("Estado"), {
            'fields': ('is_active', 'is_confirmed')
        }),
        (_("Fechas"), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def customer(self, obj):
        return obj.customer.full_name
    customer.short_description = _("Cliente")


@admin.register(PagoParTransaction)
class PagoParTransactionAdmin(admin.ModelAdmin):
    """Admin para transacciones de PagoPar."""
    
    list_display = (
        'transaction_id',
        'customer',
        'transaction_type',
        'status_badge',
        'amount',
        'created_at',
    )
    list_filter = ('status', 'transaction_type', 'created_at')
    search_fields = (
        'transaction_id',
        'pagopar_transaction_id',
        'customer__full_name',
        'order_hash'
    )
    readonly_fields = (
        'pagopar_transaction_id',
        'internal_receipt',
        'response_data',
        'created_at',
        'updated_at',
        'completed_at'
    )
    ordering = ('-created_at',)
    
    fieldsets = (
        (_("Información de la Transacción"), {
            'fields': (
                'customer',
                'card',
                'transaction_type',
                'status',
                'transaction_id',
                'pagopar_transaction_id',
                'internal_receipt'
            )
        }),
        (_("Detalles del Pago"), {
            'fields': ('order_hash', 'amount', 'description')
        }),
        (_("Respuesta y Errores"), {
            'fields': ('response_data', 'error_message'),
            'classes': ('collapse',)
        }),
        (_("Fechas"), {
            'fields': ('created_at', 'updated_at', 'completed_at'),
            'classes': ('collapse',)
        }),
    )
    
    def customer_name(self, obj):
        return obj.customer.nombre_apellido
    customer_name.short_description = _("Cliente")
    
    def status_badge(self, obj):
        colors = {
            'pending': 'orange',
            'processing': 'blue',
            'completed': 'green',
            'failed': 'red',
            'cancelled': 'gray',
            'refunded': 'purple',
        }
        color = colors.get(obj.status, 'gray')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; '
            'border-radius: 3px; font-weight: bold;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = _("Estado")
    
    def monto_formatted(self, obj):
        return f"Gs. {obj.monto:,.0f}"
    monto_formatted.short_description = _("Monto")


@admin.register(PagoParWebhook)
class PagoParWebhookAdmin(admin.ModelAdmin):
    """Admin para webhooks de PagoPar."""
    
    list_display = (
        'id',
        'event_type',
        'processed_badge',
        'created_at',
        'processed_at',
    )
    list_filter = ('event_type', 'processed', 'created_at')
    search_fields = ('event_type', 'payload')
    readonly_fields = ('payload', 'created_at', 'processed_at')
    ordering = ('-created_at',)
    
    fieldsets = (
        (_("Información del Webhook"), {
            'fields': (
                'event_type',
                'transaction',
                'payload',
            )
        }),
        (_("Estado"), {
            'fields': ('processed', 'processed_at')
        }),
        (_("Fechas"), {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    def processed_badge(self, obj):
        if obj.processed:
            return format_html(
                '<span style="background-color: green; color: white; padding: 3px 10px; '
                'border-radius: 3px; font-weight: bold;">Procesado</span>'
            )
        return format_html(
            '<span style="background-color: orange; color: white; padding: 3px 10px; '
            'border-radius: 3px; font-weight: bold;">Pendiente</span>'
        )
    processed_badge.short_description = _("Estado")


# ============================================================================
# ADMIN PARA INTEGRACIÓN DE MEDIOS DE PAGOS (CHECKOUT)
# ============================================================================

@admin.register(PagoParPaymentMethod)
class PagoParPaymentMethodAdmin(admin.ModelAdmin):
    """Admin para métodos de pago de PagoPar."""
    
    list_display = (
        'method_id',
        'title',
        'minimum_amount',
        'commission_percentage',
        'supports_international',
        'is_active',
    )
    list_filter = ('is_active', 'supports_international')
    search_fields = ('method_id', 'title', 'description')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('method_id',)
    
    fieldsets = (
        (_("Información del Método"), {
            'fields': ('method_id', 'title', 'description')
        }),
        (_("Configuración"), {
            'fields': ('minimum_amount', 'commission_percentage', 'supports_international')
        }),
        (_("Estado"), {
            'fields': ('is_active',)
        }),
        (_("Fechas"), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(PagoParBuyer)
class PagoParBuyerAdmin(admin.ModelAdmin):
    """Admin para compradores de PagoPar."""
    
    list_display = (
        'full_name',
        'document_type',
        'document_number',
        'email',
        'phone',
        'city',
        'created_at',
    )
    list_filter = ('document_type', 'city', 'created_at')
    search_fields = ('full_name', 'document_number', 'ruc', 'email', 'phone')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('-created_at',)
    
    fieldsets = (
        (_("Información Personal"), {
            'fields': ('user', 'full_name', 'business_name')
        }),
        (_("Documentación"), {
            'fields': ('document_type', 'document_number', 'ruc')
        }),
        (_("Contacto"), {
            'fields': ('email', 'phone')
        }),
        (_("Ubicación"), {
            'fields': ('city', 'address', 'address_reference', 'coordinates')
        }),
        (_("Fechas"), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


class PagoParOrderItemInline(admin.TabularInline):
    """Inline para items de pedido."""
    model = PagoParOrderItem
    extra = 0
    readonly_fields = ('total_price', 'created_at')
    fields = (
        'product_id',
        'name',
        'quantity',
        'unit_price',
        'total_price',
        'category',
        'image_url',
    )


@admin.register(PagoParOrder)
class PagoParOrderAdmin(admin.ModelAdmin):
    """Admin para pedidos de PagoPar."""
    
    list_display = (
        'order_id',
        'buyer',
        'status_badge',
        'total_amount',
        'payment_method',
        'payment_date',
        'created_at',
    )
    list_filter = ('status', 'order_type', 'created_at', 'payment_date')
    search_fields = (
        'order_id',
        'pagopar_order_number',
        'order_hash',
        'buyer__full_name',
        'buyer__email',
    )
    readonly_fields = (
        'pagopar_order_number',
        'order_hash',
        'authorization_number',
        'ticket_number',
        'response_data',
        'checkout_url',
        'created_at',
        'updated_at',
    )
    ordering = ('-created_at',)
    inlines = [PagoParOrderItemInline]
    
    fieldsets = (
        (_("Información del Pedido"), {
            'fields': (
                'buyer',
                'order_id',
                'pagopar_order_number',
                'order_hash',
                'order_type',
                'status',
            )
        }),
        (_("Pago"), {
            'fields': (
                'payment_method',
                'pagopar_payment_method_id',
                'total_amount',
                'max_payment_date',
                'payment_date',
            )
        }),
        (_("Detalles"), {
            'fields': ('summary_description',)
        }),
        (_("Información de Transacción"), {
            'fields': (
                'authorization_number',
                'ticket_number',
                'checkout_url',
            )
        }),
        (_("Respuesta de la API"), {
            'fields': ('response_data',),
            'classes': ('collapse',)
        }),
        (_("Fechas"), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def status_badge(self, obj):
        colors = {
            'pending': 'orange',
            'paid': 'green',
            'cancelled': 'red',
            'reversed': 'purple',
            'expired': 'gray',
        }
        color = colors.get(obj.status, 'gray')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; '
            'border-radius: 3px; font-weight: bold;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = _("Estado")


@admin.register(PagoParOrderItem)
class PagoParOrderItemAdmin(admin.ModelAdmin):
    """Admin para items de pedido."""
    
    list_display = (
        'name',
        'order',
        'quantity',
        'unit_price',
        'total_price',
        'category',
    )
    list_filter = ('category', 'city')
    search_fields = ('name', 'product_id', 'description', 'order__order_id')
    readonly_fields = ('total_price', 'created_at')
    ordering = ('-created_at',)
    
    fieldsets = (
        (_("Información del Producto"), {
            'fields': ('order', 'product_id', 'name', 'description', 'image_url')
        }),
        (_("Precio"), {
            'fields': ('quantity', 'unit_price', 'total_price')
        }),
        (_("Clasificación"), {
            'fields': ('category', 'city')
        }),
        (_("Información del Vendedor"), {
            'fields': (
                'seller_phone',
                'seller_address',
                'seller_address_reference',
                'seller_coordinates',
            ),
            'classes': ('collapse',)
        }),
        (_("Fechas"), {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
