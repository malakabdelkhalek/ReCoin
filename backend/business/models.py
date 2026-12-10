"""
Sprint 3 — businesses: scheduled and bulky pickups (US11, US12),
Eco Points and green label (US13), visibility bought with Eco Points (US14).
"""
from django.conf import settings
from django.contrib.gis.db import models


class BusinessProfile(models.Model):
    """Public information of a business or factory (shown on the map and in the directory)."""

    class Category(models.TextChoices):
        CAFE = "cafe", "Café"
        RESTAURANT = "restaurant", "Restaurant"
        HOTEL = "hotel", "Hotel"
        GYM = "gym", "Gym"
        SHOP = "shop", "Shop"
        FACTORY = "factory", "Factory"
        OTHER = "other", "Other"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="business_profile"
    )
    display_name = models.CharField(max_length=150)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)
    address = models.CharField(max_length=255, blank=True)
    location = models.PointField(null=True, blank=True)

    def __str__(self):
        return self.display_name


class PickupSchedule(models.Model):
    """US11: a regular pickup, e.g. 'oil and bottles every Monday morning'."""

    class Weekday(models.IntegerChoices):
        MONDAY = 0, "Monday"
        TUESDAY = 1, "Tuesday"
        WEDNESDAY = 2, "Wednesday"
        THURSDAY = 3, "Thursday"
        FRIDAY = 4, "Friday"
        SATURDAY = 5, "Saturday"
        SUNDAY = 6, "Sunday"

    business = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="pickup_schedules"
    )
    materials = models.ManyToManyField("waste.Material")
    weekday = models.IntegerField(choices=Weekday.choices)
    time_slot = models.CharField(max_length=50, blank=True)
    address = models.CharField(max_length=255)
    location = models.PointField(null=True, blank=True)
    note = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["weekday", "id"]

    def __str__(self):
        return f"{self.business.username}: every {self.get_weekday_display()}"


class BusinessPickup(models.Model):
    """
    One pickup at a business. Either generated from a schedule (regular)
    or requested once to remove bulky items (US12).
    """

    class Kind(models.TextChoices):
        REGULAR = "regular", "Regular"
        BULKY = "bulky", "Bulky items"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    business = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="business_pickups"
    )
    collector = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="business_pickups_assigned",
    )
    schedule = models.ForeignKey(
        PickupSchedule, on_delete=models.SET_NULL, null=True, blank=True, related_name="pickups"
    )
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.REGULAR)
    date = models.DateField()
    time_slot = models.CharField(max_length=50, blank=True)
    address = models.CharField(max_length=255)
    location = models.PointField(null=True, blank=True)
    description = models.TextField(blank=True)  # bulky: what has to be removed
    item_count = models.PositiveIntegerField(null=True, blank=True)  # bulky: number of items
    photo = models.ImageField(upload_to="bulky/", null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    eco_points = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        ordering = ["date", "id"]
        constraints = [
            # A schedule can only produce one pickup per day.
            models.UniqueConstraint(fields=["schedule", "date"], name="one_pickup_per_schedule_day"),
        ]

    def __str__(self):
        return f"{self.get_kind_display()} pickup #{self.pk} — {self.business.username} [{self.status}]"


class BusinessPickupItem(models.Model):
    """What the collector really collected at a business pickup (verified quantity)."""

    pickup = models.ForeignKey(BusinessPickup, on_delete=models.CASCADE, related_name="items")
    material = models.ForeignKey("waste.Material", on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    eco_points = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.material.name} x{self.quantity}"


class EcoPointTransaction(models.Model):
    """
    Ledger of every Eco Point movement (same principle as the Coin ledger):
    no balance column, the balance is the sum of the transactions.
    """

    class Reason(models.TextChoices):
        PICKUP = "pickup", "Waste given"
        DELIVERY = "delivery", "Lot received"
        VISIBILITY = "visibility", "Visibility bought"
        ADJUSTMENT = "adjustment", "Admin adjustment"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="eco_transactions"
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)  # + earned, - spent
    reason = models.CharField(max_length=20, choices=Reason.choices)
    description = models.CharField(max_length=255, blank=True)
    pickup = models.ForeignKey(BusinessPickup, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.user.username} {self.amount:+} ({self.reason})"


class VisibilityPurchase(models.Model):
    """US14: visibility a business buys with Eco Points."""

    class Kind(models.TextChoices):
        FEATURED = "featured", "Featured on the map"
        NOTIFICATION = "notification", "Notification to citizens"
        BANNER = "banner", "Banner on the offers page"

    business = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="visibility_purchases"
    )
    kind = models.CharField(max_length=20, choices=Kind.choices)
    message = models.CharField(max_length=200, blank=True)
    cost = models.PositiveIntegerField()
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.business.username}: {self.get_kind_display()}"
