from django import forms
from .models import ShippingAddress

PAYMENT_CHOICES = [
    ("stripe", "Card (Stripe)"),
    ("paystack", "Card (Paystack)"),
    ("cod", "Cash on Delivery"),
]

class ShippingForm(forms.ModelForm):
    class Meta:
        model = ShippingAddress
        fields = ["full_name", "address", "city", "postal_code", "phone"]

class CheckoutPaymentForm(forms.Form):
    payment_method = forms.ChoiceField(choices=PAYMENT_CHOICES, widget=forms.RadioSelect)
