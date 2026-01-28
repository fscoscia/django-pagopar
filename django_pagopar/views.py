"""Vistas de Django REST Framework para django-pagopar."""

import logging
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone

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
from .serializers import (
    PagoParCustomerSerializer,
    PagoParCardSerializer,
    PagoParTransactionSerializer,
    PagoParWebhookSerializer,
    AddCustomerSerializer,
    AddCardSerializer,
    ListCardsSerializer,
    ConfirmCardSerializer,
    DeleteCardSerializer,
    PaymentSerializer,
    PreauthorizationSerializer,
    ConfirmPreauthorizationSerializer,
    CancelPreauthorizationSerializer,
    # Checkout serializers
    PagoParPaymentMethodSerializer,
    PagoParBuyerSerializer,
    PagoParOrderSerializer,
    PagoParOrderItemSerializer,
    InitiateTransactionSerializer,
    OrderStatusSerializer,
    ReverseOrderSerializer,
)
from .client import PagoParClient
from .exceptions import PagoParException
from . import signals

logger = logging.getLogger(__name__)


class PagoParCustomerViewSet(viewsets.ModelViewSet):
    """ViewSet para clientes de PagoPar."""
    
    queryset = PagoParCustomer.objects.all()
    serializer_class = PagoParCustomerSerializer
    permission_classes = [IsAuthenticated]
    
    def perform_create(self, serializer):
        """Crea un cliente en PagoPar y en la base de datos local."""
        client = PagoParClient()
        
        try:
            # Crear cliente en PagoPar
            response = client.add_customer(
                identificador=serializer.validated_data['identifier'],
                nombre_apellido=serializer.validated_data['full_name'],
                email=serializer.validated_data['email'],
                celular=serializer.validated_data['phone'],
            )
            
            # Guardar en base de datos local
            customer = serializer.save()
            
            # Enviar señal
            signals.customer_created.send(
                sender=self.__class__,
                customer=customer,
                response=response
            )
            
            logger.info(f"Cliente creado: {customer.identifier}")
            
        except PagoParException as e:
            logger.error(f"Error al crear cliente: {str(e)}")
            raise


