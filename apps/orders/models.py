from django.db import models
from django.conf import settings
from apps.catalog.models import Product
from django.urls import reverse

class Order(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("processing", "Processing"),
        ("paid", "Paid"),
        ("shipped", "Shipped"),
        ("delivered", "Delivered"),
        ("cancelled", "Cancelled"),
    ]

    PAYMENT_STATUS = [
        ("unpaid", "Unpaid"),
        ("paid", "Paid"),
        ("failed", "Failed"),
        ("refunded", "Refunded"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    total_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default="unpaid")

    # Tracking and invoice
    tracking_number = models.CharField(max_length=120, blank=True, null=True)
    invoice = models.FileField(upload_to="invoices/", blank=True, null=True)

    stripe_payment_intent = models.CharField(max_length=255, blank=True, null=True)
    paystack_reference = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return f"Order #{self.id}"

    def get_absolute_url(self):
        return reverse("order:order_detail", args=[self.id])

    def get_total(self):
        return sum(item.get_subtotal() for item in self.items.all())


class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name="items", on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)

    def get_subtotal(self):
        return self.price * self.quantity


class ShippingAddress(models.Model):
    order = models.OneToOneField(Order, related_name="shipping", on_delete=models.CASCADE)
    full_name = models.CharField(max_length=200)
    address = models.TextField()
    city = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    phone = models.CharField(max_length=20)

    def __str__(self):
        return f"Shipping for Order #{self.order.id}"


class PaymentRecord(models.Model):
    PAYMENT_METHODS = [
        ("stripe", "Stripe"),
        ("paystack", "Paystack"),
        ("cod", "Cash on Delivery"),
    ]

    order = models.OneToOneField(Order, related_name="payment", on_delete=models.CASCADE)
    method = models.CharField(max_length=50, choices=PAYMENT_METHODS)
    paid = models.BooleanField(default=False)
    transaction_id = models.CharField(max_length=200, null=True, blank=True)
    raw_response = models.JSONField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Payment for Order #{self.order.id}"
