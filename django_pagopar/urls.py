"""
URL configuration for django_pagopar project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    # Pagos recurrentes
    PagoParCustomerViewSet,
    PagoParCardViewSet,
    PagoParTransactionViewSet,
    PagoParWebhookViewSet,
    # Checkout / Integración de medios de pagos
    PagoParPaymentMethodViewSet,
    PagoParBuyerViewSet,
    PagoParOrderViewSet,
    PagoParOrderItemViewSet,
    # Vistas web para flujo de tarjetas
    AddCardView,
    CardCallbackView,
    CustomerCardsView,
)

router = DefaultRouter()

# Rutas para pagos recurrentes
router.register(r'customers', PagoParCustomerViewSet, basename='pagopar-customer')
router.register(r'cards', PagoParCardViewSet, basename='pagopar-card')
router.register(r'transactions', PagoParTransactionViewSet, basename='pagopar-transaction')
router.register(r'webhooks', PagoParWebhookViewSet, basename='pagopar-webhook')

# Rutas para checkout / integración de medios de pagos
router.register(r'payment-methods', PagoParPaymentMethodViewSet, basename='pagopar-payment-method')
router.register(r'buyers', PagoParBuyerViewSet, basename='pagopar-buyer')
router.register(r'orders', PagoParOrderViewSet, basename='pagopar-order')
router.register(r'order-items', PagoParOrderItemViewSet, basename='pagopar-order-item')

app_name = 'django_pagopar'

urlpatterns = [
    # API REST endpoints
    path('', include(router.urls)),
    
    # Vistas web para flujo de tarjetas
    path('customers/<int:customer_id>/add-card/', AddCardView.as_view(), name='add_card'),
    path('customers/<int:customer_id>/card-callback/', CardCallbackView.as_view(), name='card_callback'),
    path('customers/<int:customer_id>/cards/', CustomerCardsView.as_view(), name='customer_cards'),
]
