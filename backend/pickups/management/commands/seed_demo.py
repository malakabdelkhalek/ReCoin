"""
Create demo data for the Sprint 2 validation:
    python manage.py seed_demo

Safe to run several times (it never duplicates or deletes anything).
"""
from decimal import Decimal

from django.contrib.gis.geos import Point
from django.core.management.base import BaseCommand

from locations.models import DropOffPoint
from rewards.models import Offer
from users.models import User
from waste.models import Declaration, Material

PASSWORD = "Recoin2026!"

USERS = [
    ("amira", "citizen", "22 111 222", "Rue de Marseille, Tunis"),
    ("sami", "collector", "55 333 444", "Bab Saadoun, Tunis"),
    ("cafe_jasmin", "business", "71 555 666", "Avenue Habib Bourguiba, Tunis"),
    ("gym_power", "business", "71 777 888", "Lac 2, Tunis"),
]

MATERIALS = [
    ("Plastic Bottle", "unit", "5"),
    ("Used Oil", "litre", "10"),
    ("Aluminum Can", "unit", "3"),
    ("Cardboard", "kg", "2"),
]

POINTS = [
    ("Point Vert Bourguiba", "Avenue Habib Bourguiba", 10.1815, 36.8008, "Plastic, Cans, Cardboard"),
    ("Point Vert Lafayette", "Place Lafayette", 10.1806, 36.8150, "Plastic, Used Oil"),
    ("Point Vert Lac 1", "Les Berges du Lac", 10.2318, 36.8330, "Plastic, Cans, Used Oil, Cardboard"),
]


class Command(BaseCommand):
    help = "Create demo users, materials, drop-off points, declarations and offers."

    def handle(self, *args, **options):
        users = {}
        for username, role, phone, address in USERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"role": role, "phone": phone, "address": address,
                          "email": f"{username}@recoin.tn", "is_approved": True},
            )
            if created:
                user.set_password(PASSWORD)
                user.save()
            users[username] = user

        materials = {}
        for name, unit, rate in MATERIALS:
            materials[name], _ = Material.objects.get_or_create(
                name=name, defaults={"unit": unit, "coins_per_unit": Decimal(rate)}
            )

        for name, address, lng, lat, accepted in POINTS:
            DropOffPoint.objects.get_or_create(
                name=name,
                defaults={"address": address, "location": Point(lng, lat, srid=4326),
                          "accepted_materials": accepted},
            )

        amira = users["amira"]
        if not Declaration.objects.filter(user=amira).exists():
            Declaration.objects.create(user=amira, material=materials["Plastic Bottle"], quantity=20)
            Declaration.objects.create(user=amira, material=materials["Used Oil"], quantity=3)
            Declaration.objects.create(user=amira, material=materials["Aluminum Can"], quantity=15)

        Offer.objects.get_or_create(
            business=users["cafe_jasmin"], title="Free espresso",
            defaults={"description": "One espresso at Café Jasmin", "coin_cost": 50, "stock": 20},
        )
        Offer.objects.get_or_create(
            business=users["gym_power"], title="-20% on monthly membership",
            defaults={"description": "Valid on a one-month subscription", "coin_cost": 150},
        )

        self.stdout.write(self.style.SUCCESS(
            f"Demo data ready. Accounts (password: {PASSWORD}): "
            + ", ".join(f"{u} ({r})" for u, r, *_ in USERS)
        ))
