# Guía de Integración API - Django PagoPar

Esta guía está diseñada para desarrolladores que instalarán `django-pagopar` como dependencia en sus proyectos Django y consumirán los servicios vía API REST.

---

## Tabla de Contenidos

1. [Instalación](#instalación)
2. [Configuración Inicial](#configuración-inicial)
3. [Autenticación](#autenticación)
4. [Módulo 1: Pagos Recurrentes](#módulo-1-pagos-recurrentes)
5. [Módulo 2: Checkout](#módulo-2-checkout)
6. [Módulo 3: Planes de Suscripción](#módulo-3-planes-de-suscripción)
7. [Webhooks](#webhooks)
8. [Manejo de Errores](#manejo-de-errores)
9. [Ejemplos Completos](#ejemplos-completos)

---

## Instalación

### 1. Instalar la librería

```bash
pip install git+https://github.com/fscoscia/django-pagopar.git

```

### 2. Agregar a INSTALLED_APPS

En tu `settings.py`:

```python
INSTALLED_APPS = [
    # ... tus apps
    'rest_framework',
    'django_pagopar',
]
```

### 3. Configurar credenciales de PagoPar

En tu `settings.py`:

```python
# Credenciales de PagoPar
PAGOPAR_PUBLIC_KEY = 'tu_public_key_aqui'
PAGOPAR_PRIVATE_KEY = 'tu_private_key_aqui'
PAGOPAR_API_URL = 'https://api.pagopar.com'  # Opcional, usa este por defecto

# Configuración de Django REST Framework (opcional)
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
}
```

### 4. Incluir URLs

En tu `urls.py` principal:

```python
from django.urls import path, include

urlpatterns = [
    # ... tus URLs
    path('pagopar/', include('django_pagopar.urls')),
]
```

### 5. Ejecutar migraciones

```bash
python manage.py migrate django_pagopar
```

---

## Configuración Inicial

### Obtener credenciales de PagoPar

1. Regístrate en [PagoPar](https://www.pagopar.com/)
2. Accede al panel de comercio
3. Ve a **Configuración → API**
4. Copia tu `Public Key` y `Private Key`

### Variables de entorno (recomendado)

```python
# settings.py
import os

PAGOPAR_PUBLIC_KEY = os.getenv('PAGOPAR_PUBLIC_KEY')
PAGOPAR_PRIVATE_KEY = os.getenv('PAGOPAR_PRIVATE_KEY')
```

```bash
# .env
PAGOPAR_PUBLIC_KEY=tu_public_key
PAGOPAR_PRIVATE_KEY=tu_private_key
```

---

## Autenticación

Todos los endpoints requieren autenticación. Usa Token Authentication de Django REST Framework:

```bash
# Obtener token
curl -X POST http://tu-dominio.com/api-token-auth/ \
  -H "Content-Type: application/json" \
  -d '{"username": "tu_usuario", "password": "tu_password"}'

# Respuesta
{
  "token": "9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b"
}

# Usar token en requests
curl -X GET http://tu-dominio.com/pagopar/customers/ \
  -H "Authorization: Token 9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b"
```

## Módulo 1: Pagos Recurrentes

Este módulo permite guardar tarjetas de clientes y realizar cobros recurrentes sin que el cliente ingrese sus datos cada vez.

### 📌 Flujo Completo

```
1. Agregar Cliente → 2. Agregar Tarjeta (Web) → 3. Confirmar Tarjeta → 4. Realizar Pagos
```

---

### 1.1 Agregar Cliente

**Endpoint:** `POST /api/pagopar/customers/`

**Request:**

```json
{
    "identifier": 12345,
    "full_name": "María González",
    "email": "maria@example.com",
    "phone": "0981234567"
}
```

**Response:**

```json
{
    "id": 1,
    "identifier": 12345,
    "full_name": "María González",
    "email": "maria@example.com",
    "phone": "0981234567",
    "is_active": true,
    "created_at": "2026-01-09T10:30:00Z"
}
```

**Ejemplo cURL:**

```bash
curl -X POST http://localhost:8000/api/pagopar/customers/ \
  -H "Authorization: Token tu_token" \
  -H "Content-Type: application/json" \
  -d '{
    "identifier": 12345,
    "full_name": "María González",
    "email": "maria@example.com",
    "phone": "0981234567"
  }'
```

**Ejemplo Python (requests):**

```python
import requests

url = "http://localhost:8000/api/pagopar/customers/"
headers = {
    "Authorization": "Token tu_token",
    "Content-Type": "application/json"
}
data = {
    "identifier": 12345,
    "full_name": "María González",
    "email": "maria@example.com",
    "phone": "0981234567"
}

response = requests.post(url, json=data, headers=headers)
customer = response.json()
print(f"Cliente creado: {customer['id']}")
```

---

### 1.2 Agregar Tarjeta (Flujo Web)

Para agregar una tarjeta, el cliente debe ingresar sus datos en la interfaz de PagoPar (uPay o Bancard).

#### Arquitectura del Flujo

```
Frontend (tu app web) ←→ Backend Django (API) ←→ PagoPar API
```

**Objetivo:** obtener el `process_token` desde el backend y renderizar el iframe de uPay en el frontend.

**Endpoints reales de la librería:**

- **Iniciar catastro (backend → PagoPar):** `POST /api/pagopar/cards/add_card/`
- **Confirmar tarjeta (backend → PagoPar):** `POST /api/pagopar/cards/confirm_card/`
- **Listar tarjetas (backend → PagoPar):** `POST /api/pagopar/cards/list_cards/`

---

### Paso 1: Frontend pide al backend iniciar el catastro

**Endpoint (tu backend):** `POST /api/pagopar/cards/add_card/`

**Request:**

```json
{
    "identifier": 12345,
    "url": "https://tu-frontend.com/pagopar/resultado-tarjeta",
    "provider": "uPay"
}
```

**Notas:**

- `identifier` es el identificador del cliente (mismo que usás en PagoPar).
- `url` debe ser **HTTPS** y pública. Es la **URL de retorno** del flujo de catastro (normalmente una ruta del **frontend** donde mostrás “Tarjeta agregada / Error”).
- Recomendación: usá una ruta de frontend (SPA) como `https://tu-frontend.com/pagopar/resultado-tarjeta`.
- Esa misma `url` se reutiliza luego al llamar `confirm_card`.
- `provider` puede ser `uPay` o `Bancard`.

**Response (PagoPar):**

```json
{
    "respuesta": true,
    "resultado": "SelRJiZ4Ma2YwzFslqw8"
}
```

Donde `resultado` es el `process_token`.

---

### Paso 2: Frontend renderiza el iframe uPay

Para uPay, el iframe se arma así:

```text
https://www.pagopar.com/upay-iframe/?id-form={process_token}
```

Ejemplo (React):

```jsx
function AddCardUruPay({ processToken }) {
    const iframeSrc = `https://www.pagopar.com/upay-iframe/?id-form=${encodeURIComponent(processToken)}`;

    return (
        <iframe
            src={iframeSrc}
            width="100%"
            height="600"
            style={{ border: 0 }}
            title="PagoPar - Agregar tarjeta"
        />
    );
}
```

---

### Paso 3: Escuchar el resultado del iframe y confirmar la tarjeta

El iframe de PagoPar puede emitir eventos vía `postMessage`. En tu frontend, escuchá el mensaje y, cuando sea exitoso, llamá a `confirm_card`.

Ejemplo (React):

```jsx
import { useEffect } from "react";

function usePagoParCardMessage({ identifier, apiBaseUrl, token }) {
    useEffect(() => {
        function handler(e) {
            if (e.origin !== "https://www.pagopar.com") return;
            if (!e.data) return;

            if (e.data.status === "add_new_card_success") {
                fetch(`${apiBaseUrl}/api/pagopar/cards/confirm_card/`, {
                    method: "POST",
                    headers: {
                        Authorization: `Token ${token}`,
                        "Content-Type": "application/json",
                    },
                    body: JSON.stringify({
                        identifier,
                        url: "https://tu-frontend.com/pagopar/resultado-tarjeta",
                    }),
                });
            }
        }

        window.addEventListener("message", handler);
        return () => window.removeEventListener("message", handler);
    }, [identifier, apiBaseUrl, token]);
}
```

---

### Paso 4 (opcional): refrescar tarjetas y mostrar al usuario

Luego de confirmar, llamá a `list_cards` para que el backend sincronice y devuelva las tarjetas:

**Endpoint:** `POST /api/pagopar/cards/list_cards/`

```json
{
    "identifier": 12345
}
```

Esto te devuelve el listado con `alias_token`, que es el token que usarás después para pagar con tarjeta guardada.

---

### Consideraciones Frontend

- **CORS**: el backend debe permitir el origen del frontend.
- **HTTPS**: PagoPar requiere HTTPS para el flujo de catastro (en desarrollo usá ngrok).
- **Seguridad**: nunca pases la `private_key` al frontend. El frontend solo consume tu backend.

---

### 1.3 Listar Tarjetas

**Endpoint:** `GET /api/pagopar/customers/{customer_id}/cards/`

**Response:**

```json
[
    {
        "id": 1,
        "alias_token": "f7d4eeeebe7b2f8e924b37d2f7db79df7ee35720",
        "card_number": "************4002",
        "card_type": "Crédito",
        "provider": "uPay",
        "description": "Visa *4002",
        "is_active": true,
        "is_confirmed": true,
        "created_at": "2026-01-09T10:35:00Z"
    }
]
```

**Ejemplo:**

```bash
curl -X GET http://localhost:8000/api/pagopar/customers/1/cards/ \
  -H "Authorization: Token tu_token"
```

---

### 1.4 Realizar Pago con Tarjeta Guardada

Para realizar un pago con una tarjeta guardada, primero debes crear un pedido y luego procesarlo.

**Paso 1: Crear Pedido**

**Endpoint:** `POST /api/pagopar/orders/initiate/`

**Request:**

```json
{
    "order_id": "ORDER-12345",
    "total_amount": 50000,
    "buyer": {
        "ruc": "1234567-0",
        "email": "maria@example.com",
        "ciudad": null,
        "nombre": "María González",
        "telefono": "0981234567",
        "direccion": "",
        "documento": "1234567",
        "coordenadas": "",
        "razon_social": "María González",
        "tipo_documento": "CI",
        "direccion_referencia": null
    },
    "items": [
        {
            "ciudad": "1",
            "nombre": "Producto Ejemplo",
            "cantidad": 1,
            "categoria": "909",
            "url_imagen": "https://example.com/producto.jpg",
            "descripcion": "Descripción del producto",
            "id_producto": 1,
            "precio_total": 50000,
            "vendedor_telefono": "",
            "vendedor_direccion": "",
            "vendedor_direccion_referencia": "",
            "vendedor_direccion_coordenadas": ""
        }
    ],
    "payment_method_id": 9,
    "max_payment_date": "2026-12-31 23:59:59",
    "summary_description": "Compra en tienda"
}
```

**Response:**

```json
{
    "success": true,
    "order_hash": "e44741fe200ace88d5c32bd91887dea665a60a03",
    "order_number": "20419197",
    "message": "Pedido creado exitosamente"
}
```

**Paso 2: Procesar Pago**

**Endpoint:** `POST /api/pagopar/transactions/pay/`

**Request:**

```json
{
    "identificador": 12345,
    "hash_pedido": "e44741fe200ace88d5c32bd91887dea665a60a03",
    "tarjeta": "f7d4eeeebe7b2f8e924b37d2f7db79df7ee35720"
}
```

**Response (Éxito):**

```json
{
    "success": true,
    "transaction_id": 123,
    "ticket_number": "8791234",
    "authorization_number": "123456",
    "amount": 50000,
    "status": "completed",
    "message": "Pago procesado exitosamente"
}
```

**Response (Error):**

```json
{
    "success": false,
    "error": "Verifique su tarjeta con el comercio. Pago no concretado.",
    "error_code": "CARD_NOT_VERIFIED"
}
```

---

### 1.5 Ejemplo Completo: Flujo de Pago Recurrente

```python
import requests

BASE_URL = "http://localhost:8000/api/pagopar"
TOKEN = "tu_token_aqui"
HEADERS = {
    "Authorization": f"Token {TOKEN}",
    "Content-Type": "application/json"
}

# 1. Crear cliente
customer_data = {
    "identifier": 12345,
    "full_name": "María González",
    "email": "maria@example.com",
    "phone": "0981234567"
}
response = requests.post(f"{BASE_URL}/customers/", json=customer_data, headers=HEADERS)
customer = response.json()
print(f" Cliente creado: {customer['id']}")

# 2. Iniciar proceso de agregar tarjeta
add_card_data = {"provider": "uPay"}
response = requests.post(
    f"{BASE_URL}/customers/{customer['id']}/add-card/",
    json=add_card_data,
    headers=HEADERS
)
add_card_response = response.json()
print(f"URL para agregar tarjeta: {add_card_response['add_card_url']}")
print(" Usuario debe completar el proceso en la web...")

# 3. Después de que el usuario agregó la tarjeta, listar tarjetas
response = requests.get(f"{BASE_URL}/customers/{customer['id']}/cards/", headers=HEADERS)
cards = response.json()
if cards:
    card_token = cards[0]['alias_token']
    print(f" Tarjeta disponible: {cards[0]['description']}")

    # 4. Crear pedido
    order_data = {
        "order_id": "ORDER-12345",
        "total_amount": 50000,
        "buyer": {
            "ruc": "1234567-0",
            "email": customer['email'],
            "ciudad": None,
            "nombre": customer['full_name'],
            "telefono": customer['phone'],
            "direccion": "",
            "documento": "1234567",
            "coordenadas": "",
            "razon_social": customer['full_name'],
            "tipo_documento": "CI",
            "direccion_referencia": None
        },
        "items": [{
            "ciudad": "1",
            "nombre": "Suscripción Mensual",
            "cantidad": 1,
            "categoria": "909",
            "url_imagen": "https://example.com/subscription.jpg",
            "descripcion": "Suscripción mensual premium",
            "id_producto": 1,
            "precio_total": 50000,
            "vendedor_telefono": "",
            "vendedor_direccion": "",
            "vendedor_direccion_referencia": "",
            "vendedor_direccion_coordenadas": ""
        }],
        "payment_method_id": 9,
        "max_payment_date": "2026-12-31 23:59:59",
        "summary_description": "Suscripción mensual"
    }

    response = requests.post(f"{BASE_URL}/orders/initiate/", json=order_data, headers=HEADERS)
    order = response.json()
    print(f" Pedido creado: {order['order_hash']}")

    # 5. Procesar pago con tarjeta guardada
    payment_data = {
        "identificador": customer['identifier'],
        "hash_pedido": order['order_hash'],
        "tarjeta": card_token
    }

    response = requests.post(f"{BASE_URL}/transactions/pay/", json=payment_data, headers=HEADERS)
    payment = response.json()

    if payment['success']:
        print(f" Pago exitoso!")
        print(f"   Ticket: {payment['ticket_number']}")
        print(f"   Autorización: {payment['authorization_number']}")
        print(f"   Monto: Gs. {payment['amount']:,}")
    else:
        print(f"Error en pago: {payment['error']}")
```

---

## Módulo 2: Checkout

Este módulo permite crear pedidos y redirigir al usuario al checkout de PagoPar donde puede pagar con múltiples métodos (tarjetas, QR, Tigo Money, etc.).

### Flujo Completo

```
1. Crear Pedido → 2. Redirigir a Checkout → 3. Usuario Paga → 4. Consultar Estado
```

---

### 2.1 Sincronizar Métodos de Pago

Primero, sincroniza los métodos de pago disponibles desde PagoPar:

**Endpoint:** `POST /api/pagopar/payment-methods/sync_from_api/`

**Response:**

```json
{
    "success": true,
    "methods_synced": 15,
    "message": "Métodos de pago sincronizados exitosamente"
}
```

**Ejemplo:**

```bash
curl -X POST http://localhost:8000/api/pagopar/payment-methods/sync_from_api/ \
  -H "Authorization: Token tu_token"
```

---

### 2.2 Listar Métodos de Pago

**Endpoint:** `GET /api/pagopar/payment-methods/`

**Response:**

```json
[
    {
        "id": 1,
        "pagopar_id": 9,
        "name": "Tarjetas de crédito",
        "description": "Visa, Mastercard, American Express",
        "min_amount": 1000,
        "is_active": true
    },
    {
        "id": 2,
        "pagopar_id": 10,
        "name": "Tigo Money",
        "description": "Pago con billetera Tigo Money",
        "min_amount": 1000,
        "is_active": true
    }
]
```

---

### 2.3 Crear Pedido y Obtener URL de Checkout

**Endpoint:** `POST /api/pagopar/orders/initiate/`

**Request:**

```json
{
    "order_id": "ORDER-001",
    "total_amount": 150000,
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
            "nombre": "Notebook HP",
            "cantidad": 1,
            "id_producto": "NB-001",
            "precio_total": 150000,
            "descripcion": "Notebook HP 15.6 pulgadas",
            "url_imagen": "https://example.com/notebook.jpg",
            "categoria": "909",
            "ciudad": "1"
        }
    ],
    "payment_method_id": 9,
    "order_type": "VENTA-COMERCIO"
}
```

**Response:**

```json
{
    "id": 1,
    "order_id": "ORDER-001",
    "order_hash": "abc123def456...",
    "pagopar_order_number": "8791910",
    "checkout_url": "https://checkout.pagopar.com/abc123def456...",
    "status": "pending",
    "total_amount": "150000.00",
    "created_at": "2026-01-09T11:00:00Z"
}
```

**Ejemplo:**

```python
import requests

order_data = {
    "order_id": "ORDER-001",
    "total_amount": 150000,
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
    "items": [{
        "nombre": "Notebook HP",
        "cantidad": 1,
        "id_producto": "NB-001",
        "precio_total": 150000,
        "descripcion": "Notebook HP 15.6 pulgadas",
        "url_imagen": "https://example.com/notebook.jpg",
        "categoria": "909",
        "ciudad": "1"
    }],
    "payment_method_id": 9,
    "order_type": "VENTA-COMERCIO"
}

response = requests.post(
    "http://localhost:8000/api/pagopar/orders/initiate/",
    json=order_data,
    headers={"Authorization": "Token tu_token"}
)

order = response.json()
print(f"Checkout URL: {order['checkout_url']}")

# Redirigir al usuario a order['checkout_url']
```

---

### 2.4 Consultar Estado del Pedido

Después de que el usuario complete el pago en el checkout de PagoPar:

**Endpoint:** `POST /api/pagopar/orders/check_status/`

**Request:**

```json
{
    "order_hash": "abc123def456..."
}
```

**Response (Pagado):**

```json
{
    "pagado": true,
    "fecha_pago": "2026-01-09 11:15:30",
    "monto": 150000,
    "forma_pago": "Tarjeta de crédito",
    "ticket": "8791910",
    "autorizacion": "123456",
    "comprobante": "https://pagopar.com/comprobante/8791910"
}
```

**Response (Pendiente):**

```json
{
    "pagado": false,
    "estado": "pending",
    "message": "Pago pendiente"
}
```

**Ejemplo:**

```python
import requests
import time

# Después de redirigir al usuario al checkout, consultar estado
order_hash = "abc123def456..."

# Polling cada 5 segundos
while True:
    response = requests.post(
        "http://localhost:8000/api/pagopar/orders/check_status/",
        json={"order_hash": order_hash},
        headers={"Authorization": "Token tu_token"}
    )

    status = response.json()

    if status['pagado']:
        print(" Pago confirmado!")
        print(f"Ticket: {status['ticket']}")
        print(f"Monto: Gs. {status['monto']:,}")
        break
    else:
        print(" Esperando pago...")
        time.sleep(5)
```

---

### 2.5 Ejemplo Completo: Checkout

```python
import requests

BASE_URL = "http://localhost:8000/api/pagopar"
TOKEN = "tu_token"
HEADERS = {"Authorization": f"Token {TOKEN}", "Content-Type": "application/json"}

# 1. Crear pedido
order_data = {
    "order_id": "ORDER-001",
    "total_amount": 150000,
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
    "items": [{
        "nombre": "Notebook HP",
        "cantidad": 1,
        "id_producto": "NB-001",
        "precio_total": 150000,
        "descripcion": "Notebook HP 15.6 pulgadas"
    }],
    "payment_method_id": 9
}

response = requests.post(f"{BASE_URL}/orders/initiate/", json=order_data, headers=HEADERS)
order = response.json()

print(f"Pedido creado: {order['order_id']}")
print(f"Checkout URL: {order['checkout_url']}")
print(f"Order Hash: {order['order_hash']}")

# 2. Redirigir al usuario a order['checkout_url']
# En tu frontend: window.location.href = order['checkout_url']

# 3. Después del pago, consultar estado
import time
while True:
    response = requests.post(
        f"{BASE_URL}/orders/check_status/",
        json={"order_hash": order['order_hash']},
        headers=HEADERS
    )

    status = response.json()

    if status.get('pagado'):
        print("Pago confirmado!")
        print(f"Ticket: {status['ticket']}")
        print(f"Monto: Gs. {status['monto']:,}")
        print(f"Forma de pago: {status['forma_pago']}")
        break
    else:
        print("Esperando confirmación de pago...")
        time.sleep(5)
```

## Webhooks

PagoPar puede enviar notificaciones automáticas cuando ocurren eventos (pagos, cancelaciones, etc.).

### Configurar Webhook

1. En el panel de PagoPar, configura tu URL de webhook:

    ```
    https://tu-dominio.com/pagopar/webhook/
    ```

2. La librería ya incluye el endpoint de webhook configurado.

### Procesar Webhooks

```python
# En tu código, escucha las señales de Django
from django.dispatch import receiver
from django_pagopar.signals import payment_successful, order_paid

@receiver(payment_successful)
def handle_payment_success(sender, transaction, **kwargs):
    print(f" Pago exitoso: {transaction.id}")
    # Actualizar tu base de datos
    # Enviar email de confirmación
    # Activar servicios del usuario
    pass

@receiver(order_paid)
def handle_order_paid(sender, order, **kwargs):
    print(f" Pedido pagado: {order.order_id}")
    # Procesar envío
    # Generar factura
    pass
```

---

## Manejo de Errores

Todos los endpoints devuelven errores en formato JSON:

```json
{
    "success": false,
    "error": "Descripción del error",
    "error_code": "CODIGO_ERROR",
    "details": {
        "field": ["Mensaje de error específico"]
    }
}
```

### Códigos de Error Comunes

| Código                | Descripción                       |
| --------------------- | --------------------------------- |
| `INVALID_CREDENTIALS` | Credenciales de PagoPar inválidas |
| `CUSTOMER_NOT_FOUND`  | Cliente no encontrado             |
| `CARD_NOT_FOUND`      | Tarjeta no encontrada             |
| `CARD_NOT_VERIFIED`   | Tarjeta no verificada para pagos  |
| `INSUFFICIENT_FUNDS`  | Fondos insuficientes              |
| `PAYMENT_DECLINED`    | Pago rechazado                    |
| `ORDER_NOT_FOUND`     | Pedido no encontrado              |
| `ORDER_ALREADY_PAID`  | Pedido ya fue pagado              |
| `INVALID_AMOUNT`      | Monto inválido                    |

### Ejemplo de Manejo de Errores

```python
import requests

try:
    response = requests.post(
        "http://localhost:8000/api/pagopar/transactions/pay/",
        json=payment_data,
        headers=headers
    )
    response.raise_for_status()

    result = response.json()

    if result.get('success'):
        print(" Pago exitoso")
    else:
        error_code = result.get('error_code')
        error_msg = result.get('error')

        if error_code == 'CARD_NOT_VERIFIED':
            print("⚠️ La tarjeta debe ser verificada primero")
        elif error_code == 'INSUFFICIENT_FUNDS':
            print("⚠️ Fondos insuficientes")
        else:
            print(f"Error: {error_msg}")

except requests.exceptions.HTTPError as e:
    print(f"Error HTTP: {e}")
except requests.exceptions.ConnectionError:
    print("Error de conexión")
except Exception as e:
    print(f"Error inesperado: {e}")
```

---

## Ejemplos Completos

### Ejemplo 1: E-commerce con Checkout

```python
import requests
from datetime import datetime, timedelta

class PagoParCheckout:
    def __init__(self, base_url, token):
        self.base_url = base_url
        self.headers = {
            "Authorization": f"Token {token}",
            "Content-Type": "application/json"
        }

    def create_order(self, cart, user):
        """Crea un pedido desde un carrito de compras."""

        # Preparar items
        items = []
        for item in cart.items:
            items.append({
                "nombre": item.product.name,
                "cantidad": item.quantity,
                "id_producto": str(item.product.id),
                "precio_total": float(item.total_price),
                "descripcion": item.product.description,
                "url_imagen": item.product.image_url,
                "categoria": "909",
                "ciudad": "1"
            })

        # Preparar comprador
        buyer = {
            "ruc": user.profile.ruc,
            "email": user.email,
            "ciudad": user.profile.city,
            "nombre": user.get_full_name(),
            "telefono": user.profile.phone,
            "direccion": user.profile.address,
            "documento": user.profile.document_number,
            "razon_social": user.get_full_name(),
            "tipo_documento": "CI"
        }

        # Crear pedido
        order_data = {
            "order_id": f"ORDER-{cart.id}",
            "total_amount": float(cart.total),
            "buyer": buyer,
            "items": items,
            "payment_method_id": 9,
            "order_type": "VENTA-COMERCIO"
        }

        response = requests.post(
            f"{self.base_url}/orders/initiate/",
            json=order_data,
            headers=self.headers
        )

        return response.json()

    def check_payment(self, order_hash):
        """Verifica si un pedido fue pagado."""

        response = requests.post(
            f"{self.base_url}/orders/check_status/",
            json={"order_hash": order_hash},
            headers=self.headers
        )

        return response.json()

# Uso
checkout = PagoParCheckout("http://localhost:8000/api/pagopar", "tu_token")

# Crear pedido
order = checkout.create_order(cart=user_cart, user=current_user)
print(f"Redirigir a: {order['checkout_url']}")

# Verificar pago (después del checkout)
status = checkout.check_payment(order['order_hash'])
if status['pagado']:
    print(" Pago confirmado")
```

---

### Ejemplo 2: Sistema de Suscripciones

```python
import requests
from datetime import datetime, timedelta

class SubscriptionManager:
    def __init__(self, base_url, token):
        self.base_url = base_url
        self.headers = {
            "Authorization": f"Token {token}",
            "Content-Type": "application/json"
        }

    def create_customer(self, user):
        """Crea un cliente en PagoPar."""

        data = {
            "identifier": user.id,
            "full_name": user.get_full_name(),
            "email": user.email,
            "phone": user.profile.phone
        }

        response = requests.post(
            f"{self.base_url}/customers/",
            json=data,
            headers=self.headers
        )

        return response.json()

    def get_add_card_url(self, customer_id):
        """Obtiene URL para agregar tarjeta."""

        response = requests.post(
            f"{self.base_url}/customers/{customer_id}/add-card/",
            json={"provider": "uPay"},
            headers=self.headers
        )

        return response.json()['add_card_url']

    def get_customer_cards(self, customer_id):
        """Lista tarjetas del cliente."""

        response = requests.get(
            f"{self.base_url}/customers/{customer_id}/cards/",
            headers=self.headers
        )

        return response.json()

    def charge_subscription(self, customer_id, plan_id, amount):
        """Cobra una suscripción."""

        # Obtener tarjeta del cliente
        cards = self.get_customer_cards(customer_id)
        if not cards:
            raise Exception("Cliente no tiene tarjetas guardadas")

        card_token = cards[0]['alias_token']

        # Crear pedido
        order_data = {
            "order_id": f"SUB-{customer_id}-{datetime.now().timestamp()}",
            "total_amount": amount,
            "buyer": {
                "ruc": "1234567-0",
                "email": "cliente@example.com",
                "ciudad": None,
                "nombre": "Cliente",
                "telefono": "0981234567",
                "documento": "1234567",
                "razon_social": "Cliente",
                "tipo_documento": "CI"
            },
            "items": [{
                "ciudad": "1",
                "nombre": f"Suscripción Plan {plan_id}",
                "cantidad": 1,
                "categoria": "909",
                "id_producto": plan_id,
                "precio_total": amount,
                "descripcion": f"Cobro mensual plan {plan_id}"
            }],
            "payment_method_id": 9,
            "max_payment_date": (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d %H:%M:%S')
        }

        response = requests.post(
            f"{self.base_url}/orders/initiate/",
            json=order_data,
            headers=self.headers
        )

        order = response.json()

        # Procesar pago
        payment_data = {
            "identificador": customer_id,
            "hash_pedido": order['order_hash'],
            "tarjeta": card_token
        }

        response = requests.post(
            f"{self.base_url}/transactions/pay/",
            json=payment_data,
            headers=self.headers
        )

        return response.json()

# Uso
manager = SubscriptionManager("http://localhost:8000/api/pagopar", "tu_token")

# 1. Crear cliente
customer = manager.create_customer(user)

# 2. Obtener URL para agregar tarjeta
add_card_url = manager.get_add_card_url(customer['id'])
print(f"Usuario debe ir a: {add_card_url}")

# 3. Después de agregar tarjeta, cobrar suscripción
payment = manager.charge_subscription(
    customer_id=customer['identifier'],
    plan_id=137,
    amount=50000
)

if payment['success']:
    print(" Suscripción cobrada exitosamente")
else:
    print(f"Error: {payment['error']}")
```

---

## Referencia Rápida de Endpoints

### Clientes

```
POST   /api/pagopar/customers/                    # Crear cliente
GET    /api/pagopar/customers/                    # Listar clientes
GET    /api/pagopar/customers/{id}/               # Obtener cliente
PUT    /api/pagopar/customers/{id}/               # Actualizar cliente
DELETE /api/pagopar/customers/{id}/               # Eliminar cliente
POST   /api/pagopar/customers/{id}/add-card/      # Iniciar agregar tarjeta
GET    /api/pagopar/customers/{id}/cards/         # Listar tarjetas
```

### Tarjetas

```
GET    /api/pagopar/cards/                        # Listar todas las tarjetas
GET    /api/pagopar/cards/{id}/                   # Obtener tarjeta
POST   /api/pagopar/cards/confirm_card/           # Confirmar tarjeta
POST   /api/pagopar/cards/delete_card/            # Eliminar tarjeta
```

### Transacciones

```
GET    /api/pagopar/transactions/                 # Listar transacciones
GET    /api/pagopar/transactions/{id}/            # Obtener transacción
POST   /api/pagopar/transactions/pay/             # Realizar pago
POST   /api/pagopar/transactions/preauthorize/    # Preautorizar
```

### Pedidos (Checkout)

```
GET    /api/pagopar/orders/                       # Listar pedidos
GET    /api/pagopar/orders/{id}/                  # Obtener pedido
POST   /api/pagopar/orders/initiate/              # Crear pedido
POST   /api/pagopar/orders/check_status/          # Consultar estado
POST   /api/pagopar/orders/{id}/reverse/          # Reversar pedido
```

### Métodos de Pago

```
GET    /api/pagopar/payment-methods/              # Listar métodos
POST   /api/pagopar/payment-methods/sync_from_api/ # Sincronizar
```

---

## Seguridad

### Mejores Prácticas

1. **Usa HTTPS en producción**

    ```python
    # settings.py
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    ```

2. **Protege tus credenciales**

    ```python
    # Usa variables de entorno
    PAGOPAR_PRIVATE_KEY = os.getenv('PAGOPAR_PRIVATE_KEY')

    # Nunca las incluyas en el código
    # PAGOPAR_PRIVATE_KEY = 'mi_clave_secreta'
    ```

3. **Valida webhooks**

    ```python
    # La librería valida automáticamente los webhooks
    # usando el token de PagoPar
    ```

4. **Limita intentos de pago**

    ```python
    from django.core.cache import cache

    def check_payment_attempts(customer_id):
        key = f"payment_attempts_{customer_id}"
        attempts = cache.get(key, 0)

        if attempts >= 3:
            raise Exception("Demasiados intentos de pago")

        cache.set(key, attempts + 1, 3600)  # 1 hora
    ```

---

## 🐛 Troubleshooting

### Error: "Invalid credentials"

- Verifica que `PAGOPAR_PUBLIC_KEY` y `PAGOPAR_PRIVATE_KEY` estén correctos
- Asegúrate de estar usando las credenciales del ambiente correcto (sandbox/producción)

### Error: "Verifique su tarjeta con el comercio"

- La tarjeta no está verificada o autorizada
- En ambiente de prueba, usa tarjetas de prueba proporcionadas por PagoPar
- En producción, el cliente debe agregar una tarjeta real

### Error: "Order not found"

- El `order_hash` es incorrecto
- El pedido expiró (verifica `max_payment_date`)
- El pedido fue cancelado

### Webhook no se recibe

- Verifica que la URL esté configurada correctamente en el panel de PagoPar
- Asegúrate de que la URL sea accesible públicamente (usa ngrok para desarrollo)
- Verifica los logs de Django para ver si hay errores
