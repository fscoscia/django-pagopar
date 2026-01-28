# Django PagoPar v2.0.0

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue)](https://www.python.org/downloads/)
[![Django Version](https://img.shields.io/badge/django-3.2%2B-green)](https://www.djangoproject.com/)

Librería Django para integración completa con la API de PagoPar. Diseñada para ser instalada como dependencia en múltiples proyectos Django y consumida vía API REST.

## Módulos

1. **Pagos Recurrentes** - Catastro de tarjetas y cobros con tarjetas guardadas
2. **Checkout** - Pasarela de pago completa con múltiples métodos de pago

## Características

### Módulo de Pagos Recurrentes

- Gestión de clientes
- Catastro de tarjetas (Bancard y uPay)
- Pagos recurrentes
- Preautorizaciones
- Confirmación y cancelación de preautorizaciones

### Módulo de Checkout (NUEVO en v2.0)

- Creación de pedidos/órdenes
- Múltiples métodos de pago (Tarjetas, QR, Tigo Money, Zimple, etc.)
- Checkout hosted de PagoPar
- Consulta de estado de pedidos
- Reversión de pagos
- Gestión de compradores

## Instalación

```bash
pip install git+https://github.com/fscoscia/django-pagopar.git
```

## Configuración

### 1. Agrega la aplicación a `INSTALLED_APPS`

```python
INSTALLED_APPS = [
    ...
    'rest_framework',
    'django_pagopar',
]
```

### 2. Configura tus credenciales de PagoPar en `settings.py`

```python
PAGOPAR_PUBLIC_KEY = 'tu_public_key'
PAGOPAR_PRIVATE_KEY = 'tu_private_key'
PAGOPAR_API_URL = 'https://api.pagopar.com'  # Opcional, usa este por defecto
```

### 3. Ejecuta las migraciones

```bash
python manage.py migrate django_pagopar
```

### 4. Incluye las URLs en tu proyecto

```python
from django.urls import path, include

urlpatterns = [
    ...
    path('pagopar/', include('django_pagopar.urls')),
]
```

## Uso

### Cliente Python

#### Inicializar el cliente

```python
from django_pagopar.client import PagoParClient

client = PagoParClient()
```

## Uso

### MÓDULO 1: Pagos Recurrentes

#### Cliente Python - Agregar un cliente

```python
response = client.add_customer(
    identificador=1,
    nombre_apellido="Juan Pérez",
    email="juan@example.com",
    celular="0981234567"
)
```

#### Agregar una tarjeta

```python
response = client.add_card(
    identificador=1,
    url="https://tudominio.com/callback",
    proveedor="Bancard"  # o "uPay"
)
```

#### Listar tarjetas

```python
cards = client.list_cards(identificador=1)
for card in cards:
    print(f"{card['tarjeta_numero']} - {card['descripcion']}")
```

#### Confirmar tarjeta

```python
response = client.confirm_card(
    identificador=1,
    url="https://tudominio.com/callback"
)
```

#### Eliminar tarjeta

```python
response = client.delete_card(
    identificador=1,
    tarjeta="token_de_tarjeta"
)
```

#### Realizar un pago

```python
payment = client.pay(
    identificador=1,
    hash_pedido="hash_del_pedido",
    tarjeta="token_de_tarjeta"
)
```

#### Preautorizar un pago

```python
preauth = client.preauthorize(
    identificador=1,
    tarjeta=77,
    monto=10000,  # Monto en guaraníes
    descripcion="Pago de suscripción",
    id_transaccion=123
)
```

#### Confirmar preautorización

```python
confirm = client.confirm_preauthorization(
    identificador=1,
    hash_pedido="hash_del_pedido",
    transaccion=8302771,
    id_transaccion=123
)
```

#### Cancelar preautorización

```python
cancel = client.cancel_preauthorization(
    identificador=1,
    transaccion=8302771,
    id_transaccion=123
)
```

### Modelos Django

```python
from django_pagopar.models import PagoParCustomer, PagoParCard, PagoParTransaction

# Obtener cliente
customer = PagoParCustomer.objects.get(identifier=1)

# Obtener tarjetas del cliente
cards = customer.cards.filter(is_active=True)

# Obtener transacciones
transactions = PagoParTransaction.objects.filter(
    customer=customer,
    status='completed'
)
```

### API REST

La librería expone los siguientes endpoints:

#### Clientes

- `GET /api/pagopar/customers/` - Listar clientes
- `POST /api/pagopar/customers/` - Crear cliente
- `GET /api/pagopar/customers/{id}/` - Obtener cliente
- `PUT /api/pagopar/customers/{id}/` - Actualizar cliente
- `DELETE /api/pagopar/customers/{id}/` - Eliminar cliente

#### Tarjetas

- `GET /api/pagopar/cards/` - Listar tarjetas
- `GET /api/pagopar/cards/{id}/` - Obtener tarjeta
- `POST /api/pagopar/cards/add_card/` - Agregar tarjeta
- `POST /api/pagopar/cards/list_cards/` - Listar tarjetas de un cliente
- `POST /api/pagopar/cards/confirm_card/` - Confirmar tarjeta
- `POST /api/pagopar/cards/delete_card/` - Eliminar tarjeta

#### Transacciones

- `GET /api/pagopar/transactions/` - Listar transacciones
- `GET /api/pagopar/transactions/{id}/` - Obtener transacción
- `POST /api/pagopar/transactions/pay/` - Realizar pago
- `POST /api/pagopar/transactions/preauthorize/` - Crear preautorización
- `POST /api/pagopar/transactions/{id}/confirm_preauthorization/` - Confirmar preautorización
- `POST /api/pagopar/transactions/{id}/cancel_preauthorization/` - Cancelar preautorización

#### Ejemplo de uso de la API

```bash
# Crear cliente
curl -X POST http://localhost:8000/api/pagopar/customers/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Token tu_token" \
  -d '{
    "identifier": 1,
    "full_name": "Juan Pérez",
    "email": "juan@example.com",
    "phone": "0981234567"
  }'

# Listar tarjetas
curl -X POST http://localhost:8000/api/pagopar/cards/list_cards/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Token tu_token" \
  -d '{"identifier": 1}'
```

### Señales

Puedes escuchar eventos de PagoPar usando señales de Django:

```python
from django.dispatch import receiver
from django_pagopar.signals import (
    payment_successful,
    payment_failed,
    card_added,
    preauthorization_created
)

@receiver(payment_successful)
def handle_payment_success(sender, transaction, **kwargs):
    print(f"Pago exitoso: {transaction.id}")
    # Actualizar el estado de tu pedido, enviar emails, etc.

@receiver(payment_failed)
def handle_payment_failure(sender, transaction, error, **kwargs):
    print(f"Pago fallido: {error}")
    # Notificar al usuario, registrar el error, etc.

@receiver(card_added)
def handle_card_added(sender, **kwargs):
    print("Nueva tarjeta agregada")

@receiver(preauthorization_created)
def handle_preauth_created(sender, transaction, **kwargs):
    print(f"Preautorización creada: {transaction.id}")
```

### Señales disponibles

- `customer_created` - Cliente creado
- `customer_updated` - Cliente actualizado
- `card_added` - Tarjeta agregada
- `card_confirmed` - Tarjeta confirmada
- `card_deleted` - Tarjeta eliminada
- `payment_initiated` - Pago iniciado
- `payment_successful` - Pago exitoso
- `payment_failed` - Pago fallido
- `preauthorization_created` - Preautorización creada
- `preauthorization_confirmed` - Preautorización confirmada
- `preauthorization_cancelled` - Preautorización cancelada
- `preauthorization_failed` - Preautorización fallida
- `transaction_created` - Transacción creada
- `transaction_updated` - Transacción actualizada
- `transaction_completed` - Transacción completada

## Estructura del Proyecto

```
django-pagopar/
├── django_pagopar/
│   ├── __init__.py
│   ├── admin.py          # Admin personalizado
│   ├── apps.py           # Configuración de la app
│   ├── client.py         # Cliente de la API de PagoPar
│   ├── exceptions.py     # Excepciones personalizadas
│   ├── models.py         # Modelos Django
│   ├── serializers.py    # Serializers DRF
│   ├── signals.py        # Señales de Django
│   ├── urls.py           # URLs de la API
│   ├── views.py          # Vistas DRF
│   └── migrations/       # Migraciones
├── setup.py
├── setup.cfg
├── pyproject.toml
├── requirements.txt
├── README.md
├── LICENSE
└── MANIFEST.in
```

---

## MÓDULO 2: Checkout / Integración de Medios de Pagos

### Flujo Completo de Checkout

```python
from django_pagopar.client import PagoParClient
from django_pagopar.models import PagoParOrder, PagoParBuyer

client = PagoParClient()
```

### 1. Sincronizar Métodos de Pago

Primero, sincroniza los métodos de pago disponibles desde PagoPar:

```python
# Desde el cliente Python
methods = client.get_payment_methods()

# O desde la API REST
POST /api/pagopar/payment-methods/sync_from_api/
```

Esto creará/actualizará los métodos de pago en tu base de datos:

- Tarjetas de crédito (Visa, Mastercard, Amex, etc.)
- Pago QR
- Tigo Money
- Zimple
- Billetera Personal
- Transferencia Bancaria
- PIX
- Y más...

### 2. Crear un Pedido / Iniciar Checkout

#### Opción A: Usando el Cliente Python

```python
# Datos del comprador
buyer_data = {
    'ruc': '4247903-7',
    'email': 'cliente@example.com',
    'ciudad': 'Asunción',
    'nombre': 'Juan Pérez',
    'telefono': '0981234567',
    'direccion': 'Av. Mariscal López 1234',
    'documento': '4247903',
    'coordenadas': '',
    'razon_social': 'Juan Pérez',
    'tipo_documento': 'CI',
    'direccion_referencia': 'Cerca del shopping'
}

# Items del pedido
items = [
    {
        'ciudad': 'Asunción',
        'nombre': 'Producto Ejemplo',
        'cantidad': 2,
        'categoria': '909',
        'url_imagen': 'https://example.com/producto.jpg',
        'descripcion': 'Descripción del producto',
        'id_producto': '12345',
        'precio_total': 50000,  # En guaraníes
        'vendedor_telefono': '',
        'vendedor_direccion': '',
        'vendedor_direccion_referencia': '',
        'vendedor_direccion_coordenadas': ''
    }
]

# Iniciar transacción
response = client.initiate_transaction(
    order_id='ORDER-001',
    total_amount=50000,
    buyer=buyer_data,
    items=items,
    payment_method_id=9,  # ID del método de pago (ej: 9 = Tarjetas)
    max_payment_date='2025-12-31 23:59:59',
    summary_description='Compra en tienda online',
    order_type='VENTA-COMERCIO'
)

# Respuesta incluye:
# - order_hash: Hash del pedido para consultas
# - order_number: Número de pedido en PagoPar
order_hash = response['resultado'][0]['data']
order_number = response['resultado'][0]['pedido']

# URL de checkout
checkout_url = f"https://checkout.pagopar.com/{order_hash}"
```

#### Opción B: Usando la API REST

```bash
curl -X POST http://localhost:8000/api/pagopar/orders/initiate/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Token tu_token" \
  -d '{
    "order_id": "ORDER-001",
    "total_amount": 50000,
    "buyer": {
      "ruc": "4247903-7",
      "email": "cliente@example.com",
      "ciudad": "Asunción",
      "nombre": "Juan Pérez",
      "telefono": "0981234567",
      "direccion": "Av. Mariscal López 1234",
      "documento": "4247903",
      "razon_social": "Juan Pérez",
      "tipo_documento": "CI"
    },
    "items": [
      {
        "nombre": "Producto Ejemplo",
        "cantidad": 2,
        "id_producto": "12345",
        "precio_total": 50000,
        "descripcion": "Descripción del producto"
      }
    ],
    "payment_method_id": 9,
    "order_type": "VENTA-COMERCIO"
  }'
```

Respuesta:

```json
{
  "id": 1,
  "order_id": "ORDER-001",
  "order_hash": "abc123...",
  "pagopar_order_number": "8791910",
  "checkout_url": "https://checkout.pagopar.com/abc123...",
  "status": "pending",
  "total_amount": "50000.00",
  "buyer": {...},
  "items": [...]
}
```

### 3. Redirigir al Usuario al Checkout

```python
# En tu vista de Django
from django.shortcuts import redirect

def checkout_view(request):
    # ... crear pedido ...
    return redirect(order.checkout_url)
```

### 4. Consultar Estado del Pedido

Después de que el usuario complete el pago:

```python
# Usando el cliente Python
status = client.get_order_status(order_hash)

if status.get('pagado'):
    print("Pago exitoso!")
    print(f"Fecha: {status['fecha_pago']}")
    print(f"Monto: {status['monto']}")
    print(f"Método: {status['forma_pago']}")
```

O usando la API REST:

```bash
curl -X POST http://localhost:8000/api/pagopar/orders/check_status/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Token tu_token" \
  -d '{"order_hash": "abc123..."}'
```

### 5. Reversar un Pedido (Opcional)

Si necesitas cancelar/reversar un pago:

```python
# Usando el cliente Python
response = client.reverse_order(order_hash)

# O usando la API REST
POST /api/pagopar/orders/{id}/reverse/
```

### Modelos Django para Checkout

```python
from django_pagopar.models import (
    PagoParPaymentMethod,
    PagoParBuyer,
    PagoParOrder,
    PagoParOrderItem,
)

# Obtener métodos de pago activos
methods = PagoParPaymentMethod.objects.filter(is_active=True)

# Obtener pedidos de un comprador
buyer = PagoParBuyer.objects.get(document_number='4247903')
orders = buyer.orders.all()

# Obtener pedidos pagados
paid_orders = PagoParOrder.objects.filter(status='paid')

# Obtener items de un pedido
order = PagoParOrder.objects.get(order_id='ORDER-001')
items = order.items.all()
```

### API REST Endpoints - Checkout

#### Métodos de Pago

```
GET    /api/pagopar/payment-methods/              # Listar métodos
GET    /api/pagopar/payment-methods/{id}/         # Obtener método
POST   /api/pagopar/payment-methods/sync_from_api/ # Sincronizar
```

#### Compradores

```
GET    /api/pagopar/buyers/           # Listar compradores
POST   /api/pagopar/buyers/           # Crear comprador
GET    /api/pagopar/buyers/{id}/      # Obtener comprador
PUT    /api/pagopar/buyers/{id}/      # Actualizar comprador
DELETE /api/pagopar/buyers/{id}/      # Eliminar comprador
```

#### Pedidos

```
GET    /api/pagopar/orders/              # Listar pedidos
GET    /api/pagopar/orders/{id}/         # Obtener pedido
POST   /api/pagopar/orders/initiate/     # Iniciar checkout
POST   /api/pagopar/orders/check_status/ # Consultar estado
POST   /api/pagopar/orders/{id}/reverse/ # Reversar pedido
```

#### Items de Pedido

```
GET    /api/pagopar/order-items/         # Listar items
GET    /api/pagopar/order-items/{id}/    # Obtener item
```

### Señales para Checkout

```python
from django.dispatch import receiver
from django_pagopar.signals import (
    order_created,
    order_paid,
    order_cancelled,
    order_reversed,
    buyer_created,
    payment_methods_updated,
)

@receiver(order_created)
def handle_order_created(sender, order, **kwargs):
    print(f"Nuevo pedido creado: {order.order_id}")
    # Enviar email de confirmación, etc.

@receiver(order_paid)
def handle_order_paid(sender, order, **kwargs):
    print(f"Pedido pagado: {order.order_id}")
    # Procesar envío, generar factura, etc.

@receiver(order_cancelled)
def handle_order_cancelled(sender, order, **kwargs):
    print(f"Pedido cancelado: {order.order_id}")
    # Notificar al usuario

@receiver(order_reversed)
def handle_order_reversed(sender, order, **kwargs):
    print(f"Pedido reversado: {order.order_id}")
    # Procesar devolución
```

### Ejemplo Completo: Vista de Checkout

```python
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django_pagopar.client import PagoParClient
from django_pagopar.models import PagoParOrder, PagoParBuyer

@login_required
def create_checkout(request):
    """Crea un pedido y redirige al checkout de PagoPar."""

    # Obtener carrito del usuario
    cart = request.user.cart

    # Preparar datos del comprador
    buyer_data = {
        'ruc': request.user.profile.ruc,
        'email': request.user.email,
        'ciudad': request.user.profile.city,
        'nombre': request.user.get_full_name(),
        'telefono': request.user.profile.phone,
        'direccion': request.user.profile.address,
        'documento': request.user.profile.document_number,
        'razon_social': request.user.get_full_name(),
        'tipo_documento': 'CI',
    }

    # Preparar items
    items = []
    for item in cart.items.all():
        items.append({
            'nombre': item.product.name,
            'cantidad': item.quantity,
            'id_producto': str(item.product.id),
            'precio_total': float(item.total_price),
            'descripcion': item.product.description,
            'url_imagen': item.product.image.url if item.product.image else '',
        })

    # Crear pedido
    client = PagoParClient()
    response = client.initiate_transaction(
        order_id=f"ORDER-{cart.id}",
        total_amount=float(cart.total),
        buyer=buyer_data,
        items=items,
        payment_method_id=9,  # Tarjetas de crédito
        order_type='VENTA-COMERCIO'
    )

    if response.get('respuesta'):
        order_hash = response['resultado'][0]['data']
        checkout_url = f"https://checkout.pagopar.com/{order_hash}"

        # Guardar order_hash en tu modelo
        cart.pagopar_order_hash = order_hash
        cart.save()

        return redirect(checkout_url)
    else:
        return render(request, 'error.html', {
            'message': 'Error al crear el pedido'
        })

@login_required
def payment_callback(request):
    """Callback después del pago."""

    order_hash = request.GET.get('order_hash')

    # Consultar estado
    client = PagoParClient()
    status = client.get_order_status(order_hash)

    if status.get('pagado'):
        # Actualizar tu pedido
        cart = Cart.objects.get(pagopar_order_hash=order_hash)
        cart.status = 'paid'
        cart.save()

        return render(request, 'payment_success.html', {
            'order': cart,
            'payment_info': status
        })
    else:
        return render(request, 'payment_failed.html')
```

---

## Comparación de Módulos

| Característica      | Pagos Recurrentes         | Checkout                         |
| ------------------- | ------------------------- | -------------------------------- |
| **Uso Principal**   | Cobros automáticos        | Ventas online                    |
| **Tarjetas**        | Catastradas               | No requiere catastro             |
| **Métodos de Pago** | Solo tarjetas             | Múltiples (QR, Tigo Money, etc.) |
| **Flujo**           | Backend a backend         | Redirige a checkout              |
| **Mejor para**      | Suscripciones, membresías | E-commerce, ventas puntuales     |

---

## Admin de Django

La librería incluye admin personalizado para todos los modelos:

### Pagos Recurrentes

- **Clientes**: Filtros por estado, búsqueda por nombre/email
- **Tarjetas**: Filtros por tipo/proveedor, badges de estado
- **Transacciones**: Badges de estado, filtros múltiples
- **Webhooks**: Estado de procesamiento

### Checkout

- **Métodos de Pago**: Gestión de métodos disponibles
- **Compradores**: Información completa del comprador
- **Pedidos**: Vista con items inline, badges de estado
- **Items**: Detalles de productos

## Desarrollo

### Configurar entorno de desarrollo

```bash
git clone https://github.com/tuusuario/django-pagopar.git
cd django-pagopar
python -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate
pip install -e .
pip install -r requirements.txt
```

### Ejecutar migraciones

```bash
python manage.py makemigrations
python manage.py migrate
```

### Crear superusuario

```bash
python manage.py createsuperuser
```

## Enlaces Útiles

- [Documentación de PagoPar](https://www.pagopar.com/)
- [Django Documentation](https://docs.djangoproject.com/)
- [Django REST Framework](https://www.django-rest-framework.org/)

## Autor

**Fabrizio Coscia** - [fabricoscia@gmail.com](mailto:fabricoscia@gmail.com)
