from django.contrib import admin
from .models import Order, OrderItem, ShippingAddress, PaymentRecord
from django.utils.html import format_html
from django.core.mail import send_mail
from .utils import generate_invoice_pdf

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0

@admin.action(description="Mark selected orders as shipped")
def make_shipped(modeladmin, request, queryset):
    for order in queryset:
        order.status = "shipped"
        order.tracking_number = order.tracking_number or f"TRK{order.id:06d}"
        order.save()
        # send email notify
        send_mail(
            subject=f"Your order #{order.id} has shipped",
            message=f"Your order {order.id} is now shipped. Tracking: {order.tracking_number}",
            from_email=None,
            recipient_list=[order.user.email] if order.user and order.user.email else [],
            fail_silently=True,
        )

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "status", "payment_status", "total_price", "created_at")
    list_filter = ("status", "payment_status")
    inlines = [OrderItemInline]
    actions = [make_shipped]

admin.site.register(ShippingAddress)
admin.site.register(PaymentRecord)
