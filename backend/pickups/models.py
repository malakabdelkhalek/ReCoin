from django.conf import settings
from django.contrib.gis.db import models


class PickupRequest(models.Model):
    """A citizen asks a collector to come and pick up declared waste at home."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"        # waiting for a collector
        ACCEPTED = "accepted", "Accepted"     # a collector is on the way
        COMPLETED = "completed", "Completed"  # collection validated by QR scan
        CANCELLED = "cancelled", "Cancelled"

    citizen = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="pickup_requests"
    )
    collector = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="assigned_pickups",
    )
    declarations = models.ManyToManyField("waste.Declaration", related_name="pickup_requests")
    address = models.CharField(max_length=255)
    location = models.PointField(null=True, blank=True)  # optional, for the collector map
    preferred_date = models.DateField()
    time_slot = models.CharField(max_length=50, blank=True)  # e.g. "Morning", "14:00-16:00"
    note = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Pickup #{self.pk} — {self.citizen.username} [{self.status}]"


class Collection(models.Model):
    """
    A verified collection: the collector weighed/counted the waste and scanned
    the citizen's QR code. Coins are credited from this record.
    """

    collector = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="collections_done"
    )
    citizen = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="collections_received"
    )
    pickup = models.OneToOneField(
        PickupRequest, on_delete=models.SET_NULL, null=True, blank=True, related_name="collection"
    )
    dropoff_point = models.ForeignKey(
        "locations.DropOffPoint", on_delete=models.SET_NULL, null=True, blank=True
    )
    total_coins = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Collection #{self.pk} — {self.citizen.username} (+{self.total_coins})"


class CollectionItem(models.Model):
    """One declaration checked during a collection, with the real quantity."""

    collection = models.ForeignKey(Collection, on_delete=models.CASCADE, related_name="items")
    declaration = models.OneToOneField(
        "waste.Declaration", on_delete=models.PROTECT, related_name="collection_item"
    )
    declared_quantity = models.DecimalField(max_digits=10, decimal_places=2)
    verified_quantity = models.DecimalField(max_digits=10, decimal_places=2)
    coins = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.declaration.material.name}: {self.verified_quantity} → {self.coins} coins"
