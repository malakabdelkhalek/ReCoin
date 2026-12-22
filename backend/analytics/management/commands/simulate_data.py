"""
Simulated activity in a pilot city (specification, section 5.3), to demonstrate the dashboards:
    python manage.py simulate_data            three years in Tunis
    python manage.py simulate_data --delete   removes all of it

Everything belongs to accounts named "sim_…" that nobody can log in with, and the pages that
show these numbers say that they are simulated. Real accounts are never touched.
"""
import math
from datetime import datetime, time, timedelta
from decimal import Decimal

import numpy as np
from django.contrib.gis.geos import Point
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from analytics.areas import AREAS
from analytics.etl import SIMULATED
from business.models import BusinessPickup, BusinessPickupItem, BusinessProfile, EcoPointTransaction
from pickups.models import Collection, CollectionItem, PickupRequest
from rewards.models import CoinTransaction
from users.models import User
from waste.models import Declaration, Material

DAYS = 1095
# name: (typical quantity of a household, of a business, how often, extra in summer)
HABITS = {
    "Plastic Bottle": (14, 90, 0.30, 0.45),
    "Aluminum Can": (12, 70, 0.18, 0.35),
    "Glass Bottle": (6, 40, 0.12, 0.10),
    "Cardboard": (3, 25, 0.16, -0.05),
    "Used Oil": (1.5, 18, 0.10, -0.10),
    "Textile": (3, 8, 0.09, -0.20),
    "Electronics & Batteries": (1.2, 5, 0.05, 0.0),
}
# How active each area is
WEIGHTS = {"Tunis Centre": 6, "Les Berges du Lac": 4, "Ariana": 4, "El Menzah": 3, "Le Bardo": 3,
           "La Marsa": 3, "Ben Arous": 2, "La Goulette": 1.5, "Manouba": 1.5}


def two(value):
    return Decimal(str(round(float(value), 2)))


def save_with_dates(model, objects, field="created_at"):
    """bulk_create always writes "now" in created_at, so the real date is set afterwards."""
    dates = [getattr(o, field) for o in objects]
    model.objects.bulk_create(objects, batch_size=2000)
    for o, value in zip(objects, dates):
        setattr(o, field, value)
    model.objects.bulk_update(objects, [field], batch_size=1000)


