from django.urls import path
from . import views

app_name = "orders"

urlpatterns = [
    path("checkout/", views.checkout, name="checkout"),
    path("stripe/webhook/", views.stripe_webhook, name="stripe_webhook"),
    path("paystack/webhook/", views.paystack_webhook, name="paystack_webhook"),
    path("my-orders/", views.order_list, name="order_list"),
    path("<int:order_id>/", views.order_detail, name="order_detail"),
    path("tracking/", views.tracking, name="tracking"),
]