class PagoParCardViewSet(viewsets.ModelViewSet):
    """ViewSet para tarjetas de PagoPar."""
    
    queryset = PagoParCard.objects.all()
    serializer_class = PagoParCardSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filtra tarjetas por cliente si se especifica."""
        queryset = super().get_queryset()
        customer_id = self.request.query_params.get('customer', None)
        if customer_id:
            queryset = queryset.filter(customer_id=customer_id)
        return queryset
    
    @action(detail=False, methods=['post'])
    def add_card(self, request):
        """Inicia el proceso de agregar una tarjeta."""
        serializer = AddCardSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        client = PagoParClient()
        
        try:
            response = client.add_card(
                identificador=serializer.validated_data['identifier'],
                url=serializer.validated_data['url'],
                proveedor=serializer.validated_data.get('provider', 'Bancard'),
            )
            
            logger.info(f"Proceso de agregar tarjeta iniciado para cliente {serializer.validated_data['identifier']}")
            
            return Response(response, status=status.HTTP_200_OK)
            
        except PagoParException as e:
            logger.error(f"Error al agregar tarjeta: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=False, methods=['post'])
    def list_cards(self, request):
        """Lista todas las tarjetas de un cliente."""
        serializer = ListCardsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        client = PagoParClient()
        
        try:
            cards = client.list_cards(
                identificador=serializer.validated_data['identifier']
            )
            
            # Actualizar o crear tarjetas en la base de datos local
            customer = PagoParCustomer.objects.get(
                identifier=serializer.validated_data['identifier']
            )
            
            for card_data in cards:
                PagoParCard.objects.update_or_create(
                    customer=customer,
                    alias_token=card_data['alias_token'],
                    defaults={
                        'card_id': card_data['tarjeta'],
                        'card_number': card_data['tarjeta_numero'],
                        'description': card_data.get('descripcion', ''),
                        'card_type': card_data.get('tipo_tarjeta', 'Crédito'),
                        'url_logo': card_data.get('url_logo', ''),
                        'is_active': True,
                    }
                )
            
            return Response(cards, status=status.HTTP_200_OK)
            
        except PagoParCustomer.DoesNotExist:
            return Response(
                {'error': 'Cliente no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        except PagoParException as e:
            logger.error(f"Error al listar tarjetas: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=False, methods=['post'])
    def confirm_card(self, request):
        """Confirma una tarjeta agregada."""
        serializer = ConfirmCardSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        client = PagoParClient()
        
        try:
            response = client.confirm_card(
                identificador=serializer.validated_data['identifier'],
                url=serializer.validated_data['url'],
            )
            
            # Enviar señal
            signals.card_confirmed.send(
                sender=self.__class__,
                identificador=serializer.validated_data['identifier'],
                response=response
            )
            
            logger.info(f"Tarjeta confirmada para cliente {serializer.validated_data['identifier']}")
            
            return Response(response, status=status.HTTP_200_OK)
            
        except PagoParException as e:
            logger.error(f"Error al confirmar tarjeta: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=False, methods=['post'])
    def delete_card(self, request):
        """Elimina una tarjeta."""
        serializer = DeleteCardSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        client = PagoParClient()
        
        try:
            response = client.delete_card(
                identificador=serializer.validated_data['identifier'],
                tarjeta=serializer.validated_data['card_token'],
            )
            
            # Marcar tarjeta como inactiva en la base de datos local
            try:
                card = PagoParCard.objects.get(
                    alias_token=serializer.validated_data['card_token']
                )
                card.is_active = False
                card.save()
                
                # Enviar señal
                signals.card_deleted.send(
                    sender=self.__class__,
                    card=card,
                    response=response
                )
            except PagoParCard.DoesNotExist:
                pass
            
            logger.info(f"Tarjeta eliminada para cliente {serializer.validated_data['identifier']}")
            
            return Response(response, status=status.HTTP_200_OK)
            
        except PagoParException as e:
            logger.error(f"Error al eliminar tarjeta: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class PagoParTransactionViewSet(viewsets.ModelViewSet):
    """ViewSet para transacciones de PagoPar."""
    
    queryset = PagoParTransaction.objects.all()
    serializer_class = PagoParTransactionSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filtra transacciones por cliente o estado si se especifica."""
        queryset = super().get_queryset()
        customer_id = self.request.query_params.get('customer', None)
        status_filter = self.request.query_params.get('status', None)
        
        if customer_id:
            queryset = queryset.filter(customer_id=customer_id)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
            
        return queryset
    
    @action(detail=False, methods=['post'])
    def pay(self, request):
        """Realiza un pago con una tarjeta catastrada."""
        serializer = PaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        client = PagoParClient()
        
        try:
            # Obtener cliente y tarjeta
            customer = PagoParCustomer.objects.get(
                identifier=serializer.validated_data['identifier']
            )
            card = PagoParCard.objects.get(
                alias_token=serializer.validated_data['card_token']
            )
            
            # Crear transacción
            transaction = PagoParTransaction.objects.create(
                customer=customer,
                card=card,
                transaction_type='payment',
                status='processing',
                order_hash=serializer.validated_data['order_hash'],
                amount=0,  # Se actualizará con la respuesta
                transaction_id=PagoParTransaction.objects.count() + 1,
            )
            
            # Enviar señal de inicio
            signals.payment_initiated.send(
                sender=self.__class__,
                transaction=transaction
            )
            
            # Realizar pago
            response = client.pay(
                identificador=serializer.validated_data['identifier'],
                hash_pedido=serializer.validated_data['order_hash'],
                tarjeta=serializer.validated_data['card_token'],
            )
            
            # Actualizar transacción
            transaction.response_data = response
            transaction.mark_as_completed()
            
            # Enviar señal de éxito
            signals.payment_successful.send(
                sender=self.__class__,
                transaction=transaction
            )
            
            logger.info(f"Pago realizado: {transaction.id}")
            
            return Response(
                PagoParTransactionSerializer(transaction).data,
                status=status.HTTP_200_OK
            )
            
        except (PagoParCustomer.DoesNotExist, PagoParCard.DoesNotExist):
            return Response(
                {'error': 'Cliente o tarjeta no encontrados'},
                status=status.HTTP_404_NOT_FOUND
            )
        except PagoParException as e:
            logger.error(f"Error al realizar pago: {str(e)}")
            
            if 'transaction' in locals():
                transaction.mark_as_failed(str(e))
                signals.payment_failed.send(
                    sender=self.__class__,
                    transaction=transaction,
                    error=str(e)
                )
            
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=False, methods=['post'])
    def preauthorize(self, request):
        """Crea una preautorización de pago."""
        serializer = PreauthorizationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        client = PagoParClient()
        
        try:
            # Obtener cliente
            customer = PagoParCustomer.objects.get(
                identifier=serializer.validated_data['identifier']
            )
            
            # Crear transacción
            transaction = PagoParTransaction.objects.create(
                customer=customer,
                transaction_type='preauthorization',
                status='processing',
                amount=serializer.validated_data['amount'],
                description=serializer.validated_data['description'],
                transaction_id=serializer.validated_data['transaction_id'],
            )
            
            # Realizar preautorización
            response = client.preauthorize(
                identificador=serializer.validated_data['identifier'],
                tarjeta=serializer.validated_data['card_id'],
                monto=serializer.validated_data['amount'],
                descripcion=serializer.validated_data['description'],
                id_transaccion=serializer.validated_data['transaction_id'],
            )
            
            # Actualizar transacción
            resultado = response.get('resultado', {})
            transaction.pagopar_transaction_id = resultado.get('transaccion')
            transaction.internal_receipt = resultado.get('comprobante_interno')
            transaction.response_data = response
            transaction.status = 'pending'
            transaction.save()
            
            # Enviar señal
            signals.preauthorization_created.send(
                sender=self.__class__,
                transaction=transaction
            )
            
            logger.info(f"Preautorización creada: {transaction.id}")
            
            return Response(
                PagoParTransactionSerializer(transaction).data,
                status=status.HTTP_200_OK
            )
            
        except PagoParCustomer.DoesNotExist:
            return Response(
                {'error': 'Cliente no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        except PagoParException as e:
            logger.error(f"Error al crear preautorización: {str(e)}")
            
            if 'transaction' in locals():
                transaction.mark_as_failed(str(e))
                signals.preauthorization_failed.send(
                    sender=self.__class__,
                    transaction=transaction,
                    error=str(e)
                )
            
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'])
    def confirm_preauthorization(self, request, pk=None):
        """Confirma una preautorización."""
        serializer = ConfirmPreauthorizationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        client = PagoParClient()
        transaction = self.get_object()
        
        try:
            response = client.confirm_preauthorization(
                identificador=serializer.validated_data['identifier'],
                hash_pedido=serializer.validated_data['order_hash'],
                transaccion=serializer.validated_data['pagopar_transaction_id'],
                id_transaccion=serializer.validated_data['transaction_id'],
            )
            
            # Actualizar transacción
            transaction.order_hash = serializer.validated_data['order_hash']
            transaction.response_data = response
            transaction.mark_as_completed()
            
            # Enviar señal
            signals.preauthorization_confirmed.send(
                sender=self.__class__,
                transaction=transaction
            )
            
            logger.info(f"Preautorización confirmada: {transaction.id}")
            
            return Response(
                PagoParTransactionSerializer(transaction).data,
                status=status.HTTP_200_OK
            )
            
        except PagoParException as e:
            logger.error(f"Error al confirmar preautorización: {str(e)}")
            transaction.mark_as_failed(str(e))
            
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'])
    def cancel_preauthorization(self, request, pk=None):
        """Cancela una preautorización."""
        serializer = CancelPreauthorizationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        client = PagoParClient()
        transaction = self.get_object()
        
        try:
            response = client.cancel_preauthorization(
                identificador=serializer.validated_data['identifier'],
                transaccion=serializer.validated_data['pagopar_transaction_id'],
                id_transaccion=serializer.validated_data['transaction_id'],
            )
            
            # Actualizar transacción
            transaction.status = 'cancelled'
            transaction.response_data = response
            transaction.save()
            
            # Enviar señal
            signals.preauthorization_cancelled.send(
                sender=self.__class__,
                transaction=transaction
            )
            
            logger.info(f"Preautorización cancelada: {transaction.id}")
            
            return Response(
                PagoParTransactionSerializer(transaction).data,
                status=status.HTTP_200_OK
            )
            
        except PagoParException as e:
            logger.error(f"Error al cancelar preautorización: {str(e)}")
            
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class PagoParWebhookViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet para webhooks de PagoPar (solo lectura)."""
    
    queryset = PagoParWebhook.objects.all()
    serializer_class = PagoParWebhookSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filtra webhooks por tipo de evento o estado de procesamiento."""
        queryset = super().get_queryset()
        event_type = self.request.query_params.get('event_type', None)
        processed = self.request.query_params.get('processed', None)
        
        if event_type:
            queryset = queryset.filter(event_type=event_type)
        if processed is not None:
            queryset = queryset.filter(processed=processed.lower() == 'true')
            
        return queryset


# ============================================================================
# VIEWSETS PARA INTEGRACIÓN DE MEDIOS DE PAGOS (CHECKOUT)
# ============================================================================

class PagoParPaymentMethodViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet para métodos de pago (solo lectura)."""
    
    queryset = PagoParPaymentMethod.objects.filter(is_active=True)
    serializer_class = PagoParPaymentMethodSerializer
    permission_classes = [IsAuthenticated]
    
    @action(detail=False, methods=['post'])
    def sync_from_api(self, request):
        """Sincroniza los métodos de pago desde la API de PagoPar."""
        client = PagoParClient()
        
        try:
            methods = client.get_payment_methods()
            
            created_count = 0
            updated_count = 0
            
            for method_data in methods:
                method, created = PagoParPaymentMethod.objects.update_or_create(
                    method_id=method_data['forma_pago'],
                    defaults={
                        'title': method_data['titulo'],
                        'description': method_data.get('descripcion', ''),
                        'minimum_amount': method_data['monto_minimo'],
                        'commission_percentage': method_data['porcentaje_comision'],
                        'supports_international': method_data.get('pagos_internacionales', False),
                        'is_active': True,
                    }
                )
                
                if created:
                    created_count += 1
                else:
                    updated_count += 1
            
            # Enviar señal
            signals.payment_methods_updated.send(
                sender=self.__class__,
                created=created_count,
                updated=updated_count
            )
            
            logger.info(f"Métodos de pago sincronizados: {created_count} creados, {updated_count} actualizados")
            
            return Response({
                'message': 'Métodos de pago sincronizados exitosamente',
                'created': created_count,
                'updated': updated_count,
                'total': len(methods)
            }, status=status.HTTP_200_OK)
            
        except PagoParException as e:
            logger.error(f"Error al sincronizar métodos de pago: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class PagoParBuyerViewSet(viewsets.ModelViewSet):
    """ViewSet para compradores."""
    
    queryset = PagoParBuyer.objects.all()
    serializer_class = PagoParBuyerSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filtra compradores por usuario si se especifica."""
        queryset = super().get_queryset()
        user_id = self.request.query_params.get('user', None)
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        return queryset
    
    def perform_create(self, serializer):
        """Crea un comprador y envía señal."""
        buyer = serializer.save()
        
        signals.buyer_created.send(
            sender=self.__class__,
            buyer=buyer
        )
        
        logger.info(f"Comprador creado: {buyer.full_name}")
    
    def perform_update(self, serializer):
        """Actualiza un comprador y envía señal."""
        buyer = serializer.save()
        
        signals.buyer_updated.send(
            sender=self.__class__,
            buyer=buyer
        )
        
        logger.info(f"Comprador actualizado: {buyer.full_name}")


class PagoParOrderViewSet(viewsets.ModelViewSet):
    """ViewSet para pedidos/órdenes."""
    
    queryset = PagoParOrder.objects.all()
    serializer_class = PagoParOrderSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filtra pedidos por comprador o estado si se especifica."""
        queryset = super().get_queryset()
        buyer_id = self.request.query_params.get('buyer', None)
        status_filter = self.request.query_params.get('status', None)
        
        if buyer_id:
            queryset = queryset.filter(buyer_id=buyer_id)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
            
        return queryset
    
    @action(detail=False, methods=['post'])
    def initiate(self, request):
        """Inicia una transacción de checkout."""
        serializer = InitiateTransactionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        client = PagoParClient()
        
        try:
            # Obtener o crear comprador
            buyer_data = serializer.validated_data['buyer']
            buyer, created = PagoParBuyer.objects.get_or_create(
                document_number=buyer_data['documento'],
                defaults={
                    'document_type': buyer_data['tipo_documento'],
                    'ruc': buyer_data.get('ruc', ''),
                    'full_name': buyer_data['nombre'],
                    'business_name': buyer_data.get('razon_social', ''),
                    'email': buyer_data['email'],
                    'phone': buyer_data['telefono'],
                    'address': buyer_data.get('direccion', ''),
                    'address_reference': buyer_data.get('direccion_referencia', ''),
                    'city': buyer_data.get('ciudad', ''),
                    'coordinates': buyer_data.get('coordenadas', ''),
                }
            )
            
            # Crear pedido en DB
            order = PagoParOrder.objects.create(
                buyer=buyer,
                order_id=serializer.validated_data['order_id'],
                order_type=serializer.validated_data.get('order_type', 'VENTA-COMERCIO'),
                total_amount=serializer.validated_data['total_amount'],
                summary_description=serializer.validated_data.get('summary_description', ''),
                max_payment_date=serializer.validated_data.get('max_payment_date'),
                pagopar_payment_method_id=str(serializer.validated_data['payment_method_id']),
                status='pending',
            )
            
            # Crear items del pedido
            for item_data in serializer.validated_data['items']:
                PagoParOrderItem.objects.create(
                    order=order,
                    product_id=item_data['id_producto'],
                    name=item_data['nombre'],
                    description=item_data.get('descripcion', ''),
                    quantity=item_data['cantidad'],
                    unit_price=item_data['precio_total'] / item_data['cantidad'],
                    total_price=item_data['precio_total'],
                    category=item_data.get('categoria', ''),
                    city=item_data.get('ciudad', ''),
                    image_url=item_data.get('url_imagen', ''),
                    seller_phone=item_data.get('vendedor_telefono', ''),
                    seller_address=item_data.get('vendedor_direccion', ''),
                    seller_address_reference=item_data.get('vendedor_direccion_referencia', ''),
                    seller_coordinates=item_data.get('vendedor_direccion_coordenadas', ''),
                )
            
            # Preparar datos para la API
            buyer_api_data = {
                'ruc': buyer_data.get('ruc', ''),
                'email': buyer_data['email'],
                'ciudad': buyer_data.get('ciudad'),
                'nombre': buyer_data['nombre'],
                'telefono': buyer_data['telefono'],
                'direccion': buyer_data.get('direccion', ''),
                'documento': buyer_data['documento'],
                'coordenadas': buyer_data.get('coordenadas', ''),
                'razon_social': buyer_data.get('razon_social', ''),
                'tipo_documento': buyer_data['tipo_documento'],
                'direccion_referencia': buyer_data.get('direccion_referencia'),
            }
            
            # Iniciar transacción en PagoPar
            response = client.initiate_transaction(
                order_id=serializer.validated_data['order_id'],
                total_amount=float(serializer.validated_data['total_amount']),
                buyer=buyer_api_data,
                items=serializer.validated_data['items'],
                payment_method_id=serializer.validated_data['payment_method_id'],
                max_payment_date=serializer.validated_data.get('max_payment_date').strftime('%Y-%m-%d %H:%M:%S') if serializer.validated_data.get('max_payment_date') else None,
                summary_description=serializer.validated_data.get('summary_description', ''),
                order_type=serializer.validated_data.get('order_type', 'VENTA-COMERCIO'),
            )
            
            # Actualizar pedido con respuesta
            if response.get('respuesta') and response.get('resultado'):
                result = response['resultado'][0]
                order.order_hash = result['data']
                order.pagopar_order_number = result['pedido']
                order.checkout_url = order.get_checkout_url()
                order.response_data = response
                order.save()
                
                # Enviar señal
                signals.order_created.send(
                    sender=self.__class__,
                    order=order
                )
                
                logger.info(f"Pedido creado: {order.order_id}")
                
                return Response(
                    PagoParOrderSerializer(order).data,
                    status=status.HTTP_201_CREATED
                )
            else:
                order.delete()
                return Response(
                    {'error': 'Error al iniciar transacción en PagoPar'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
        except Exception as e:
            logger.error(f"Error al iniciar transacción: {str(e)}")
            if 'order' in locals():
                order.delete()
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=False, methods=['post'])
    def check_status(self, request):
        """Consulta el estado de un pedido."""
        serializer = OrderStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        client = PagoParClient()
        
        try:
            order_hash = serializer.validated_data['order_hash']
            
            # Buscar pedido en DB
            try:
                order = PagoParOrder.objects.get(order_hash=order_hash)
            except PagoParOrder.DoesNotExist:
                return Response(
                    {'error': 'Pedido no encontrado'},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Consultar estado en PagoPar
            status_data = client.get_order_status(order_hash)
            
            if status_data:
                # Actualizar pedido
                old_status = order.status
                
                if status_data.get('pagado'):
                    order.status = 'paid'
                    order.payment_date = timezone.now()
                    order.pagopar_payment_method_id = status_data.get('forma_pago_identificador', '')
                    order.authorization_number = status_data.get('authorization_number', '')
                    order.ticket_number = status_data.get('ticket_number', '')
                elif status_data.get('cancelado'):
                    order.status = 'cancelled'
                
                order.response_data = status_data
                order.save()
                
                # Enviar señal si cambió el estado
                if old_status != order.status:
                    if order.status == 'paid':
                        signals.order_paid.send(
                            sender=self.__class__,
                            order=order
                        )
                    elif order.status == 'cancelled':
                        signals.order_cancelled.send(
                            sender=self.__class__,
                            order=order
                        )
                
                logger.info(f"Estado de pedido consultado: {order.order_id} - {order.status}")
                
                return Response(
                    PagoParOrderSerializer(order).data,
                    status=status.HTTP_200_OK
                )
            else:
                return Response(
                    {'error': 'No se pudo obtener el estado del pedido'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
        except PagoParException as e:
            logger.error(f"Error al consultar estado: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'])
    def reverse(self, request, pk=None):
        """Reversa/cancela un pedido."""
        order = self.get_object()
        
        if order.status != 'paid':
            return Response(
                {'error': 'Solo se pueden reversar pedidos pagados'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        client = PagoParClient()
        
        try:
            response = client.reverse_order(order.order_hash)
            
            if response.get('respuesta'):
                order.mark_as_reversed()
                order.response_data = response
                order.save()
                
                # Enviar señal
                signals.order_reversed.send(
                    sender=self.__class__,
                    order=order
                )
                
                logger.info(f"Pedido reversado: {order.order_id}")
                
                return Response(
                    PagoParOrderSerializer(order).data,
                    status=status.HTTP_200_OK
                )
            else:
                return Response(
                    {'error': 'No se pudo reversar el pedido', 'details': response},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
        except PagoParException as e:
            logger.error(f"Error al reversar pedido: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class PagoParOrderItemViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet para items de pedido (solo lectura)."""
    
    queryset = PagoParOrderItem.objects.all()
    serializer_class = PagoParOrderItemSerializer
    permission_classes = [IsAuthenticated]


# ============================================================================
# Vistas Web para Flujo de Tarjetas (No REST API)
# ============================================================================

from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.contrib import messages
from django.urls import reverse


class AddCardView(View):
    """Vista para iniciar el proceso de agregar tarjeta."""
    
    def get(self, request, customer_id):
        """Muestra formulario para iniciar proceso de agregar tarjeta."""
        customer = get_object_or_404(PagoParCustomer, identifier=customer_id)
        
        return render(request, 'django_pagopar/add_card.html', {
            'customer': customer,
        })
    
    def post(self, request, customer_id):
        """Inicia el proceso de agregar tarjeta y muestra el formulario con iframe."""
        customer = get_object_or_404(PagoParCustomer, identifier=customer_id)
        client = PagoParClient()
        
        try:
            # URL de callback - forzar HTTPS para ngrok y producción
            callback_url = request.build_absolute_uri(
                reverse('django_pagopar:card_callback', kwargs={'customer_id': customer_id})
            )
            # PagoPar requiere HTTPS - reemplazar http:// con https://
            if callback_url.startswith('http://') and 'ngrok' in callback_url:
                callback_url = callback_url.replace('http://', 'https://')
            elif callback_url.startswith('http://') and not callback_url.startswith('http://localhost'):
                callback_url = callback_url.replace('http://', 'https://')
            
            # Proveedor (Bancard o uPay)
            proveedor = request.POST.get('proveedor', 'Bancard')
            
            # Iniciar proceso
            response = client.add_card(
                identificador=customer_id,
                url=callback_url,
                proveedor=proveedor
            )
            
            if response.get('respuesta'):
                process_token = response.get('resultado')
                
                # Guardar en sesión
                request.session['card_process_token'] = process_token
                request.session['customer_id'] = customer_id
                request.session['proveedor'] = proveedor
                
                logger.info(f"Token de proceso obtenido: {process_token}")
                
                # Mostrar página con iframe/widget
                return render(request, 'django_pagopar/card_widget.html', {
                    'customer': customer,
                    'process_token': process_token,
                    'proveedor': proveedor,
                    'callback_url': callback_url,
                })
            else:
                messages.error(request, f"Error al iniciar proceso: {response}")
                return redirect('django_pagopar:add_card', customer_id=customer_id)
                
        except PagoParException as e:
            logger.error(f"Error al agregar tarjeta: {str(e)}")
            messages.error(request, f"Error: {str(e)}")
            return redirect('django_pagopar:add_card', customer_id=customer_id)


class CardCallbackView(View):
    """Vista de callback después de agregar tarjeta en PagoPar."""
    
    def get(self, request, customer_id):
        """Procesa el callback de PagoPar después de agregar tarjeta."""
        customer = get_object_or_404(PagoParCustomer, identifier=customer_id)
        client = PagoParClient()
        
        # Obtener status del parámetro GET
        status = request.GET.get('status')
        description = request.GET.get('description', '')
        
        # Obtener callback URL base (sin parámetros) - forzar HTTPS
        callback_url_base = request.build_absolute_uri().split('?')[0]
        if callback_url_base.startswith('http://') and 'ngrok' in callback_url_base:
            callback_url_base = callback_url_base.replace('http://', 'https://')
        elif callback_url_base.startswith('http://') and not callback_url_base.startswith('http://localhost'):
            callback_url_base = callback_url_base.replace('http://', 'https://')
        
        try:
            # IMPORTANTE: Siempre llamar a confirm_card, independientemente del status
            # Según documentación: "Es de carácter obligatorio y necesario"
            response = client.confirm_card(
                identificador=customer_id,
                url=callback_url_base
            )
            
            logger.info(f"Respuesta de confirm_card: {response}")
            
            # Verificar si el status indica éxito
            if status == 'add_new_card_success':
                # Listar tarjetas para obtener la recién agregada
                cards = client.list_cards(identificador=customer_id)
                
                if cards:
                    # Obtener la última tarjeta agregada
                    latest_card = cards[-1] if isinstance(cards, list) else cards
                    
                    # Obtener proveedor de la sesión
                    proveedor = request.session.get('proveedor', 'uPay')
                    
                    # Guardar o actualizar en DB usando los campos correctos del modelo
                    card, created = PagoParCard.objects.update_or_create(
                        customer=customer,
                        alias_token=latest_card.get('alias_token', latest_card.get('tarjeta_token', '')),
                        defaults={
                            'card_id': latest_card.get('tarjeta_id', ''),
                            'card_number': latest_card.get('numero_tarjeta', latest_card.get('tarjeta_numero', '****')),
                            'description': latest_card.get('descripcion', f"{latest_card.get('tarjeta_marca', 'Tarjeta')} {latest_card.get('tarjeta_ultimos_cuatro', '****')}"),
                            'card_type': latest_card.get('tipo_tarjeta', 'Crédito'),
                            'provider': proveedor,
                            'url_logo': latest_card.get('url_logo', ''),
                            'is_active': True,
                            'is_confirmed': True
                        }
                    )
                    
                    # Limpiar sesión
                    request.session.pop('card_process_token', None)
                    request.session.pop('customer_id', None)
                    request.session.pop('proveedor', None)
                    
                    logger.info(f"Tarjeta {'creada' if created else 'actualizada'}: {card.alias_token}")
                    
                    messages.success(
                        request,
                        f"¡Tarjeta agregada exitosamente! {card.description}"
                    )
                    
                    return render(request, 'django_pagopar/card_success.html', {
                        'customer': customer,
                        'card': card,
                    })
                else:
                    messages.warning(request, "Tarjeta confirmada pero no se encontró en la lista.")
                    return redirect('django_pagopar:customer_cards', customer_id=customer_id)
                    
            elif status == 'add_new_card_fail':
                # Error al agregar tarjeta
                logger.warning(f"Error al agregar tarjeta: {description}")
                messages.error(
                    request,
                    f"No se pudo agregar la tarjeta. {description}"
                )
                return redirect('django_pagopar:add_card', customer_id=customer_id)
            else:
                # No hay status en la URL (llamada directa)
                messages.info(request, "Proceso de confirmación completado.")
                return redirect('django_pagopar:customer_cards', customer_id=customer_id)
                
        except PagoParException as e:
            logger.error(f"Error al confirmar tarjeta: {str(e)}")
            messages.error(request, f"Error: {str(e)}")
            return redirect('django_pagopar:add_card', customer_id=customer_id)


class CustomerCardsView(View):
    """Vista para listar tarjetas de un cliente."""
    
    def get(self, request, customer_id):
        """Muestra las tarjetas guardadas del cliente."""
        customer = get_object_or_404(PagoParCustomer, identifier=customer_id)
        cards = customer.cards.filter(is_active=True)
        
        return render(request, 'django_pagopar/customer_cards.html', {
            'customer': customer,
            'cards': cards,
        })
    
    def get_queryset(self):
        """Filtra items por pedido si se especifica."""
        queryset = super().get_queryset()
        order_id = self.request.query_params.get('order', None)
        if order_id:
            queryset = queryset.filter(order_id=order_id)
        return queryset
