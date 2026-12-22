"""
Create demo data for the Sprint 2 and Sprint 3 validations:
    python manage.py seed_demo

Safe to run several times (it never duplicates or deletes anything).
"""
from decimal import Decimal

from django.contrib.gis.geos import Point
from django.core.management.base import BaseCommand

from locations.models import DropOffPoint
from business.models import BusinessProfile, PickupSchedule
from business.services import generate_scheduled_pickups
from lots.models import MaterialNeed
from rewards.models import Offer
from users.models import User
from waste.models import Declaration, Material

PASSWORD = "Recoin2026!"

USERS = [
    ("amira", "citizen", "22 111 222", "Rue de Marseille, Tunis"),
    ("sami", "collector", "55 333 444", "Bab Saadoun, Tunis"),
    ("cafe_jasmin", "business", "71 555 666", "Avenue Habib Bourguiba, Tunis"),
    ("gym_power", "business", "71 777 888", "Lac 2, Tunis"),
    ("plastitex", "factory", "74 999 000", "Zone industrielle, Sfax"),
]

# name, unit, Coins per unit (citizens), Eco Points per unit (businesses/factories)
MATERIALS = [
    ("Plastic Bottle", "unit", "5", "1"),
    ("Used Oil", "litre", "10", "3"),
    ("Aluminum Can", "unit", "3", "1"),
    ("Cardboard", "kg", "2", "2"),
    ("Textile", "kg", "4", "3"),
    ("Glass Bottle", "unit", "2", "1"),
    ("Electronics & Batteries", "kg", "15", "5"),
]

# Sprint 3: public listing of businesses/factories (name, category, longitude, latitude)
PROFILES = {
    "cafe_jasmin": ("Café Jasmin", "cafe", 10.1830, 36.8000),
    "gym_power": ("Gym Power", "gym", 10.2410, 36.8420),
    "plastitex": ("PlastiTex Sfax", "factory", 10.7600, 34.7400),
}

POINTS = [
    ("Point Vert Bourguiba", "Avenue Habib Bourguiba", 10.1815, 36.8008, "Plastic, Cans, Cardboard"),
    ("Point Vert Lafayette", "Place Lafayette", 10.1806, 36.8150, "Plastic, Used Oil, Glass"),
    ("Point Vert Lac 1", "Les Berges du Lac", 10.2318, 36.8330, "Plastic, Cans, Used Oil, Cardboard, Glass, Electronics"),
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
        for name, unit, rate, eco in MATERIALS:
            materials[name], _ = Material.objects.get_or_create(
                name=name, defaults={"unit": unit, "coins_per_unit": Decimal(rate),
                                     "eco_points_per_unit": Decimal(eco)}
            )
            m = materials[name]
            if m.eco_points_per_unit == 1 and Decimal(eco) != 1:  # Sprint 2 databases: set the demo rate once
                m.eco_points_per_unit = Decimal(eco)
                m.save(update_fields=["eco_points_per_unit"])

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

        # ---------- Sprint 3 ----------
        for username, (display, category, lng, lat) in PROFILES.items():
            BusinessProfile.objects.get_or_create(
                user=users[username],
                defaults={"display_name": display, "category": category, "address": users[username].address,
                          "location": Point(lng, lat, srid=4326)},
            )
        if not PickupSchedule.objects.filter(business=users["cafe_jasmin"]).exists():
            schedule = PickupSchedule.objects.create(
                business=users["cafe_jasmin"], weekday=0, time_slot="Morning",
                address="Avenue Habib Bourguiba, Tunis", location=Point(10.1830, 36.8000, srid=4326),
                note="Back door, ask for Nour",
            )
            schedule.materials.set([materials["Used Oil"], materials["Plastic Bottle"]])
        generate_scheduled_pickups()
        MaterialNeed.objects.get_or_create(
            factory=users["plastitex"], material=materials["Plastic Bottle"],
            defaults={"quantity_per_month": Decimal("2000"), "region": "Tunis",
                      "note": "PET bottles for textile fibre"},
        )

        self.stdout.write(self.style.SUCCESS(
            f"Demo data ready. Accounts (password: {PASSWORD}): "
            + ", ".join(f"{u} ({r})" for u, r, *_ in USERS)
        ))
