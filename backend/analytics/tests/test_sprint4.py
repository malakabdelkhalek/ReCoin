"""Sprint 4: ETL and warehouse, dashboard (US17), forecasts (US18), route (US19), alerts (US20)."""
import itertools
import json
import random
from datetime import date, datetime, timedelta
from datetime import timezone as utc
from decimal import Decimal
from unittest.mock import patch

import pandas as pd
from django.contrib.gis.geos import Point
from django.db import connection
from django.test import SimpleTestCase, TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from analytics import fraud, route
from analytics.areas import area_of
from analytics.etl import run_etl
from analytics.forecast import forecast_material, mean_error, run_forecasts
from analytics.models import DeclarationAlert, MaterialImpact
from analytics.stats import month_start
from business.models import BusinessPickup, BusinessPickupItem
from notifications.models import Notification
from pickups.models import Collection, CollectionItem, PickupRequest
from users.models import User
from waste.models import Declaration, Material

TUNIS, ARIANA = Point(10.1815, 36.8008, srid=4326), Point(10.1647, 36.8625, srid=4326)


def make_user(name, role):
    return User.objects.create_user(name, password="x", role=role, is_approved=True)


def as_user(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


class AreaTests(SimpleTestCase):
    def test_position_then_address(self):
        self.assertEqual(area_of(10.1650, 36.8620), "Ariana")
        self.assertEqual(area_of(2.35, 48.85), "Other")
        self.assertEqual(area_of(None, None, "Zone industrielle, Sfax"), "Sfax")
        self.assertEqual(area_of(None, None, "Rue de Marseille, Tunis"), "Tunis Centre")
        self.assertEqual(area_of(None, None, "12 rue de l'Indépendance, GABES"), "Gabès")
        self.assertEqual(area_of(None, None, ""), "Not located")

    def test_month_start(self):
        self.assertEqual(month_start(date(2026, 1, 15), 1), date(2025, 12, 1))
        self.assertEqual(month_start(date(2026, 12, 31), 11), date(2026, 1, 1))


class WarehouseTests(TransactionTestCase):
    """The ETL uses its own connection, so these tests really write in the test database."""

    def setUp(self):
        self.admin, self.amira = make_user("root", "admin"), make_user("amira", "citizen")
        self.sami, self.cafe = make_user("sami", "collector"), make_user("cafe", "business")
        self.factory = make_user("factory", "factory")
        self.bottle = Material.objects.create(name="Plastic Bottle", unit="unit", coins_per_unit=5)
        self.textile = Material.objects.create(name="Textile", unit="kg", coins_per_unit=4)
        self.mystery = Material.objects.create(name="Cork", unit="litre", coins_per_unit=1)

    def collect(self, material, quantity, when=None, location=TUNIS, citizen=None):
        citizen = citizen or self.amira
        line = Declaration.objects.create(user=citizen, material=material, quantity=quantity, status="verified")
        pickup = PickupRequest.objects.create(citizen=citizen, address="Rue X", location=location,
                                              preferred_date=date.today(), status="completed")
        c = Collection.objects.create(collector=self.sami, citizen=citizen, pickup=pickup)
        CollectionItem.objects.create(collection=c, declaration=line, declared_quantity=quantity,
                                      verified_quantity=quantity, coins=0)
        if when:
            Collection.objects.filter(pk=c.pk).update(created_at=when)

    def test_dashboard_numbers(self):
        self.collect(self.bottle, 100)
        self.collect(self.textile, 10, location=ARIANA)
        self.collect(self.mystery, 7)
        Declaration.objects.create(user=self.amira, material=self.bottle, quantity=999)  # pending: must not count
        done = BusinessPickup.objects.create(business=self.cafe, date=date.today(), address="Y", location=ARIANA,
                                             status="completed", completed_at=timezone.now())
        BusinessPickupItem.objects.create(pickup=done, material=self.bottle, quantity=200, eco_points=0)
        self.assertEqual(run_etl(), 4)
        data = as_user(self.admin).get("/api/analytics/impact/?months=1").json()
        # 300 bottles of 30 g + 10 kg; CO2 only for the bottles: 9 kg x 1.146; cork has no weight
        self.assertAlmostEqual(data["total"]["kg"], 19)
        self.assertAlmostEqual(data["total"]["co2_kg"], 10.314)
        self.assertEqual(data["total"]["lines"], 4)
        self.assertEqual({a["area"]: round(a["kg"], 3) for a in data["by_area"]}, {"Ariana": 16, "Tunis Centre": 3})
        self.assertFalse(data["simulated"])
        only = as_user(self.admin).get("/api/analytics/impact/?area=Ariana&material=Textile").json()
        self.assertAlmostEqual(only["total"]["kg"], 10)
        self.assertEqual(only["total"]["co2_kg"], 0)

    def test_running_twice_does_not_count_twice(self):
        self.collect(self.bottle, 100)
        self.assertEqual((run_etl(), run_etl()), (1, 1))

    def test_days_follow_tunis_and_empty_months_are_zero(self):
        # 23:30 UTC on 30 September is already 1 October in Tunis
        self.collect(self.bottle, 10, when=datetime(2026, 9, 30, 23, 30, tzinfo=utc.utc))
        run_etl()
        with patch("analytics.views.timezone.localdate", return_value=date(2026, 12, 22)):
            months = as_user(self.admin).get("/api/analytics/impact/?months=4").json()["by_month"]
        self.assertEqual([m["month"] for m in months], ["2026-09-01", "2026-10-01", "2026-11-01", "2026-12-01"])
        self.assertEqual([round(m["kg"], 2) for m in months], [0, 0.3, 0, 0])

    def test_no_personal_data_in_the_warehouse(self):
        self.collect(self.bottle, 10)
        run_etl()
        with connection.cursor() as cursor:
            cursor.execute("SELECT column_name FROM information_schema.columns WHERE table_schema = 'warehouse'")
            columns = {row[0] for row in cursor.fetchall()}
        for word in ("user", "citizen", "username", "phone", "address", "lng", "lat"):
            self.assertNotIn(word, " ".join(columns).split())
        self.assertNotIn("amira", as_user(self.admin).get("/api/analytics/impact/").content.decode())

    def test_admin_factor_is_kept(self):
        run_etl()
        MaterialImpact.objects.filter(material=self.bottle).update(kg_per_unit=Decimal("0.05"))
        self.collect(self.bottle, 100)
        run_etl()
        self.assertAlmostEqual(as_user(self.admin).get("/api/analytics/impact/").json()["total"]["kg"], 5)

    def test_simulated_businesses_are_not_listed(self):
        make_user("sim_business_01", "business")
        cards = as_user(self.amira).get("/api/business/directory/").json()
        self.assertEqual(len(cards), 2)  # the café and the factory
        self.assertNotIn("sim_", str(cards))

    def test_simulated_lines_are_announced(self):
        self.collect(self.bottle, 10, citizen=make_user("sim_citizen_001", "citizen"))
        run_etl()
        self.assertTrue(as_user(self.admin).get("/api/analytics/impact/").json()["simulated"])

    def test_empty_platform_and_refresh(self):
        admin = as_user(self.admin)
        self.assertEqual(admin.post("/api/analytics/refresh/").json(), {"rows": 0})
        data = admin.get("/api/analytics/impact/").json()
        self.assertEqual((data["total"]["kg"], data["by_month"]), (0, []))
        self.assertIsNotNone(data["updated_at"])
        self.assertEqual(run_forecasts(date.today()), 0)
        self.assertTrue(all(m["forecast"] == [] for m in as_user(self.factory).get("/api/analytics/forecasts/").json()["materials"]))

    def test_who_can_read(self):
        for url, role in (("impact", "admin"), ("alerts", "admin"), ("forecasts", "factory"), ("route", "collector")):
            for user in (self.admin, self.amira, self.sami, self.cafe, self.factory):
                expected = 200 if user.role == role else 403
                self.assertEqual(as_user(user).get(f"/api/analytics/{url}/").status_code, expected, (url, user.role))
            self.assertEqual(APIClient().get(f"/api/analytics/{url}/").status_code, 401)
        self.assertEqual(as_user(self.sami).post("/api/analytics/refresh/").status_code, 403)
        self.assertEqual(as_user(self.admin).get("/api/analytics/impact/?months=abc").status_code, 400)


class ForecastTests(SimpleTestCase):
    def test_growth_is_followed_and_tested_on_unseen_months(self):
        days = pd.date_range("2025-01-01", "2026-12-10")
        series = pd.Series([10 + i * 0.05 for i in range(len(days))], index=days)
        result, test = forecast_material(series, date(2026, 12, 22))
        self.assertEqual([m.strftime("%Y-%m") for m in result.index], ["2026-12", "2027-01", "2027-02", "2027-03"])
        january = sum(10 + i * 0.05 for i in range(730, 761))
        self.assertAlmostEqual(result["expected"].iloc[1] / january, 1, delta=0.03)
        self.assertTrue((result["low"] <= result["expected"]).all() and (result["expected"] <= result["high"]).all())
        self.assertEqual(test["method"], "prophet")
        self.assertLess(test["error_pct"], test["simple_error_pct"])

    def test_the_simple_average_is_used_when_it_was_closer(self):
        days = pd.date_range("2025-06-01", "2026-12-10")
        series = pd.Series(1.0, index=days)
        with patch("analytics.forecast.predict", side_effect=lambda past, start, months: pd.DataFrame(
                {"expected": 99.0}, index=pd.date_range(start, periods=months, freq="MS"))):
            result, test = forecast_material(series, date(2026, 12, 22))
        self.assertEqual(test["method"], "average")
        self.assertAlmostEqual(result["expected"].iloc[0], 91 / 3)  # September to November

    def test_short_history_gives_no_forecast(self):
        series = pd.Series(1.0, index=pd.date_range("2026-10-01", "2026-12-10"))
        self.assertEqual(forecast_material(series, date(2026, 12, 22)), (None, None))

    def test_error_measure(self):
        self.assertAlmostEqual(mean_error(pd.Series([90, 120]), pd.Series([100, 100])), 15)
        self.assertIsNone(mean_error(pd.Series([1]), pd.Series([0])))


class OrderTests(SimpleTestCase):
    def test_close_to_the_perfect_order(self):
        rng, worst = random.Random(4), 1
        for _ in range(40):
            points = [(rng.random(), rng.random()) for _ in range(7)]
            cost = [[((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5 for b in points] for a in points]
            for fixed in (True, False):
                order = route.best_order(cost, fixed)
                self.assertEqual(sorted(order), list(range(7)))
                if fixed:
                    self.assertEqual(order[0], 0)
                    perfect = min(route.length((0, *p), cost) for p in itertools.permutations(range(1, 7)))
                else:
                    perfect = min(route.length(p, cost) for p in itertools.permutations(range(7)))
                worst = max(worst, route.length(order, cost) / perfect)
        self.assertLess(worst, 1.02)


@override_settings(OSRM_URL="")
class RouteTests(APITestCase):
    def setUp(self):
        self.sami, self.other = make_user("sami", "collector"), make_user("other", "collector")
        self.amira, self.cafe = make_user("amira", "citizen"), make_user("cafe", "business")
        self.day = timezone.localdate() + timedelta(days=1)

    def home(self, x, collector=None, day=None, location=True):
        return PickupRequest.objects.create(
            citizen=self.amira, collector=collector or self.sami, status="accepted", address=f"Home {x}",
            location=Point(x, 36.8, srid=4326) if location else None, preferred_date=day or self.day,
            accepted_at=timezone.now())

    def test_best_order_with_businesses(self):
        self.home(10.20), self.home(10.10), self.home(10.15)
        BusinessPickup.objects.create(business=self.cafe, collector=self.sami, status="accepted", date=self.day,
                                      address="Café", location=Point(10.12, 36.8, srid=4326), accepted_at=timezone.now())
        self.home(10.11, collector=self.other)
        self.home(10.11, day=self.day + timedelta(days=1))
        self.home(10.5, location=False)
        data = as_user(self.sami).get("/api/analytics/route/?latitude=36.8&longitude=10.09").json()
        self.assertEqual([s["address"] for s in data["route"]["stops"]], ["Home 10.1", "Café", "Home 10.15", "Home 10.2"])
        self.assertLess(data["route"]["total_km"], data["route"]["list_km"])
        self.assertFalse(data["route"]["roads"])
        self.assertEqual([s["address"] for s in data["not_located"]], ["Home 10.5"])
        self.assertEqual([d["pickups"] for d in data["days"]], [5, 1])

    def test_nothing_to_collect_and_bad_values(self):
        api = as_user(self.sami)
        self.assertIsNone(api.get("/api/analytics/route/").json()["route"])
        for query in ("date=tomorrow", "latitude=x&longitude=1", "latitude=nan&longitude=1", "latitude=95&longitude=1"):
            self.assertEqual(api.get(f"/api/analytics/route/?{query}").status_code, 400, query)

    @override_settings(OSRM_URL="http://osrm.test")
    def test_osrm_roads_are_used_and_only_receive_coordinates(self):
        self.home(10.10), self.home(10.20)
        asked = []

        def answer(request, timeout):
            asked.append(request.full_url)
            data = ({"code": "Ok", "durations": [[0, 600], [60, 0]], "distances": [[0, 9000], [1000, 0]]}
                    if "/table/" in request.full_url else
                    {"code": "Ok", "routes": [{"geometry": {"coordinates": [[10.2, 36.8], [10.15, 36.9], [10.1, 36.8]]}}]})
            from io import BytesIO
            return BytesIO(json.dumps(data).encode())

        with patch("analytics.route.urllib.request.urlopen", answer):
            data = as_user(self.sami).get("/api/analytics/route/").json()["route"]
        self.assertTrue(data["roads"])
        self.assertEqual([s["address"] for s in data["stops"]], ["Home 10.2", "Home 10.1"])  # one-way street
        self.assertEqual((data["total_km"], data["total_minutes"], data["list_km"]), (1.0, 1, 9.0))
        self.assertEqual(data["line"][1], [36.9, 10.15])
        self.assertFalse(any("amira" in url or "Home" in url for url in asked))


class AlertTests(APITestCase):
    def setUp(self):
        self.admin, self.sami = make_user("root", "admin"), make_user("sami", "collector")
        self.bottle = Material.objects.create(name="Plastic Bottle", unit="unit", coins_per_unit=5)
        rng = random.Random(1)
        self.people = [make_user(f"c{i}", "citizen") for i in range(20)]
        for i in range(120):
            self.declare(self.people[i % 20], rng.randint(8, 24), "verified", days=i % 90 + 2)

    def declare(self, user, quantity, status="pending", days=0):
        d = Declaration.objects.create(user=user, material=self.bottle, quantity=quantity, status=status)
        if days:
            Declaration.objects.filter(pk=d.pk).update(created_at=timezone.now() - timedelta(days=days))
        return d

    def test_only_unusual_declarations_with_a_reason(self):
        normal, big = self.declare(self.people[0], 15), self.declare(self.people[1], 900)
        for _ in range(9):
            self.declare(self.people[2], 12)
        self.assertEqual(as_user(self.admin).post("/api/analytics/alerts/").status_code, 200)
        alerts = as_user(self.admin).get("/api/analytics/alerts/").json()
        self.assertIn(big.pk, [a["declaration"]["id"] for a in alerts])
        self.assertNotIn(normal.pk, [a["declaration"]["id"] for a in alerts])
        codes = {a["declaration"]["username"]: {r["code"] for r in a["reasons"]} for a in alerts}
        self.assertEqual(codes, {"c1": {"quantity"}, "c2": {"many"}})
        self.assertTrue(all(Declaration.objects.get(pk=a["declaration"]["id"]).status == "pending" for a in alerts))

    def test_person_who_often_overstates(self):
        liar = make_user("liar", "citizen")
        for _ in range(4):
            line = self.declare(liar, 20, "verified", days=20)
            c = Collection.objects.create(collector=self.sami, citizen=liar)
            CollectionItem.objects.create(collection=c, declaration=line, declared_quantity=20, verified_quantity=5, coins=0)
        new = self.declare(liar, 20)
        fraud.scan()
        self.assertEqual(DeclarationAlert.objects.get(declaration=new).reasons, [{"code": "overstated", "value": 4.0}])

    def test_few_declarations_give_no_alert(self):
        Declaration.objects.all().delete()
        self.declare(self.people[0], 5000)
        self.assertEqual(fraud.scan(), 0)

    def test_clear_and_reject(self):
        api = as_user(self.admin)
        fine, wrong = self.declare(self.people[1], 900), self.declare(self.people[3], 800)
        pickup = PickupRequest.objects.create(citizen=self.people[3], collector=self.sami, address="X", status="accepted",
                                              preferred_date=timezone.localdate())
        pickup.declarations.add(wrong)
        fraud.scan()
        ids = {a.declaration_id: a.pk for a in DeclarationAlert.objects.all()}
        self.assertEqual(api.post(f"/api/analytics/alerts/{ids[fine.pk]}/review/", {}, format="json").status_code, 400)
        self.assertEqual(api.post(f"/api/analytics/alerts/{ids[fine.pk]}/review/", {"reject": False}, format="json").status_code, 200)
        self.assertEqual(api.post(f"/api/analytics/alerts/{ids[wrong.pk]}/review/", {"reject": True}, format="json").status_code, 200)
        self.assertEqual(api.post(f"/api/analytics/alerts/{ids[wrong.pk]}/review/", {"reject": False}, format="json").status_code, 400)
        self.assertEqual(api.post("/api/analytics/alerts/99999/review/", {"reject": True}, format="json").status_code, 404)
        self.assertEqual(as_user(self.sami).post(f"/api/analytics/alerts/{ids[fine.pk]}/review/", {"reject": True}, format="json").status_code, 403)
        for d in (fine, wrong, pickup):
            d.refresh_from_db()
        self.assertEqual((fine.status, wrong.status, pickup.status), ("pending", "rejected", "cancelled"))
        self.assertTrue(Notification.objects.filter(user=self.people[3], message__contains="refused after a check").exists())
        self.assertTrue(Notification.objects.filter(user=self.sami, message__contains="nothing left").exists())
        self.assertEqual(fraud.scan(), 0)  # a reviewed declaration does not come back
        self.assertEqual(len(api.get("/api/analytics/alerts/?status=reviewed").json()), 2)

    def test_collected_in_the_meantime(self):
        big = self.declare(self.people[1], 900)
        fraud.scan()
        Declaration.objects.filter(pk=big.pk).update(status="verified")
        alert = DeclarationAlert.objects.get()
        r = as_user(self.admin).post(f"/api/analytics/alerts/{alert.pk}/review/", {"reject": True}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(as_user(self.admin).get("/api/analytics/alerts/").json(), [])
        self.assertEqual(fraud.scan(), 0)
