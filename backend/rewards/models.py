import secrets

from django.conf import settings
from django.db import models


class CoinTransaction(models.Model):
    """
    Ledger of every Coin movement. The balance is never stored directly:
    it is always the sum of a user's transactions, so every change is traceable.
    """

    class Reason(models.TextChoices):
        COLLECTION = "collection", "Verified collection"
        REDEMPTION = "redemption", "Offer redeemed"
        ADJUSTMENT = "adjustment", "Admin adjustment"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="coin_transactions",
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)  # + earned, - spent
    reason = models.CharField(max_length=20, choices=Reason.choices)
    description = models.CharField(max_length=255, blank=True)
    collection = models.ForeignKey(
        "pickups.Collection", null=True, blank=True, on_delete=models.SET_NULL
    )
    coupon = models.ForeignKey("Coupon", null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.username} {self.amount:+} ({self.reason})"


class OfferQuerySet(models.QuerySet):
    def with_redeemed_count(self):
        """Adds .redeemed_count, counted by the database in the same query."""
        return self.annotate(redeemed_count=models.Count("coupons"))


class Offer(models.Model):
    """A discount or gift that a business offers in exchange for Coins."""

    business = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="offers",
        limit_choices_to={"role": "business"},
    )
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    coin_cost = models.PositiveIntegerField()
    stock = models.PositiveIntegerField(
        null=True, blank=True, help_text="Leave empty for unlimited"
    )
    valid_until = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = OfferQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.coin_cost} coins) — {self.business.username}"


def generate_coupon_code():
    # Short, readable code the citizen shows at the counter, e.g. RC-7K2P-QX9M
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O or 1/I confusion
    part = lambda: "".join(secrets.choice(alphabet) for _ in range(4))
    return f"RC-{part()}-{part()}"


class Coupon(models.Model):
    """Issued to a citizen when they exchange Coins for an offer."""

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        USED = "used", "Used"

    code = models.CharField(max_length=20, unique=True, default=generate_coupon_code)
    offer = models.ForeignKey(Offer, on_delete=models.PROTECT, related_name="coupons")
    citizen = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="coupons"
    )
    coins_spent = models.PositiveIntegerField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} — {self.offer.title} [{self.status}]"
