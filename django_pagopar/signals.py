"""Señales de Django para eventos de PagoPar."""

from django.dispatch import Signal

# Señales para clientes
customer_created = Signal()
customer_updated = Signal()

# Señales para tarjetas
card_added = Signal()
card_confirmed = Signal()
card_deleted = Signal()

# Señales para pagos
payment_initiated = Signal()
payment_successful = Signal()
payment_failed = Signal()

# Señales para preautorizaciones
preauthorization_created = Signal()
preauthorization_confirmed = Signal()
preauthorization_cancelled = Signal()
preauthorization_failed = Signal()

# Señales para transacciones
transaction_created = Signal()
transaction_updated = Signal()
transaction_completed = Signal()

# Señales para pedidos/órdenes (checkout)
order_created = Signal()
order_paid = Signal()
order_cancelled = Signal()
order_reversed = Signal()
order_expired = Signal()

# Señales para compradores
buyer_created = Signal()
buyer_updated = Signal()

# Señales para métodos de pago
payment_methods_updated = Signal()
