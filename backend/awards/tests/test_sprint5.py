"""Sprint 5: rankings, Green Awards, certificates (US21) and the anonymous impact report."""
from datetime import date, datetime, timedelta
from datetime import timezone as utc

from django.contrib.gis.geos import Point
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from awards import services
from awards.models import Award, AwardEdition
from business.models import BusinessPickup, BusinessPickupItem, BusinessProfile, EcoPointTransaction, VisibilityPurchase
from lots.models import Lot, Order
from notifications.models import Notification
from pickups.models import Collection, CollectionItem, PickupRequest
from users.models import User
from waste.models import Declaration, Material

TUNIS, ARIANA = Point(10.1815, 36.8008, srid=4326), Point(10.1647, 36.8625, srid=4326)
YEAR = timezone.localdate().year


def make_user(name, role):
    return User.objects.create_user(name, password="x", role=role, is_approved=True)


def as_user(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


class Base(APITestCase):
    def setUp(self):
        self.admin, self.amira, self.karim = make_user("root", "admin"), make_user("amira", "citizen"), make_user("karim", "citizen")
        self.sami, self.cafe, self.factory = make_user("sami", "collector"), make_user("cafe", "business"), make_user("plast", "factory")
        BusinessProfile.objects.create(user=self.cafe, display_name="Café Jasmin", category="cafe", location=TUNIS)
        self.textile = Material.objects.create(name="Textile", unit="kg", coins_per_unit=4)
        self.bottle = Material.objects.create(name="Plastic Bottle", unit="unit", coins_per_unit=5)

    def collect(self, citizen, kg, location=TUNIS, when=None, material=None):
        line = Declaration.objects.create(user=citizen, material=material or self.textile, quantity=kg, status="verified")
        pickup = PickupRequest.objects.create(citizen=citizen, address="X", location=location, status="completed", preferred_date=date.today())
        c = Collection.objects.create(collector=self.sami, citizen=citizen, pickup=pickup)
        CollectionItem.objects.create(collection=c, declaration=line, declared_quantity=kg, verified_quantity=kg, coins=0)
        if when:
            Collection.objects.filter(pk=c.pk).update(created_at=when)

    def shop_gives(self, shop, kg):
        p = BusinessPickup.objects.create(business=shop, collector=self.sami, date=date.today(), address="Y", location=ARIANA,
                                          status="completed", completed_at=timezone.now())
        BusinessPickupItem.objects.create(pickup=p, material=self.textile, quantity=kg, eco_points=0)

    def categories(self, user, query=""):
        data = as_user(user).get(f"/api/awards/rankings/{query}").json()["categories"]
        return {c["category"]: c for c in data}


class RankingTests(Base):
    def test_order_by_verified_weight(self):
        self.collect(self.amira, 5), self.collect(self.karim, 8)
        self.collect(self.amira, 100, material=self.bottle)  # 100 bottles are 3 kg
        self.collect(self.amira, 1)
        Declaration.objects.create(user=self.karim, material=self.textile, quantity=900)  # not verified
        self.shop_gives(self.cafe, 30)
        lot = Lot.objects.create(collector=self.sami, material=self.textile, quantity=20, region="Tunis", price_per_unit=1, status="delivered")
        Order.objects.create(factory=self.factory, lot=lot, total_price=20, status="delivered", delivered_at=timezone.now())
        lot = Lot.objects.create(collector=self.sami, material=self.textile, quantity=70, region="Tunis", price_per_unit=1, status="ordered")
        Order.objects.create(factory=self.factory, lot=lot, total_price=70)
        found = self.categories(self.amira)
        self.assertEqual([(r["name"], round(r["kg"], 2)) for r in found["citizen"]["rows"]], [("amira", 9), (None, 8)])
        self.assertEqual(found["citizen"]["mine"], {"position": 1, "kg": 9.0, "out_of": 2})
        self.assertEqual([(r["name"], r["kg"]) for r in found["area"]["rows"]], [("Ariana", 30), ("Tunis Centre", 17)])
        self.assertEqual([(r["name"], r["kg"]) for r in found["cafe"]["rows"]], [("Café Jasmin", 30)])
        self.assertEqual([r["kg"] for r in found["factory"]["rows"]], [20])
        self.assertEqual([r["kg"] for r in found["collector"]["rows"]], [47])

    def test_names_of_people_need_their_agreement(self):
        self.collect(self.karim, 8)
        self.assertNotIn("karim", as_user(self.amira).get("/api/awards/rankings/").content.decode())
        self.assertNotIn("sami", as_user(self.amira).get("/api/awards/rankings/").content.decode())
        r = as_user(self.karim).patch("/api/users/profile/", {"show_in_rankings": True}, format="json")
        self.assertTrue(r.json()["show_in_rankings"])
        self.assertIn("karim", as_user(self.amira).get("/api/awards/rankings/").content.decode())

    def test_period_and_own_place_beyond_the_first_ten(self):
        self.collect(self.amira, 50, when=datetime(YEAR - 1, 12, 31, 23, 30, tzinfo=utc.utc))  # already 1 January in Tunis
        self.collect(self.karim, 50, when=datetime(YEAR - 1, 12, 31, 22, 30, tzinfo=utc.utc))  # still 31 December
        self.assertEqual([r["name"] for r in self.categories(self.amira)["citizen"]["rows"]], ["amira"])
        for i in range(12):
            self.collect(make_user(f"c{i}", "citizen"), 100 + i)
        mine = self.categories(self.amira)["citizen"]
        self.assertEqual((len(mine["rows"]), mine["mine"]["position"], mine["mine"]["out_of"]), (10, 13, 13))
        self.assertEqual(as_user(self.amira).get("/api/awards/rankings/?period=week").status_code, 400)
        self.assertEqual(APIClient().get("/api/awards/rankings/").status_code, 401)

    def test_nothing_yet(self):
        self.assertEqual(self.categories(self.amira), {})


class AwardTests(Base):
    def setUp(self):
        super().setUp()
        self.collect(self.karim, 8), self.collect(self.amira, 5), self.shop_gives(self.cafe, 30)
        self.url = f"/api/awards/editions/{YEAR}/"

    def test_publish_certificate_promotion_and_cancel(self):
        api = as_user(self.admin)
        preview = api.get(self.url).json()
        self.assertIsNone(preview["published_at"])
        self.assertEqual({a["category"]: a["name"] for a in preview["awards"]},
                         {"citizen": "karim", "area": "Ariana", "cafe": "Café Jasmin", "collector": "sami"})
        self.assertEqual(as_user(self.amira).get("/api/awards/").json(), [])
        self.assertEqual(api.post(self.url).status_code, 200)
        self.assertEqual(api.post(self.url).status_code, 400)  # only once
        self.collect(self.amira, 500)  # later results do not change the published awards
        shown = {a["category"]: a for a in as_user(self.amira).get("/api/awards/").json()[0]["awards"]}
        self.assertEqual((shown["citizen"]["name"], shown["citizen"]["code"], shown["citizen"]["kg"]), (None, None, 8))
        # certificate: the winner and the admin, not another citizen while the name is private
        award = Award.objects.get(category="citizen")
        link = f"/api/awards/certificates/{award.code}/"
        self.assertEqual(as_user(self.amira).get(link).status_code, 404)
        self.assertEqual(as_user(self.karim).get(link).json()["name"], "karim")
        self.assertEqual(api.get(link).json()["name"], "karim")
        self.assertTrue(Notification.objects.filter(user=self.karim, link=f"/certificate/{award.code}").exists())
        cafe = Award.objects.get(category="cafe")
        self.assertEqual(as_user(self.amira).get(f"/api/awards/certificates/{cafe.code}/").json()["name"], "Café Jasmin")
        # the prize: first in the directory for a year, without paying
        card = as_user(self.amira).get("/api/business/directory/").json()[0]
        self.assertEqual((card["name"], card["featured"]), ("Café Jasmin", True))
        self.assertEqual((cafe.promotion.ends_at - cafe.promotion.starts_at).days, 365)
        EcoPointTransaction.objects.create(user=self.cafe, amount=500, reason="adjustment")
        r = as_user(self.cafe).post("/api/business/visibility/", {"kind": "featured"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("already puts you in front", r.json()["detail"])
        # taken back
        self.assertEqual(api.delete(self.url).status_code, 200)
        self.assertEqual((AwardEdition.objects.count(), Award.objects.count(), VisibilityPurchase.objects.count()), (0, 0, 0))
        self.assertFalse(Notification.objects.filter(link__startswith="/certificate/").exists())
        self.assertEqual(api.delete(self.url).status_code, 400)
        self.assertEqual({a["category"]: a["name"] for a in api.get(self.url).json()["awards"]}["citizen"], "amira")

    def test_only_the_admin_and_a_valid_year(self):
        for user in (self.amira, self.sami, self.cafe, self.factory):
            for call in ("get", "post", "delete"):
                self.assertEqual(getattr(as_user(user), call)(self.url).status_code, 403)
        for year in (YEAR + 1, 1999, YEAR - 1):  # future, too old, nothing collected
            self.assertEqual(as_user(self.admin).post(f"/api/awards/editions/{year}/").status_code, 400)
        self.assertEqual(AwardEdition.objects.count(), 0)


class ReportTests(Base):
    def read(self, query=""):
        return as_user(self.admin).get(f"/api/awards/report/?year={YEAR}{query}").json()

    def test_small_groups_are_never_shown(self):
        self.collect(self.karim, 8)
        self.assertTrue(self.read()["too_small"])
        self.assertNotIn("total", self.read())
        for i in range(6):
            self.collect(make_user(f"t{i}", "citizen"), 10)
        for i in range(5):
            self.collect(make_user(f"a{i}", "citizen"), 2, location=ARIANA)
        self.collect(self.amira, 7, location=Point(10.76, 34.74, srid=4326))  # the only one in Sfax
        data = self.read()
        self.assertAlmostEqual(data["total"]["kg"], 85)
        self.assertEqual(data["participants"], 13)
        self.assertEqual(data["areas"], ["Ariana", "Tunis Centre"])
        # Sfax alone would be found by subtraction, so the smallest shown area joins it
        self.assertEqual([(r["name"], r["kg"]) for r in data["by_area"]], [("Tunis Centre", 68), (None, 17)])
        self.assertTrue(self.read("&area=Sfax")["too_small"])
        self.assertAlmostEqual(self.read("&area=Ariana")["total"]["kg"], 10)

    def test_months_with_few_people_are_hidden(self):
        if timezone.localdate().month < 3:
            self.skipTest("needs two finished months")
        def on(month):
            return datetime(YEAR, month, 10, tzinfo=utc.utc)
        people = [make_user(f"p{i}", "citizen") for i in range(6)]
        for i, p in enumerate(people):
            self.collect(p, 10, when=on(1)), self.collect(p, 1, when=on(2))
        self.collect(people[0], 3, when=on(3))
        self.assertEqual([m["kg"] for m in self.read()["by_month"][:3]], [60, None, None])

    def test_no_name_and_admin_only(self):
        for i in range(6):
            self.collect(make_user(f"secret{i}", "citizen"), 10)
        self.assertNotIn("secret", str(self.read()))
        self.assertEqual(as_user(self.amira).get("/api/awards/report/").status_code, 403)
        self.assertEqual(as_user(self.admin).get("/api/awards/report/?year=20x6").status_code, 400)
