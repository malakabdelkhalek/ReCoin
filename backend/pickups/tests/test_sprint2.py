"""
Sprint 2 end-to-end API tests:
pickup request -> collector accepts -> QR scan -> validation -> Coins credited
-> citizen redeems an offer -> business uses the coupon -> notifications.
"""
from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework.test import APITestCase

from notifications.models import Notification
from rewards.models import CoinTransaction, Coupon, Offer
from rewards.services import get_balance, qr_code_for
from users.models import User
from waste.models import Declaration, Material


class Sprint2FlowTests(APITestCase):
    def setUp(self):
        self.citizen = User.objects.create_user("amira", password="pass1234!", role="citizen")
        self.other_citizen = User.objects.create_user("omar", password="pass1234!", role="citizen")
        self.collector = User.objects.create_user("sami", password="pass1234!", role="collector", is_approved=True)
        self.collector2 = User.objects.create_user("hedi", password="pass1234!", role="collector", is_approved=True)
        self.business = User.objects.create_user("cafe_jasmin", password="pass1234!", role="business", is_approved=True)
        self.plastic = Material.objects.create(name="Plastic Bottle", unit="unit", coins_per_unit=Decimal("5"))
        self.oil = Material.objects.create(name="Used Oil", unit="litre", coins_per_unit=Decimal("10"))
        self.d1 = Declaration.objects.create(user=self.citizen, material=self.plastic, quantity=20)
        self.d2 = Declaration.objects.create(user=self.citizen, material=self.oil, quantity=3)
        self.tomorrow = (timezone.localdate() + timedelta(days=1)).isoformat()

    def as_(self, user):
        self.client.force_authenticate(user)

    # ---------- Pickups ----------

    def create_pickup(self, decls=None):
        self.as_(self.citizen)
        r = self.client.post("/api/pickups/requests/", {
            "declarations": decls or [self.d1.pk, self.d2.pk],
            "address": "12 Rue de Marseille, Tunis", "preferred_date": self.tomorrow,
            "time_slot": "Morning", "latitude": 36.80, "longitude": 10.18,
        }, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        return r.data["id"]

    def test_citizen_creates_pickup_and_collector_accepts(self):
        pid = self.create_pickup()
        self.as_(self.collector)
        r = self.client.get("/api/pickups/requests/")
        self.assertEqual([p["id"] for p in r.data], [pid])
        self.assertEqual(r.data[0]["lat"], 36.80)

        r = self.client.post(f"/api/pickups/requests/{pid}/accept/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["status"], "accepted")
        self.assertTrue(Notification.objects.filter(user=self.citizen, kind="pickup").exists())

        # A second collector can't take it any more
        self.as_(self.collector2)
        r = self.client.post(f"/api/pickups/requests/{pid}/accept/")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.client.get("/api/pickups/requests/").data, [])

    def test_cannot_put_same_declaration_in_two_open_pickups(self):
        self.create_pickup([self.d1.pk])
        r = self.client.post("/api/pickups/requests/", {
            "declarations": [self.d1.pk], "address": "x", "preferred_date": self.tomorrow,
        }, format="json")
        self.assertEqual(r.status_code, 400)

    def test_cannot_request_pickup_for_someone_elses_declaration(self):
        self.as_(self.other_citizen)
        r = self.client.post("/api/pickups/requests/", {
            "declarations": [self.d1.pk], "address": "x", "preferred_date": self.tomorrow,
        }, format="json")
        self.assertEqual(r.status_code, 400)

    def test_citizen_cancels_pickup(self):
        pid = self.create_pickup()
        r = self.client.post(f"/api/pickups/requests/{pid}/cancel/")
        self.assertEqual(r.data["status"], "cancelled")

    def test_collector_role_required(self):
        self.as_(self.citizen)
        self.assertEqual(self.client.post("/api/pickups/scan/", {"qr_code": "x"}).status_code, 403)
        unapproved = User.objects.create_user("new_collector", password="pass1234!", role="collector")
        self.as_(unapproved)
        self.assertEqual(self.client.post("/api/pickups/scan/", {"qr_code": "x"}).status_code, 403)

    # ---------- QR validation & Coins ----------

    def test_qr_scan_and_validation_credits_coins(self):
        pid = self.create_pickup()
        self.as_(self.collector)
        self.client.post(f"/api/pickups/requests/{pid}/accept/")

        self.as_(self.citizen)
        qr = self.client.get("/api/rewards/wallet/").data["qr_code"]

        self.as_(self.collector)
        scan = self.client.post("/api/pickups/scan/", {"qr_code": qr}).data
        self.assertEqual(scan["citizen"]["username"], "amira")
        self.assertEqual(len(scan["declarations"]), 2)
        self.assertEqual(scan["pickups"][0]["id"], pid)

        # Collector counts 18 bottles (not 20) and 3 litres of oil
        r = self.client.post("/api/pickups/collections/", {
            "qr_code": qr, "pickup": pid,
            "items": [
                {"declaration": self.d1.pk, "verified_quantity": "18"},
                {"declaration": self.d2.pk, "verified_quantity": "3"},
            ],
        }, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(Decimal(r.data["total_coins"]), Decimal("120"))  # 18*5 + 3*10

        self.assertEqual(get_balance(self.citizen), Decimal("120"))
        self.d1.refresh_from_db()
        self.assertEqual(self.d1.status, "verified")
        self.as_(self.citizen)
        self.assertEqual(self.client.get("/api/pickups/requests/").data[0]["status"], "completed")
        self.assertTrue(Notification.objects.filter(user=self.citizen, kind="coins").exists())

        # Same declarations can't be validated twice
        self.as_(self.collector)
        r = self.client.post("/api/pickups/collections/", {
            "qr_code": qr, "items": [{"declaration": self.d1.pk, "verified_quantity": "18"}],
        }, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(get_balance(self.citizen), Decimal("120"))

    def test_dropoff_validation_without_pickup_and_rejection(self):
        self.as_(self.collector)
        r = self.client.post("/api/pickups/collections/", {
            "qr_code": qr_code_for(self.citizen),
            "items": [
                {"declaration": self.d1.pk, "verified_quantity": "20"},
                {"declaration": self.d2.pk, "verified_quantity": "0"},  # rejected
            ],
        }, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(get_balance(self.citizen), Decimal("100"))
        self.d2.refresh_from_db()
        self.assertEqual(self.d2.status, "rejected")

    def test_forged_qr_is_refused(self):
        self.as_(self.collector)
        fake = qr_code_for(self.citizen)[:-3] + "abc"
        self.assertEqual(self.client.post("/api/pickups/scan/", {"qr_code": fake}).status_code, 400)

    def test_cannot_validate_other_citizens_declaration(self):
        self.as_(self.collector)
        r = self.client.post("/api/pickups/collections/", {
            "qr_code": qr_code_for(self.other_citizen),
            "items": [{"declaration": self.d1.pk, "verified_quantity": "20"}],
        }, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(get_balance(self.other_citizen), 0)

    def test_cannot_complete_pickup_accepted_by_another_collector(self):
        pid = self.create_pickup()
        self.as_(self.collector)
        self.client.post(f"/api/pickups/requests/{pid}/accept/")
        self.as_(self.collector2)
        r = self.client.post("/api/pickups/collections/", {
            "qr_code": qr_code_for(self.citizen), "pickup": pid,
            "items": [{"declaration": self.d1.pk, "verified_quantity": "20"}],
        }, format="json")
        self.assertEqual(r.status_code, 400)

    # ---------- Offers & coupons ----------

    def give_coins(self, amount):
        CoinTransaction.objects.create(user=self.citizen, amount=amount, reason="adjustment")

    def create_offer(self, **extra):
        self.as_(self.business)
        data = {"title": "Free coffee", "description": "One espresso", "coin_cost": 50, **extra}
        r = self.client.post("/api/rewards/business/offers/", data, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        return r.data["id"]

    def test_full_offer_and_coupon_flow(self):
        self.give_coins(120)
        oid = self.create_offer(stock=1)
        self.assertTrue(Notification.objects.filter(user=self.citizen, kind="offer").exists())

        self.as_(self.citizen)
        self.assertEqual(len(self.client.get("/api/rewards/offers/").data), 1)
        r = self.client.post(f"/api/rewards/offers/{oid}/redeem/")
        self.assertEqual(r.status_code, 201, r.data)
        code = r.data["code"]
        self.assertEqual(get_balance(self.citizen), Decimal("70"))
        self.assertEqual(Offer.objects.get(pk=oid).stock, 0)
        # Out of stock -> hidden and refused
        self.assertEqual(self.client.get("/api/rewards/offers/").data, [])
        self.assertEqual(self.client.post(f"/api/rewards/offers/{oid}/redeem/").status_code, 400)
        self.assertEqual(get_balance(self.citizen), Decimal("70"))

        self.as_(self.business)
        self.assertEqual(self.client.get(f"/api/rewards/business/coupons/lookup/?code={code.lower()}").data["status"], "active")
        r = self.client.post("/api/rewards/business/coupons/use/", {"code": code})
        self.assertEqual(r.data["status"], "used")
        self.assertEqual(self.client.post("/api/rewards/business/coupons/use/", {"code": code}).status_code, 400)
        self.assertTrue(Notification.objects.filter(user=self.citizen, kind="coupon").exists())

    def test_not_enough_coins(self):
        self.give_coins(10)
        oid = self.create_offer()
        self.as_(self.citizen)
        r = self.client.post(f"/api/rewards/offers/{oid}/redeem/")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(Coupon.objects.count(), 0)
        self.assertEqual(get_balance(self.citizen), Decimal("10"))

    def test_other_business_cannot_use_coupon(self):
        self.give_coins(100)
        oid = self.create_offer()
        self.as_(self.citizen)
        code = self.client.post(f"/api/rewards/offers/{oid}/redeem/").data["code"]
        rival = User.objects.create_user("gym_x", password="pass1234!", role="business", is_approved=True)
        self.as_(rival)
        self.assertEqual(self.client.post("/api/rewards/business/coupons/use/", {"code": code}).status_code, 400)

    def test_inactive_offer_hidden(self):
        oid = self.create_offer()
        self.client.patch(f"/api/rewards/business/offers/{oid}/", {"is_active": False}, format="json")
        self.as_(self.citizen)
        self.assertEqual(self.client.get("/api/rewards/offers/").data, [])

    # ---------- Notifications ----------

    def test_notifications_endpoints(self):
        self.create_offer()
        self.as_(self.citizen)
        self.assertEqual(self.client.get("/api/notifications/unread-count/").data["unread"], 1)
        nid = self.client.get("/api/notifications/").data[0]["id"]
        self.client.post(f"/api/notifications/{nid}/read/")
        self.assertEqual(self.client.get("/api/notifications/unread-count/").data["unread"], 0)
        # Can't see other users' notifications
        self.as_(self.business)
        self.assertEqual(self.client.get("/api/notifications/").data, [])
