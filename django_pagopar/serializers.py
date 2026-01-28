"""Serializers de Django REST Framework para django-pagopar."""

from rest_framework import serializers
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


class PagoParCustomerSerializer(serializers.ModelSerializer):
    """Serializer para clientes de PagoPar."""
    
    class Meta:
        model = PagoParCustomer
        fields = [
            'id',
            'identifier',
            'full_name',
            'email',
            'phone',
            'is_active',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class PagoParCardSerializer(serializers.ModelSerializer):
    """Serializer para tarjetas de PagoPar."""
    
    customer_name = serializers.CharField(source='customer.nombre_apellido', read_only=True)
    
    class Meta:
        model = PagoParCard
        fields = [
            'id',
            'customer',
            'customer_name',
            'card_id',
            'alias_token',
            'card_number',
            'description',
            'card_type',
            'provider',
            'url_logo',
            'is_active',
            'is_confirmed',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'card_id',
            'alias_token',
            'card_number',
            'description',
            'card_type',
            'url_logo',
            'created_at',
            'updated_at',
        ]


class PagoParTransactionSerializer(serializers.ModelSerializer):
    """Serializer para transacciones de PagoPar."""
    
    customer_name = serializers.CharField(source='customer.full_name', read_only=True)
    card_number = serializers.CharField(source='card.card_number', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    transaction_type_display = serializers.CharField(source='get_transaction_type_display', read_only=True)
    
    class Meta:
        model = PagoParTransaction
        fields = [
            'id',
            'customer',
            'customer_name',
            'card',
            'card_number',
            'transaction_type',
            'transaction_type_display',
            'status',
            'status_display',
            'transaction_id',
            'pagopar_transaction_id',
            'internal_receipt',
            'order_hash',
            'amount',
            'description',
            'response_data',
            'error_message',
            'created_at',
            'updated_at',
            'completed_at',
        ]
        read_only_fields = [
            'id',
            'pagopar_transaction_id',
            'internal_receipt',
            'response_data',
            'created_at',
            'updated_at',
            'completed_at',
        ]


class PagoParWebhookSerializer(serializers.ModelSerializer):
    """Serializer para webhooks de PagoPar."""
    
    event_type_display = serializers.CharField(source='get_event_type_display', read_only=True)
    
    class Meta:
        model = PagoParWebhook
        fields = [
            'id',
            'event_type',
            'event_type_display',
            'payload',
            'transaction',
            'processed',
            'processed_at',
            'created_at',
        ]
        read_only_fields = ['id', 'processed_at', 'created_at']


# Serializers para operaciones específicas

class AddCustomerSerializer(serializers.Serializer):
    """Serializer para agregar un cliente."""
    
    identifier = serializers.IntegerField()
    full_name = serializers.CharField(max_length=255)
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=20)


class AddCardSerializer(serializers.Serializer):
    """Serializer para agregar una tarjeta."""
    
    identifier = serializers.IntegerField()
    url = serializers.URLField()
    provider = serializers.ChoiceField(choices=['Bancard', 'uPay'], default='Bancard')


class ListCardsSerializer(serializers.Serializer):
    """Serializer para listar tarjetas."""
    
    identifier = serializers.IntegerField()


class ConfirmCardSerializer(serializers.Serializer):
    """Serializer para confirmar una tarjeta."""
    
    identifier = serializers.IntegerField()
    url = serializers.URLField()


class DeleteCardSerializer(serializers.Serializer):
    """Serializer para eliminar una tarjeta."""
    
    identifier = serializers.IntegerField()
    card_token = serializers.CharField(max_length=255)


class PaymentSerializer(serializers.Serializer):
    """Serializer para realizar un pago."""
    
    identifier = serializers.IntegerField()
    order_hash = serializers.CharField(max_length=255)
    card_token = serializers.CharField(max_length=255)


class PreauthorizationSerializer(serializers.Serializer):
    """Serializer para crear una preautorización."""
    
    identifier = serializers.IntegerField()
    card_id = serializers.IntegerField()
    amount = serializers.IntegerField(min_value=1)
    description = serializers.CharField(max_length=500)
    transaction_id = serializers.IntegerField()


class ConfirmPreauthorizationSerializer(serializers.Serializer):
    """Serializer para confirmar una preautorización."""
    
    identifier = serializers.IntegerField()
    order_hash = serializers.CharField(max_length=255)
    pagopar_transaction_id = serializers.IntegerField()
    transaction_id = serializers.IntegerField()


class CancelPreauthorizationSerializer(serializers.Serializer):
    """Serializer para cancelar una preautorización."""
    
    identifier = serializers.IntegerField()
    pagopar_transaction_id = serializers.IntegerField()
    transaction_id = serializers.IntegerField()


# ============================================================================
# SERIALIZERS PARA INTEGRACIÓN DE MEDIOS DE PAGOS (CHECKOUT)
# ============================================================================

class PagoParPaymentMethodSerializer(serializers.ModelSerializer):
    """Serializer para métodos de pago."""
    
    class Meta:
        model = PagoParPaymentMethod
        fields = [
            'id',
            'method_id',
            'title',
            'description',
            'minimum_amount',
            'commission_percentage',
            'supports_international',
            'is_active',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class PagoParBuyerSerializer(serializers.ModelSerializer):
    """Serializer para compradores."""
    
    class Meta:
        model = PagoParBuyer
        fields = [
            'id',
            'user',
            'document_type',
            'document_number',
            'ruc',
            'full_name',
            'business_name',
            'email',
            'phone',
            'address',
            'address_reference',
            'city',
            'coordinates',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class PagoParOrderItemSerializer(serializers.ModelSerializer):
    """Serializer para items de pedido."""
    
    class Meta:
        model = PagoParOrderItem
        fields = [
            'id',
            'product_id',
            'name',
            'description',
            'quantity',
            'unit_price',
            'total_price',
            'category',
            'city',
            'image_url',
            'seller_phone',
            'seller_address',
            'seller_address_reference',
            'seller_coordinates',
        ]
        read_only_fields = ['id', 'total_price']


class PagoParOrderSerializer(serializers.ModelSerializer):
    """Serializer para pedidos."""
    
    buyer_name = serializers.CharField(source='buyer.full_name', read_only=True)
    items = PagoParOrderItemSerializer(many=True, read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    order_type_display = serializers.CharField(source='get_order_type_display', read_only=True)
    checkout_url_generated = serializers.SerializerMethodField()
    
    class Meta:
        model = PagoParOrder
        fields = [
            'id',
            'buyer',
            'buyer_name',
            'order_id',
            'pagopar_order_number',
            'order_hash',
            'order_type',
            'order_type_display',
            'status',
            'status_display',
            'payment_method',
            'pagopar_payment_method_id',
            'total_amount',
            'summary_description',
            'max_payment_date',
            'payment_date',
            'authorization_number',
            'ticket_number',
            'response_data',
            'checkout_url',
            'checkout_url_generated',
            'items',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'pagopar_order_number',
            'order_hash',
            'authorization_number',
            'ticket_number',
            'response_data',
            'checkout_url',
            'payment_date',
            'created_at',
            'updated_at',
        ]
    
    def get_checkout_url_generated(self, obj):
        """Genera la URL de checkout."""
        return obj.get_checkout_url()


# Serializers para operaciones de checkout

class BuyerDataSerializer(serializers.Serializer):
    """Serializer para datos del comprador en checkout."""
    
    ruc = serializers.CharField(max_length=50, required=False, allow_blank=True)
    email = serializers.EmailField()
    ciudad = serializers.CharField(max_length=100, required=False, allow_blank=True)
    nombre = serializers.CharField(max_length=255)
    telefono = serializers.CharField(max_length=20)
    direccion = serializers.CharField(required=False, allow_blank=True)
    documento = serializers.CharField(max_length=50)
    coordenadas = serializers.CharField(max_length=100, required=False, allow_blank=True)
    razon_social = serializers.CharField(max_length=255, required=False, allow_blank=True)
    tipo_documento = serializers.CharField(max_length=20)
    direccion_referencia = serializers.CharField(required=False, allow_blank=True)


class OrderItemDataSerializer(serializers.Serializer):
    """Serializer para items del pedido en checkout."""
    
    ciudad = serializers.CharField(max_length=100, required=False, allow_blank=True)
    nombre = serializers.CharField(max_length=255)
    cantidad = serializers.IntegerField(min_value=1)
    categoria = serializers.CharField(max_length=100, required=False, allow_blank=True)
    url_imagen = serializers.URLField(required=False, allow_blank=True)
    descripcion = serializers.CharField(required=False, allow_blank=True)
    id_producto = serializers.CharField(max_length=100)
    precio_total = serializers.DecimalField(max_digits=12, decimal_places=2)
    vendedor_telefono = serializers.CharField(max_length=20, required=False, allow_blank=True)
    vendedor_direccion = serializers.CharField(required=False, allow_blank=True)
    vendedor_direccion_referencia = serializers.CharField(required=False, allow_blank=True)
    vendedor_direccion_coordenadas = serializers.CharField(max_length=100, required=False, allow_blank=True)


class InitiateTransactionSerializer(serializers.Serializer):
    """Serializer para iniciar una transacción de checkout."""
    
    order_id = serializers.CharField(max_length=100)
    total_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    buyer = BuyerDataSerializer()
    items = OrderItemDataSerializer(many=True)
    payment_method_id = serializers.IntegerField()
    max_payment_date = serializers.DateTimeField(required=False, allow_null=True)
    summary_description = serializers.CharField(required=False, allow_blank=True)
    order_type = serializers.ChoiceField(
        choices=['VENTA-COMERCIO', 'SERVICIO', 'DONACION'],
        default='VENTA-COMERCIO'
    )


class OrderStatusSerializer(serializers.Serializer):
    """Serializer para consultar estado de pedido."""
    
    order_hash = serializers.CharField(max_length=255)


class ReverseOrderSerializer(serializers.Serializer):
    """Serializer para reversar un pedido."""
    
    order_hash = serializers.CharField(max_length=255)
