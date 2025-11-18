import io
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from django.core.files.base import ContentFile
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.conf import settings

def generate_invoice_pdf(order):
    """
    Generates a PDF invoice for the order using reportlab.
    Returns Django ContentFile to save to a FileField.
    """
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    p.setFont("Helvetica-Bold", 20)
    p.drawString(40, height - 60, f"Invoice — Order #{order.id}")

    p.setFont("Helvetica", 12)
    p.drawString(40, height - 90, f"Date: {order.created_at.strftime('%Y-%m-%d %H:%M')}")
    if order.user:
        p.drawString(40, height - 110, f"Customer: {order.user.get_full_name() or order.user.username}")
        p.drawString(40, height - 130, f"Email: {order.user.email}")

    y = height - 170
    p.setFont("Helvetica-Bold", 12)
    p.drawString(40, y, "Items")
    p.setFont("Helvetica", 11)
    y -= 20
    for item in order.items.all():
        line = f"{item.product.name} x{item.quantity} @ ${item.price} = ${item.get_subtotal()}"
        p.drawString(45, y, line[:100])
        y -= 18
        if y < 80:
            p.showPage()
            y = height - 80

    p.setFont("Helvetica-Bold", 12)
    p.drawString(40, y - 10, f"Total: ${order.get_total()}")

    p.showPage()
    p.save()

    buffer.seek(0)
    content = buffer.read()
    return ContentFile(content, name=f"invoice_order_{order.id}.pdf")


def send_order_email(order, subject, template_name, context):
    """
    Synchronously sends an email with invoice attached if present.
    In production do this in Celery.
    """
    html = render_to_string(template_name, context)
    to = [order.user.email] if order.user and order.user.email else []
    if not to:
        return

    email = EmailMessage(
        subject=subject,
        body=html,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=to,
    )
    email.content_subtype = "html"
    # attach invoice if exists
    if order.invoice:
        try:
            email.attach_file(order.invoice.path)
        except Exception:
            pass
    email.send(fail_silently=False)
