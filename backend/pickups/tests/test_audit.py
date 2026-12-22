"""Regression tests for the bugs found during the full review of Sprints 1 and 2."""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from locations.models import DropOffPoint
from django.contrib.gis.geos import Point
from pickups.models import Collection, PickupRequest
from rewards.models import Coupon, Offer
from rewards.services import credit_coins, get_balance, qr_code_for
from waste.models import Declaration, Material

User = get_user_model()
PASSWORD = "Str0ng-Pass!"


def client_for(user):
    c = APIClient(raise_request_exception=False)
    c.force_authenticate(user)
    return c


class Base(APITestCase):
    def setUp(self):
        mk = lambda n, r, ok=True: User.objects.create_user(
            username=n, email=f"{n}@test.tn", password=PASSWORD, role=r, is_approved=ok)
        self.citizen, self.other = mk("cit", "citizen"), mk("cit2", "citizen")
        self.collector, self.collector2 = mk("col", "collector"), mk("col2", "collector")
        self.business, self.admin = mk("biz", "business"), mk("boss", "admin")
        self.mat = Material.objects.create(name="Plastic", unit="kg", coins_per_unit=5)
        self.qr = qr_code_for(self.citizen)

    def decl(self, qty=2, user=None):
        return Declaration.objects.create(user=user or self.citizen, material=self.mat, quantity=qty)

    def pickup(self, *decls, collector=None):
        p = PickupRequest.objects.create(
            citizen=self.citizen, address="Tunis", preferred_date=timezone.localdate(),
            collector=collector, status="accepted" if collector else "pending")
        p.declarations.set(decls)
        return p

    def validate(self, items, by=None, **extra):
        return client_for(by or self.collector).post("/api/pickups/collections/", {
            "qr_code": self.qr,
            "items": [{"declaration": d.pk, "verified_quantity": q} for d, q in items], **extra,
        }, format="json")


class AccountAudit(Base):
    def register(self, **kw):
        return APIClient(raise_request_exception=False).post("/api/users/register/", {
            "username": "newbie", "email": "newbie@test.tn", "password": PASSWORD, "role": "citizen", **kw})

    def test_nobody_can_register_as_admin(self):
        self.assertEqual(self.register(role="admin").status_code, 400)

    def test_unapproved_admin_cannot_approve_accounts(self):
        fake = User.objects.create_user(username="fake", password=PASSWORD, role="admin")
        r = client_for(fake).post(f"/api/users/admin/approve/{fake.pk}/")
        self.assertEqual(r.status_code, 403)

    def test_superuser_can_use_admin_pages(self):
        root = User.objects.create_superuser("root", "root@test.tn", PASSWORD)
        self.assertEqual(root.role, "admin")
        self.assertEqual(client_for(root).get("/api/users/admin/pending/").status_code, 200)

    def test_email_must_be_unique_and_present(self):
        self.assertEqual(self.register(email="CIT@test.tn").status_code, 400)
        self.assertEqual(self.register(email="").status_code, 400)

    def test_profile_cannot_take_someone_elses_email(self):
        r = client_for(self.citizen).patch("/api/users/profile/", {"email": "cit2@test.tn"})
        self.assertEqual(r.status_code, 400)

    def test_profile_role_and_approval_are_read_only(self):
        client_for(self.citizen).patch("/api/users/profile/", {"role": "admin"})
        self.citizen.refresh_from_db()
        self.assertEqual(self.citizen.role, "citizen")


class WasteAudit(Base):
    def test_quantity_must_be_positive(self):
        for q in ("-5", "0"):
            r = client_for(self.citizen).post("/api/waste/declarations/", {"material": self.mat.pk, "quantity": q})
            self.assertEqual(r.status_code, 400, q)

    def test_only_citizens_and_businesses_declare(self):
        r = client_for(self.collector).post("/api/waste/declarations/", {"material": self.mat.pk, "quantity": 1})
        self.assertEqual(r.status_code, 403)


