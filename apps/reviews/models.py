from django.db import models
from django.contrib.auth.models import User
from apps.catalog.models import Product

class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews', null=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True)
    rating = models.PositiveSmallIntegerField(default=1, null=True)
    comment = models.TextField(null=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True)
    updated_at = models.DateTimeField(auto_now=True, null=True)

    class Meta:
        ordering = ['-created_at']  # newest first
        unique_together = ('product', 'user')  # 1 review per product per user

    def __str__(self):
        return f"{self.user.username} → {self.product.name} ({self.rating}★)"