class Command(BaseCommand):
    help = "Create (or delete) three years of simulated collections for the dashboards."

    def add_arguments(self, parser):
        parser.add_argument("--delete", action="store_true")

    @transaction.atomic
    def handle(self, *args, **options):
        people = User.objects.filter(username__startswith=SIMULATED)
        if options["delete"]:
            CollectionItem.objects.filter(collection__citizen__in=people).delete()
            Collection.objects.filter(citizen__in=people).delete()
            BusinessPickupItem.objects.filter(pickup__business__in=people).delete()
            people.delete()
            self.stdout.write(self.style.SUCCESS("Simulated data removed. Run: python manage.py run_etl"))
            return
        if people.exists():
            self.stdout.write("Simulated data is already there. Use --delete to remove it first.")
            return
        materials = {m.name: m for m in Material.objects.filter(name__in=HABITS)}
        if len(materials) < len(HABITS):
            raise CommandError("Some materials are missing. Run first: python manage.py seed_demo")

        rng = np.random.default_rng(2026)
        centres = {name: (lng, lat) for name, lng, lat in AREAS}
        names = list(WEIGHTS)
        share = np.array(list(WEIGHTS.values())) / sum(WEIGHTS.values())

        def account(name, role):
            user = User(username=f"{SIMULATED}{name}", role=role, is_approved=True)
            user.set_unusable_password()
            return user

        User.objects.bulk_create([account("collector", "collector")]
                                 + [account(f"citizen_{i:03}", "citizen") for i in range(1, 121)]
                                 + [account(f"business_{i:02}", "business") for i in range(1, 16)])
        collector = User.objects.get(username=f"{SIMULATED}collector")
        citizens = list(people.filter(role="citizen").order_by("id"))
        businesses = list(people.filter(role="business").order_by("id"))
        types = ["cafe", "restaurant", "hotel", "gym", "shop"]
        BusinessProfile.objects.bulk_create([
            BusinessProfile(user=u, category=types[i % 5], display_name=f"Simulated {types[i % 5]} {i // 5 + 1}")
            for i, u in enumerate(businesses)])
        people.filter(role="citizen", pk__in=[u.pk for u in citizens[::2]]).update(show_in_rankings=True)
        home = {u.pk: str(rng.choice(names, p=share)) for u in citizens + businesses}
        place = {pk: Point(centres[a][0] + rng.normal(0, 0.006), centres[a][1] + rng.normal(0, 0.005), srid=4326)
                 for pk, a in home.items()}

        today = timezone.localdate()
        zone = timezone.get_current_timezone()
        visits, declared, collections, items, coins = [], [], [], [], []
        shop_visits, shop_items, eco = [], [], []

        def quantity(typical, unit, spread=0.45):
            value = typical * math.exp(rng.normal(0, spread))
            return two(max(1, round(value)) if unit == "unit" else max(0.2, round(value, 1)))

        for offset in range(DAYS, 0, -1):
            day = today - timedelta(days=offset)
            growth = 0.45 + 0.55 * (1 - offset / DAYS)
            summer = math.cos(2 * math.pi * (day.timetuple().tm_yday - 205) / 365)
            week = 1.25 if day.weekday() >= 5 else 0.9
            at = datetime.combine(day, time(9), tzinfo=zone) + timedelta(minutes=int(rng.integers(0, 540)))

            for _ in range(rng.poisson(7.5 * growth * week)):
                citizen = citizens[int(rng.integers(0, max(10, int(len(citizens) * growth))))]
                chosen = [n for n, h in HABITS.items() if rng.random() < h[2] * (1 + h[3] * summer) * 1.8]
                if not chosen:
                    continue
                visit = PickupRequest(citizen=citizen, collector=collector, address=home[citizen.pk],
                                      location=place[citizen.pk], preferred_date=day, status="completed",
                                      created_at=at - timedelta(days=1), accepted_at=at, completed_at=at)
                collection = Collection(collector=collector, citizen=citizen, pickup=visit, created_at=at)
                total = Decimal(0)
                for name in chosen:
                    m = materials[name]
                    said = quantity(HABITS[name][0], m.unit)
                    real = said if rng.random() < 0.85 else quantity(float(said) * 0.9, m.unit, 0.08)
                    line = Declaration(user=citizen, material=m, quantity=said, status="verified",
                                       created_at=at - timedelta(days=1))
                    amount = two(real * m.coins_per_unit)
                    declared.append(line)
                    items.append(CollectionItem(collection=collection, declaration=line, declared_quantity=said,
                                                verified_quantity=real, coins=amount))
                    total += amount
                collection.total_coins = total
                visits.append(visit)
                collections.append(collection)
                coins.append(CoinTransaction(user=citizen, amount=total, reason="collection", collection=collection,
                                             description="Simulated collection", created_at=at))

            if day.weekday() == 6:
                continue
            for _ in range(rng.poisson(1.6 * growth)):
                shop = businesses[int(rng.integers(0, len(businesses)))]
                visit = BusinessPickup(business=shop, collector=collector, date=day, address=home[shop.pk],
                                       location=place[shop.pk], status="completed", created_at=at - timedelta(days=2),
                                       accepted_at=at, completed_at=at)
                points = Decimal(0)
                for name in rng.choice(list(HABITS), size=2, replace=False, p=[.28, .2, .15, .17, .13, .04, .03]):
                    m = materials[str(name)]
                    amount = quantity(HABITS[m.name][1] * (1 + HABITS[m.name][3] * summer), m.unit, 0.35)
                    gained = two(amount * m.eco_points_per_unit)
                    points += gained
                    shop_items.append(BusinessPickupItem(pickup=visit, material=m, quantity=amount, eco_points=gained))
                visit.eco_points = points
                shop_visits.append(visit)
                eco.append((visit, points, at))

        save_with_dates(PickupRequest, visits)
        save_with_dates(Declaration, declared)
        save_with_dates(Collection, collections)
        CollectionItem.objects.bulk_create(items, batch_size=2000)
        save_with_dates(CoinTransaction, coins)
        save_with_dates(BusinessPickup, shop_visits)
        BusinessPickupItem.objects.bulk_create(shop_items, batch_size=2000)
        save_with_dates(EcoPointTransaction, [
            EcoPointTransaction(user=v.business, amount=points, reason="pickup",
                                description="Simulated pickup", created_at=at) for v, points, at in eco])

        self.waiting(citizens, materials)
        self.stdout.write(self.style.SUCCESS(
            f"{len(items) + len(shop_items)} simulated lines over {DAYS} days. Now run: python manage.py run_etl"))

    @staticmethod
    def waiting(citizens, materials):
        """Pending declarations: ordinary ones, and three that the admin should be warned about."""
        now = timezone.now()
        rows = [(citizens[i], n, q, i) for i, (n, q) in enumerate(
            [("Plastic Bottle", 12), ("Used Oil", 2), ("Cardboard", 4), ("Aluminum Can", 18), ("Textile", 2.5),
             ("Glass Bottle", 5), ("Plastic Bottle", 20), ("Cardboard", 2)])]
        rows += [(citizens[20], "Plastic Bottle", 900, 3), (citizens[21], "Electronics & Batteries", 60, 5)]
        rows += [(citizens[22], "Aluminum Can", 25, i * 0.4) for i in range(12)]
        save_with_dates(Declaration, [
            Declaration(user=u, material=materials[n], quantity=two(q), created_at=now - timedelta(hours=1 + h))
            for u, n, q, h in rows])
