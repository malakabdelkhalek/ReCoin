"""
Sprint 4 — data and AI. The dashboards and forecasts read the data warehouse
(PostgreSQL schema "warehouse", see migrations/0002_warehouse.py), never these tables.
"""
from django.conf import settings
from django.db import models


class MaterialImpact(models.Model):
    """What the ETL needs to turn a quantity into kilograms and CO2 avoided. Edited in /admin/."""
    material = models.OneToOneField("waste.Material", on_delete=models.CASCADE, related_name="impact")
    kg_per_unit = models.DecimalField(max_digits=8, decimal_places=4, null=True, blank=True,
                                      help_text="Weight of one unit, litre or kg of this material")
    co2_per_kg = models.DecimalField(max_digits=8, decimal_places=3, null=True, blank=True,
                                     help_text="kg of CO2e avoided per kg recycled. Empty: not counted")
    source = models.CharField(max_length=300, blank=True)

    def __str__(self):
        return f"{self.material.name}: {self.kg_per_unit} kg, {self.co2_per_kg} kg CO2e/kg"


class DeclarationAlert(models.Model):
    """US20: a declaration that looks unusual. An admin always decides; nothing is rejected automatically."""

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        CLEARED = "cleared", "Cleared"      # the admin says it is fine
        CONFIRMED = "confirmed", "Confirmed"  # the admin rejected the declaration

    declaration = models.OneToOneField("waste.Declaration", on_delete=models.CASCADE, related_name="alert")
    score = models.FloatField()  # Isolation Forest: 0 (ordinary) to 1 (very unusual)
    reasons = models.JSONField(default=list)  # [{"code": "quantity", "value": 12.5}, ...]
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name="+")
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-score", "-id"]

    def __str__(self):
        return f"Alert on declaration #{self.declaration_id} [{self.status}]"
