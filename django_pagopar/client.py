"""Cliente para la API de PagoPar."""

import hashlib
import logging
from typing import Dict, Any, Optional, List

import requests
from django.conf import settings

from .exceptions import (
    PagoParAPIException,
    PagoParAuthenticationException,
    PagoParConfigurationException,
    PagoParValidationException,
)

logger = logging.getLogger(__name__)


class PagoParClient:
    """Cliente para interactuar con la API de PagoPar."""
    
    API_VERSION = '3.0'
    DEFAULT_API_URL = 'https://api.pagopar.com'
    
    def __init__(self, public_key: Optional[str] = None, private_key: Optional[str] = None, 
                 api_url: Optional[str] = None):
        """
        Inicializa el cliente de PagoPar.
        
        Args:
            public_key: Clave pública de PagoPar (opcional, se obtiene de settings)
            private_key: Clave privada de PagoPar (opcional, se obtiene de settings)
            api_url: URL base de la API (opcional, se obtiene de settings)
        """
        self.public_key = public_key or getattr(settings, 'PAGOPAR_PUBLIC_KEY', None)
        self.private_key = private_key or getattr(settings, 'PAGOPAR_PRIVATE_KEY', None)
        self.api_url = api_url or getattr(settings, 'PAGOPAR_API_URL', self.DEFAULT_API_URL)
        
        if not self.public_key or not self.private_key:
            raise PagoParConfigurationException(
                "PAGOPAR_PUBLIC_KEY y PAGOPAR_PRIVATE_KEY deben estar configurados en settings.py"
            )
    
    def _generate_token(self) -> str:
        """
        Genera el token de autenticación SHA1.
        
        Returns:
            Token SHA1 generado
        """
        concatenated = f"{self.private_key}PAGO-RECURRENTE"
        return hashlib.sha1(concatenated.encode()).hexdigest()
    
    def _make_request(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Realiza una petición a la API de PagoPar.
        
        Args:
            endpoint: Endpoint de la API
            data: Datos a enviar
            
        Returns:
            Respuesta de la API
            
        Raises:
            PagoParAPIException: Si hay un error en la petición
        """
        url = f"{self.api_url}/api/pago-recurrente/{self.API_VERSION}/{endpoint}/"
        
        # Agregar token y token_publico a los datos
        data['token'] = self._generate_token()
        data['token_publico'] = self.public_key
        
        try:
            logger.debug(f"Realizando petición a {url}")
            response = requests.post(url, json=data, timeout=30)
            response.raise_for_status()
            
            json_response = response.json()
            logger.debug(f"Respuesta recibida: {json_response}")
            
            # Verificar si la respuesta indica un error
            if not json_response.get('respuesta', False):
                error_message = json_response.get('resultado', 'Error desconocido')
                raise PagoParAPIException(
                    error_message,
                    status_code=response.status_code,
                    response_data=json_response
                )
            
            return json_response
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error en petición a PagoPar: {str(e)}")
            raise PagoParAPIException(f"Error de conexión con PagoPar: {str(e)}")
    
    def add_customer(self, identificador: int, nombre_apellido: str, 
                    email: str, celular: str) -> Dict[str, Any]:
        """
        Agrega un nuevo cliente en PagoPar.
        
        Args:
            identificador: ID único del cliente en tu sistema
            nombre_apellido: Nombre completo del cliente
            email: Email del cliente
            celular: Número de celular del cliente
            
        Returns:
            Respuesta de la API con los datos del cliente creado
        """
        if not all([identificador, nombre_apellido, email, celular]):
            raise PagoParValidationException("Todos los campos son requeridos")
        
        data = {
            'identificador': identificador,
            'nombre_apellido': nombre_apellido,
            'email': email,
            'celular': celular,
        }
        
        return self._make_request('agregar-cliente', data)
    
    def add_card(self, identificador: int, url: str, 
                proveedor: str = 'Bancard') -> Dict[str, Any]:
        """
        Inicia el proceso de agregar una tarjeta.
        
        Args:
            identificador: ID del cliente
            url: URL de callback después de agregar la tarjeta
            proveedor: Proveedor de pago ('Bancard' o 'uPay')
            
        Returns:
            Respuesta con el token para agregar la tarjeta
        """
        if proveedor not in ['Bancard', 'uPay']:
            raise PagoParValidationException("Proveedor debe ser 'Bancard' o 'uPay'")
        
        data = {
            'identificador': identificador,
            'url': url,
            'proveedor': proveedor,
        }
        
        return self._make_request('agregar-tarjeta', data)
    
    def list_cards(self, identificador: int) -> List[Dict[str, Any]]:
        """
        Lista todas las tarjetas de un cliente.
        
        Args:
            identificador: ID del cliente
            
        Returns:
            Lista de tarjetas del cliente
        """
        data = {'identificador': identificador}
        response = self._make_request('listar-tarjeta', data)
        return response.get('resultado', [])
    
    def confirm_card(self, identificador: int, url: str) -> Dict[str, Any]:
        """
        Confirma la tarjeta agregada.
        
        Args:
            identificador: ID del cliente
            url: URL de callback
            
        Returns:
            Respuesta de confirmación
        """
        data = {
            'identificador': identificador,
            'url': url,
        }
        
        return self._make_request('confirmar-tarjeta', data)
    
    def delete_card(self, identificador: int, tarjeta: str) -> Dict[str, Any]:
        """
        Elimina una tarjeta del cliente.
        
        Args:
            identificador: ID del cliente
            tarjeta: Token de la tarjeta a eliminar
            
        Returns:
            Respuesta de confirmación
        """
        data = {
            'identificador': identificador,
            'tarjeta': tarjeta,
        }
        
        return self._make_request('eliminar-tarjeta', data)
    
    def pay(self, identificador: int, hash_pedido: str, tarjeta: str) -> Dict[str, Any]:
        """
        Realiza un pago con una tarjeta catastrada.
        
        Args:
            identificador: ID del cliente
            hash_pedido: Hash del pedido a pagar
            tarjeta: Token de la tarjeta
            
        Returns:
            Respuesta del pago
        """
        data = {
            'identificador': identificador,
            'hash_pedido': hash_pedido,
            'tarjeta': tarjeta,
        }
        
        return self._make_request('pagar', data)
    
    def preauthorize(self, identificador: int, tarjeta: int, monto: int,
                    descripcion: str, id_transaccion: int) -> Dict[str, Any]:
        """
        Crea una preautorización de pago.
        
        Args:
            identificador: ID del cliente
            tarjeta: ID de la tarjeta
            monto: Monto a preautorizar (en guaraníes)
            descripcion: Descripción de la transacción
            id_transaccion: ID único de la transacción en tu sistema
            
        Returns:
            Respuesta con los datos de la preautorización
        """
        if monto <= 0:
            raise PagoParValidationException("El monto debe ser mayor a 0")
        
        data = {
            'identificador': identificador,
            'tarjeta': tarjeta,
            'monto': monto,
            'descripcion': descripcion,
            'id_transaccion': id_transaccion,
        }
        
        return self._make_request('preautorizar', data)
    
    def confirm_preauthorization(self, identificador: int, hash_pedido: str,
                                transaccion: int, id_transaccion: int) -> Dict[str, Any]:
        """
        Confirma una preautorización y ejecuta el pago.
        
        Args:
            identificador: ID del cliente
            hash_pedido: Hash del pedido
            transaccion: ID de la transacción de PagoPar
            id_transaccion: ID de la transacción en tu sistema
            
        Returns:
            Respuesta de confirmación
        """
        data = {
            'identificador': identificador,
            'hash_pedido': hash_pedido,
            'transaccion': transaccion,
            'id_transaccion': id_transaccion,
        }
        
        return self._make_request('confirmar-preautorizacion', data)
    
    def cancel_preauthorization(self, identificador: int, transaccion: int,
                               id_transaccion: int) -> Dict[str, Any]:
        """
        Cancela una preautorización.
        
        Args:
            identificador: ID del cliente
            transaccion: ID de la transacción de PagoPar
            id_transaccion: ID de la transacción en tu sistema
            
        Returns:
            Respuesta de cancelación
        """
        data = {
            'identificador': identificador,
            'transaccion': transaccion,
            'id_transaccion': id_transaccion,
        }
        
        return self._make_request('cancelar-preautorizacion', data)
    
    # ========================================================================
    # MÉTODOS PARA INTEGRACIÓN DE MEDIOS DE PAGOS (CHECKOUT)
    # ========================================================================
    
    def initiate_transaction(self, order_id: str, total_amount: float, 
                            buyer: dict, items: list, payment_method_id: int,
                            max_payment_date: str = None, summary_description: str = "",
                            order_type: str = "VENTA-COMERCIO") -> dict:
        """
        Inicia una transacción de checkout.
        
        Args:
            order_id: ID único del pedido en tu sistema
            total_amount: Monto total del pedido
            buyer: Diccionario con datos del comprador:
                - ruc: RUC del comprador
                - email: Email del comprador
                - ciudad: Ciudad (opcional)
                - nombre: Nombre completo
                - telefono: Teléfono
                - direccion: Dirección (opcional)
                - documento: Número de documento
                - coordenadas: Coordenadas GPS (opcional)
                - razon_social: Razón social
                - tipo_documento: Tipo de documento (CI, RUC, etc.)
                - direccion_referencia: Referencia de dirección (opcional)
            items: Lista de items del pedido, cada uno con:
                - ciudad: Ciudad
                - nombre: Nombre del producto
                - cantidad: Cantidad
                - categoria: ID de categoría
                - public_key: Clave pública
                - url_imagen: URL de la imagen
                - descripcion: Descripción
                - id_producto: ID del producto
                - precio_total: Precio total
                - vendedor_telefono: Teléfono del vendedor (opcional)
                - vendedor_direccion: Dirección del vendedor (opcional)
                - vendedor_direccion_referencia: Referencia (opcional)
                - vendedor_direccion_coordenadas: Coordenadas (opcional)
            payment_method_id: ID del método de pago
            max_payment_date: Fecha máxima de pago (formato: YYYY-MM-DD HH:MM:SS)
            summary_description: Descripción resumen del pedido
            order_type: Tipo de pedido (VENTA-COMERCIO, SERVICIO, DONACION)
        
        Returns:
            Diccionario con:
            - respuesta: bool indicando éxito
            - resultado: Lista con data (hash del pedido) y pedido (número)
        """
        # Generar token: SHA1(private_key + order_id + total_amount)
        # Convertir monto a float y luego a string (igual que JavaScript parseFloat)
        amount_float = float(total_amount)
        
        # JavaScript String(parseFloat(10000)) da "10000" sin decimales
        # Python str(float(10000)) da "10000.0" con decimales
        # Necesitamos replicar el comportamiento de JavaScript
        if amount_float == int(amount_float):
            # Es un número entero, no agregar .0
            amount_str = str(int(amount_float))
        else:
            # Tiene decimales, mantenerlos
            amount_str = str(amount_float)
        
        token_string = f"{self.private_key}{order_id}{amount_str}"
        token = hashlib.sha1(token_string.encode()).hexdigest()
        
        # Asegurar que todos los items tengan public_key
        for item in items:
            if 'public_key' not in item:
                item['public_key'] = self.public_key
        
        data = {
            'token': token,
            'comprador': buyer,
            'public_key': self.public_key,
            'monto_total': total_amount,
            'tipo_pedido': order_type,
            'compras_items': items,
            'fecha_maxima_pago': max_payment_date,
            'id_pedido_comercio': order_id,
            'descripcion_resumen': summary_description,
            'forma_pago': payment_method_id,
        }
        
        url = f"{self.api_url}/api/comercios/2.0/iniciar-transaccion"
        return self._make_request_custom(url, data)
    
    def get_payment_methods(self) -> list:
        """
        Obtiene los métodos de pago disponibles.
        
        Returns:
            Lista de métodos de pago con:
            - forma_pago: ID del método
            - titulo: Título del método
            - descripcion: Descripción
            - monto_minimo: Monto mínimo
            - porcentaje_comision: Porcentaje de comisión
            - pagos_internacionales: Si soporta pagos internacionales (opcional)
        """
        # Generar token: SHA1(private_key + "FORMA-PAGO")
        token_string = f"{self.private_key}FORMA-PAGO"
        token = hashlib.sha1(token_string.encode()).hexdigest()
        
        data = {
            'token': token,
            'token_publico': self.public_key,
        }
        
        url = f"{self.api_url}/api/forma-pago/1.1/traer/"
        response = self._make_request_custom(url, data)
        
        if response.get('respuesta'):
            return response.get('resultado', [])
        return []
    
    def get_order_status(self, order_hash: str) -> dict:
        """
        Consulta el estado de un pedido.
        
        Args:
            order_hash: Hash del pedido devuelto por initiate_transaction
        
        Returns:
            Diccionario con información del pedido:
            - pagado: bool indicando si fue pagado
            - forma_pago: Método de pago usado
            - fecha_pago: Fecha del pago
            - monto: Monto pagado
            - fecha_maxima_pago: Fecha máxima de pago
            - hash_pedido: Hash del pedido
            - numero_pedido: Número de pedido
            - cancelado: bool indicando si fue cancelado
            - forma_pago_identificador: ID del método de pago
            - token: Token de la transacción
            - mensaje_resultado_pago: Mensaje del resultado
        """
        # Generar token: SHA1(private_key + "CONSULTA")
        token_string = f"{self.private_key}CONSULTA"
        token = hashlib.sha1(token_string.encode()).hexdigest()
        
        data = {
            'token': token,
            'token_publico': self.public_key,
            'hash_pedido': order_hash,
        }
        
        url = f"{self.api_url}/api/pedidos/1.1/traer"
        response = self._make_request_custom(url, data)
        
        if response.get('respuesta') and response.get('resultado'):
            return response['resultado'][0]
        return {}
    
    def reverse_order(self, order_hash: str) -> dict:
        """
        Reversa/cancela un pedido pagado.
        
        Args:
            order_hash: Hash del pedido a reversar
        
        Returns:
            Diccionario con resultado de la reversión:
            - respuesta: bool indicando éxito
            - resultado: Información de la reversión
        """
        # Generar token: SHA1(private_key + "PEDIDO-REVERSAR")
        token_string = f"{self.private_key}PEDIDO-REVERSAR"
        token = hashlib.sha1(token_string.encode()).hexdigest()
        
        data = {
            'token': token,
            'token_publico': self.public_key,
            'hash_pedido': order_hash,
        }
        
        url = f"{self.api_url}/api/pedidos/1.1/reversar"
        return self._make_request_custom(url, data)
    
    def _make_request_custom(self, url: str, data: dict) -> dict:
        """
        Realiza una petición HTTP a una URL personalizada.
        
        Args:
            url: URL completa del endpoint
            data: Datos a enviar
        
        Returns:
            Respuesta de la API
        """
        try:
            response = requests.post(
                url,
                json=data,
                headers={'Content-Type': 'application/json'},
                timeout=30
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            raise PagoParAPIException(f"Error en la petición a {url}: {str(e)}")
