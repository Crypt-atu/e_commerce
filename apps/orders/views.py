import stripe
import requests
import json
from django.shortcuts import render, redirect, get_object_or_404, HttpResponse
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .forms import ShippingForm, CheckoutPaymentForm
from apps.cart.cart import Cart
from .models import Order, OrderItem, ShippingAddress, PaymentRecord
from .utils import generate_invoice_pdf, send_order_email

# stripe.api_key = settings.STRIPE_SECRET_KEY  # set in settings

@login_required
def checkout(request):
    cart = Cart(request)
    if not cart.cart:
        messages.error(request, "Your cart is empty.")
        return redirect("catalog:product_list")

    if request.method == "POST":
        ship_form = ShippingForm(request.POST)
        pay_form = CheckoutPaymentForm(request.POST)
        if ship_form.is_valid() and pay_form.is_valid():
            # create order header
            order = Order.objects.create(
                user=request.user,
                total_price=cart.get_total_price()
            )

            # create shipping
            shipping = ship_form.save(commit=False)
            shipping.order = order
            shipping.save()

            # create order items
            for item in cart:
                OrderItem.objects.create(
                    order=order,
                    product=item["product"],
                    price=item["product"].price,
                    quantity=item["quantity"]
                )

            # create PaymentRecord placeholder
            payment = PaymentRecord.objects.create(order=order, method=pay_form.cleaned_data['payment_method'], paid=False)

            # generate invoice PDF and attach
            invoice_file = generate_invoice_pdf(order)
            order.invoice.save(invoice_file.name, invoice_file)
            order.save()

            # If stripe -> create payment intent and redirect to payment page
            method = pay_form.cleaned_data['payment_method']
            if method == "stripe":
                # create a PaymentIntent
                intent = stripe.PaymentIntent.create(
                    amount=int(order.total_price * 100),  # cents
                    currency="usd",
                    metadata={"order_id": order.id, "user_id": request.user.id},
                )
                order.stripe_payment_intent = intent["id"]
                order.save()
                # return front-end instructions
                return render(request, "orders/stripe_payment.html", {"client_secret": intent.client_secret, "order": order, "STRIPE_PUBLIC_KEY": settings.STRIPE_PUBLISHABLE_KEY})

            elif method == "paystack":
                # initialize Paystack transaction
                headers = {"Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}"}
                callback_url = request.build_absolute_uri(order.get_absolute_url())  # Paystack will redirect
                payload = {
                    "email": request.user.email,
                    "amount": int(order.total_price * 100),
                    "reference": f"PSK_{order.id}_{request.user.id}",
                    "callback_url": callback_url,
                }
                r = requests.post("https://api.paystack.co/transaction/initialize", json=payload, headers=headers)
                data = r.json()
                if data.get("status"):
                    order.paystack_reference = payload["reference"]
                    order.save()
                    return redirect(data["data"]["authorization_url"])
                else:
                    messages.error(request, "Paystack initialization failed.")
                    return redirect("order:checkout")
            else:
                # Cash on Delivery (COD)
                payment.paid = False
                payment.save()
                order.status = "processing"
                order.payment_status = "unpaid"
                order.save()
                cart.clear()
                # email
                send_order_email(order, "Order Confirmation", "order/emails/order_confirmation.html", {"order": order})
                messages.success(request, "Order placed. You chose Cash on Delivery.")
                return redirect("orders:order_detail", order_id=order.id)
        else:
            messages.error(request, "Please fix the errors in the form.")
    else:
        ship_form = ShippingForm()
        pay_form = CheckoutPaymentForm()

    return render(request, "orders/checkout.html", {"cart": cart, "ship_form": ship_form, "pay_form": pay_form})


# Stripe webhook handler
from django.views.decorators.csrf import csrf_exempt

@csrf_exempt
@login_required
def stripe_webhook(request):
    payload = request.body
    sig_header = request.META.get("HTTP_STRIPE_SIGNATURE", "")
    endpoint_secret = settings.STRIPE_WEBHOOK_SECRET
    event = None
    try:
        event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
    except ValueError:
        return HttpResponse(status=400)
    except stripe.error.SignatureVerificationError:
        return HttpResponse(status=400)

    if event["type"] == "payment_intent.succeeded":
        intent = event["data"]["object"]
        order_id = intent["metadata"].get("order_id")
        try:
            order = Order.objects.get(id=order_id)
            payment = order.payment
            payment.paid = True
            payment.transaction_id = intent["id"]
            payment.raw_response = intent
            payment.save()

            order.payment_status = "paid"
            order.status = "processing"
            order.save()

            # clear cart not possible from webhook; ensure idempotency in client flow
            # Generate invoice or attach if not present
            send_order_email(order, "Payment Received", "orders/payment_received.html", {"order": order})
        except Order.DoesNotExist:
            pass

    return HttpResponse(status=200)


# Paystack webhook
@csrf_exempt
@login_required
def paystack_webhook(request):
    data = json.loads(request.body)
    # Basic verification: check event type and reference
    event = data.get("event")
    ref = data.get("data", {}).get("reference")
    if event == "charge.success" and ref:
        try:
            order = Order.objects.get(paystack_reference__iexact=ref)
            payment = order.payment
            payment.paid = True
            payment.transaction_id = data.get("data", {}).get("reference")
            payment.raw_response = data.get("data")
            payment.save()

            order.payment_status = "paid"
            order.status = "processing"
            order.save()

            send_order_email(order, "Payment Received", "orders/payment_received.html", {"order": order})
        except Order.DoesNotExist:
            pass

    return HttpResponse(status=200)


@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, "orders/order_detail.html", {"order": order})


@login_required
def order_list(request):
    orders = Order.objects.filter(user=request.user).order_by("-created_at")
    return render(request, "orders/order_list.html", {"orders": orders})


def tracking(request):
    """
    Public tracking page by tracking_number (no login required)
    """
    tracking_num = request.GET.get("t")
    order = None
    if tracking_num:
        order = Order.objects.filter(tracking_number__iexact=tracking_num).first()
    return render(request, "orders/tracking.html", {"order": order})
