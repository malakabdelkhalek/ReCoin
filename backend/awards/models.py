"""Sprint 5 — the yearly ReCoin Green Awards (US21, FR25)."""
import secrets

from django.conf import settings
from django.db import models


def certificate_code():
    return secrets.token_hex(6).upper()


class AwardEdition(models.Model):
    """The published awards of one year. The results are kept as they were on that day."""
    year = models.PositiveIntegerField(unique=True)
    published_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    published_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-year"]

    def __str__(self):
        return f"Green Awards {self.year}"


class Award(models.Model):
    edition = models.ForeignKey(AwardEdition, on_delete=models.CASCADE, related_name="awards")
    category = models.CharField(max_length=20)  # see services.CATEGORIES
    winner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                               on_delete=models.CASCADE, related_name="awards")
    area = models.CharField(max_length=100, blank=True)  # the winning neighbourhood has no account
    kg = models.FloatField()
    code = models.CharField(max_length=12, unique=True, default=certificate_code)
    promotion = models.OneToOneField("business.VisibilityPurchase", null=True, blank=True,
                                     on_delete=models.SET_NULL, related_name="award")

    class Meta:
        ordering = ["id"]
        constraints = [models.UniqueConstraint(fields=["edition", "category"], name="one_winner_per_category")]

    def __str__(self):
        return f"{self.edition.year} {self.category}: {self.winner or self.area}"
