"""
Sprint 3 — collectors group materials into lots (US10),
factories publish needs, order lots and trace them (US16).
"""
import secrets

from django.conf import settings
from django.db import models
from django.db.models import Q


def generate_lot_code():
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "LOT-" + "".join(secrets.choice(alphabet) for _ in range(6))


class Lot(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "available", "Available"
        ORDERED = "ordered", "Ordered"
        DELIVERED = "delivered", "Delivered"

    code = models.CharField(max_length=12, unique=True, default=generate_lot_code)
    collector = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="lots"
    )
    material = models.ForeignKey("waste.Material", on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    region = models.CharField(max_length=100)
    price_per_unit = models.DecimalField(max_digits=10, decimal_places=3)  # TND
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AVAILABLE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} — {self.quantity} {self.material.unit} {self.material.name}"


class LotEntry(models.Model):
    """
    One verified item inside a lot: either a citizen collection item or a
    business pickup item. One-to-one links: an item can be in only one lot.
    """

    lot = models.ForeignKey(Lot, on_delete=models.CASCADE, related_name="entries")
    collection_item = models.OneToOneField(
        "pickups.CollectionItem", null=True, blank=True, on_delete=models.PROTECT, related_name="lot_entry"
    )
    business_item = models.OneToOneField(
        "business.BusinessPickupItem", null=True, blank=True, on_delete=models.PROTECT, related_name="lot_entry"
    )
    quantity = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(Q(collection_item__isnull=False, business_item__isnull=True)
                           | Q(collection_item__isnull=True, business_item__isnull=False)),
                name="lot_entry_exactly_one_source",
            ),
        ]

    def __str__(self):
        return f"{self.quantity} in {self.lot.code}"


class MaterialNeed(models.Model):
    """A factory publishes what it needs, e.g. 2 tonnes of plastic per month in Sfax."""

    factory = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="material_needs"
    )
    material = models.ForeignKey("waste.Material", on_delete=models.PROTECT)
    quantity_per_month = models.DecimalField(max_digits=12, decimal_places=2)
    region = models.CharField(max_length=100)
    note = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.factory.username} needs {self.quantity_per_month} {self.material.name}/month"


class Order(models.Model):
    class Status(models.TextChoices):
        PLACED = "placed", "Placed"
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"

    factory = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders"
    )
    lot = models.ForeignKey(Lot, on_delete=models.PROTECT, related_name="orders")
    total_price = models.DecimalField(max_digits=12, decimal_places=3)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PLACED)
    eco_points = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            # A lot can have many cancelled orders but only one that is placed or delivered.
            models.UniqueConstraint(
                fields=["lot"], condition=~Q(status="cancelled"), name="one_active_order_per_lot"
            ),
        ]

    def __str__(self):
        return f"Order #{self.pk} — {self.lot.code} [{self.status}]"