class PickupAudit(Base):
    def create(self, **kw):
        return client_for(self.citizen).post("/api/pickups/requests/", {
            "declarations": [self.decl().pk], "address": "Tunis",
            "preferred_date": str(timezone.localdate() + timedelta(days=1)), **kw}, format="json")

    def test_impossible_coordinates_refused(self):
        self.assertEqual(self.create(latitude=999, longitude=10).status_code, 400)

    def test_half_a_coordinate_refused(self):
        self.assertEqual(self.create(latitude=36.8).status_code, 400)

    def test_open_request_hides_phone_until_accepted(self):
        self.citizen.phone = "22111222"
        self.citizen.save()
        self.pickup(self.decl())
        r = client_for(self.collector).get("/api/pickups/requests/")
        self.assertFalse(r.data[0]["citizen_phone"])

    def test_pickup_only_accepts_its_own_declarations(self):
        a, b = self.decl(), self.decl()
        p = self.pickup(a, collector=self.collector)
        self.assertEqual(self.validate([(b, 2)], pickup=p.pk).status_code, 400)

    def test_declaration_in_accepted_pickup_not_taken_by_another_collector(self):
        a = self.decl()
        self.pickup(a, collector=self.collector)
        self.assertEqual(self.validate([(a, 2)], by=self.collector2).status_code, 400)

    def test_dropoff_closes_waiting_pickup(self):
        a = self.decl()
        p = self.pickup(a)
        self.assertEqual(self.validate([(a, 2)]).status_code, 201)
        p.refresh_from_db()
        self.assertEqual(p.status, "cancelled")

    def test_unknown_dropoff_point_refused(self):
        self.assertEqual(self.validate([(self.decl(), 1)], dropoff_point=99999).status_code, 400)

    def test_many_declarations_in_one_collection(self):
        r = self.validate([(self.decl(), 2) for _ in range(40)])
        self.assertEqual(r.status_code, 201)
        self.assertEqual(get_balance(self.citizen), Decimal("400"))

    def test_huge_quantity_is_a_clean_error(self):
        self.assertEqual(self.validate([(self.decl(), "99999999.99")]).status_code, 400)

    def test_all_rejected_does_not_announce_zero_coins(self):
        self.assertEqual(self.validate([(self.decl(), 0)]).status_code, 201)
        self.assertNotIn("+0", self.citizen.notifications.first().message)

    def test_malformed_codes_are_clean_errors(self):
        for bad in (123, ["x"], {"a": 1}, None):
            r = client_for(self.collector).post("/api/pickups/scan/", {"qr_code": bad}, format="json")
            self.assertEqual(r.status_code, 400, bad)
            r = client_for(self.business).post("/api/rewards/business/coupons/use/", {"code": bad}, format="json")
            self.assertEqual(r.status_code, 400, bad)


class OfferAudit(Base):
    def offer(self, **kw):
        return Offer.objects.create(**{"business": self.business, "title": "Coffee", "coin_cost": 10, **kw})

    def test_offer_of_unapproved_business_not_redeemable(self):
        o = self.offer()
        credit_coins(self.citizen, 50, "t")
        User.objects.filter(pk=self.business.pk).update(is_approved=False)
        self.assertEqual(client_for(self.citizen).post(f"/api/rewards/offers/{o.pk}/redeem/").status_code, 400)

    def test_longest_title_allowed(self):
        User.objects.filter(pk=self.business.pk).update(username="b" * 150)
        self.business.refresh_from_db()
        r = client_for(self.business).post("/api/rewards/business/offers/", {"title": "t" * 150, "coin_cost": 5}, format="json")
        self.assertEqual(r.status_code, 201)
        credit_coins(self.citizen, 50, "t")
        r = client_for(self.citizen).post(f"/api/rewards/offers/{r.data['id']}/redeem/")
        self.assertEqual(r.status_code, 201, r.data)

    def test_huge_cost_is_a_clean_error(self):
        r = client_for(self.business).post("/api/rewards/business/offers/", {"title": "x", "coin_cost": 99999999999})
        self.assertEqual(r.status_code, 400)

    def test_coupon_used_once_and_only_by_its_business(self):
        o = self.offer(stock=1)
        credit_coins(self.citizen, 50, "t")
        c = client_for(self.citizen)
        code = c.post(f"/api/rewards/offers/{o.pk}/redeem/").data["code"]
        self.assertEqual(c.post(f"/api/rewards/offers/{o.pk}/redeem/").status_code, 400)  # out of stock
        b = client_for(self.business)
        self.assertEqual(b.post("/api/rewards/business/coupons/use/", {"code": code}).status_code, 200)
        self.assertEqual(b.post("/api/rewards/business/coupons/use/", {"code": code}).status_code, 400)


class PermissionMatrix(Base):
    """Every endpoint against every role: who gets in, who doesn't."""

    def test_matrix(self):
        everyone = {"citizen", "collector", "business", "factory", "admin"}
        self.factory = User.objects.create_user(username="fac", password=PASSWORD, role="factory", is_approved=True)
        users = {"citizen": self.citizen, "collector": self.collector, "business": self.business,
                 "factory": self.factory, "admin": self.admin}
        matrix = {
            "/api/users/profile/": everyone, "/api/waste/materials/": everyone,
            "/api/locations/dropoff-points/": everyone, "/api/notifications/": everyone,
            "/api/notifications/unread-count/": everyone, "/api/pickups/requests/": everyone,
            "/api/pickups/collections/": everyone, "/api/users/admin/pending/": {"admin"},
            "/api/rewards/wallet/": {"citizen"}, "/api/rewards/offers/": {"citizen"},
            "/api/rewards/coupons/": {"citizen"}, "/api/rewards/business/offers/": {"business"},
            "/api/rewards/business/coupons/": {"business"},
        }
        for url, allowed in matrix.items():
            public = url == "/api/waste/materials/"  # rates are shown on the landing page
            self.assertEqual(APIClient().get(url).status_code, 200 if public else 401, url)
            for role, user in users.items():
                self.assertEqual(client_for(user).get(url).status_code,
                                 200 if role in allowed else 403, f"{role} {url}")
