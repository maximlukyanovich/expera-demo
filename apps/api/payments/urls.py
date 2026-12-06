from django.urls import path

from .views import (
    OrderStatusAPIView,
    PaymentStartAPIView,
    PaymentWebhookAPIView,
    PaymentsModeAPIView,
    SandboxResolveAPIView,
)


urlpatterns = [
    path("payments/mode/", PaymentsModeAPIView.as_view(), name="payments-mode"),
    path("payments/start/", PaymentStartAPIView.as_view(), name="payments-start"),
    path("payments/orders/<uuid:order_id>/", OrderStatusAPIView.as_view(), name="payments-order-status"),
    path("payments/webhook/<str:provider>/", PaymentWebhookAPIView.as_view(), name="payments-webhook"),
    path("payments/sandbox/resolve/", SandboxResolveAPIView.as_view(), name="payments-sandbox-resolve"),
]
