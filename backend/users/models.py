from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        CITIZEN = "citizen", "Citizen"
        BUSINESS = "business", "Business"
        COLLECTOR = "collector", "Collector"
        FACTORY = "factory", "Factory"
        ADMIN = "admin", "Admin"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CITIZEN)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)

    # Citizens and collectors are anonymous in the rankings unless they choose otherwise
    show_in_rankings = models.BooleanField(default=False)

    # Business/Collector/Factory accounts need admin approval before they can use the platform.
    # Citizens are approved by default since they don't need verification.
    is_approved = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        # A superuser (createsuperuser) is always an approved ReCoin admin
        if self.is_superuser:
            self.role = self.Role.ADMIN
            self.is_approved = True
        # Citizens don't need manual approval
        elif self.role == self.Role.CITIZEN:
            self.is_approved = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.username} ({self.role})"
