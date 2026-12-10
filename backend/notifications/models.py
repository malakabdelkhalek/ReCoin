from django.conf import settings
from django.db import models


class Notification(models.Model):
    """A message shown to a user in the app (bell icon in the navbar)."""

    class Kind(models.TextChoices):
        PICKUP = "pickup", "Pickup"
        COLLECTION = "collection", "Collection"
        COINS = "coins", "Coins"
        OFFER = "offer", "Offer"
        COUPON = "coupon", "Coupon"
        ACCOUNT = "account", "Account"
        ECO_POINTS = "eco_points", "Eco Points"
        LOT = "lot", "Lot"
        ORDER = "order", "Order"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    kind = models.CharField(max_length=20, choices=Kind.choices)
    message = models.CharField(max_length=255)
    link = models.CharField(max_length=100, blank=True, help_text="Frontend route to open")
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.username}: {self.message}"
