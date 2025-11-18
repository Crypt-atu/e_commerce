from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Order
from .utils import send_order_email

@receiver(post_save, sender=Order)
def order_post_save(sender, instance, created, **kwargs):
    if created:
        # send confirmation
        send_order_email(instance, "Order Received", "order/emails/order_confirmation.html", {"order": instance})
    else:
        # status change notification
        if instance.status == "shipped":
            send_order_email(instance, "Order Shipped", "order/emails/order_shipped.html", {"order": instance})
