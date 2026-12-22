"""Regression tests for the bugs found during the full review of Sprint 3."""
from datetime import timedelta
from decimal import Decimal

from business.models import BusinessPickup, PickupSchedule, VisibilityPurchase
from business.services import credit_eco_points, get_eco_balance
from lots.models import Lot
from users.models import User
from waste.models import Material

from .test_sprint3 import Sprint3Base


class Sprint3Audit(Sprint3Base):
    def setUp(self):
        super().setUp()
        self.client.raise_request_exception = False

    def post(self, url, data=None):
        return self.client.post(url, data or {}, format="json")

    def patch(self, url, data):
        return self.client.patch(url, data, format="json")

    # ---------- schedules ----------

    def test_restarted_schedule_brings_its_pickup_back(self):
        sid = self.schedule()
        self.patch(f"/api/business/schedules/{sid}/", {"is_active": False})
        self.patch(f"/api/business/schedules/{sid}/", {"is_active": True})
        self.assertEqual(BusinessPickup.objects.get(schedule_id=sid).status, "pending")

    def test_editing_a_schedule_does_not_revive_a_cancelled_pickup(self):
        sid = self.schedule()
        p = BusinessPickup.objects.get(schedule_id=sid)
        self.post(f"/api/business/pickups/{p.pk}/cancel/")
        self.patch(f"/api/business/schedules/{sid}/", {"note": "Ring twice"})
        p.refresh_from_db()
        self.assertEqual(p.status, "cancelled")

    def test_moving_a_schedule_moves_its_waiting_pickup(self):
        sid = self.schedule()
        other = (self.today.weekday() + 1) % 7
        self.patch(f"/api/business/schedules/{sid}/", {"weekday": other, "address": "New street"})
        waiting = BusinessPickup.objects.filter(schedule_id=sid, status="pending")
        self.assertEqual([p.date.weekday() for p in waiting], [other])
        self.assertEqual(waiting[0].address, "New street")

    def test_impossible_coordinates_refused(self):
        self.as_(self.business)
        base = {"materials": [self.plastic.pk], "weekday": 1, "address": "x"}
        self.assertEqual(self.post("/api/business/schedules/", {**base, "latitude": 999, "longitude": 10}).status_code, 400)
        self.assertEqual(self.post("/api/business/schedules/", {**base, "latitude": 36.8}).status_code, 400)
        self.assertEqual(self.client.put("/api/business/profile/", {"latitude": 999, "longitude": 1},
                                         format="json").status_code, 400)

    def test_past_pickup_cannot_be_accepted(self):
        p = BusinessPickup.objects.create(business=self.business, address="x", date=self.today - timedelta(days=3))
        self.as_(self.collector)
        self.assertEqual(self.post(f"/api/business/pickups/{p.pk}/accept/").status_code, 400)

    # ---------- Eco Points ----------

    def test_huge_quantity_is_a_clean_error(self):
        p = self.accepted_pickup()
        r = self.post(f"/api/business/pickups/{p.pk}/complete/",
                      {"items": [{"material": self.oil.pk, "quantity": "99999999.99"}]})
        self.assertEqual(r.status_code, 400)

    def test_many_materials_with_long_names(self):
        p = self.accepted_pickup()
        items = [{"material": Material.objects.create(name=f"{i}" + "m" * 90, unit="kg", coins_per_unit=1).pk,
                  "quantity": "1"} for i in range(6)]
        self.assertEqual(self.post(f"/api/business/pickups/{p.pk}/complete/", {"items": items}).status_code, 201)

    def test_buying_featured_twice_adds_time(self):
        credit_eco_points(self.business, Decimal("400"), "adjustment", "test")
        self.as_(self.business)
        for _ in range(2):
            self.assertEqual(self.post("/api/business/visibility/", {"kind": "featured"}).status_code, 201)
        ends = sorted(VisibilityPurchase.objects.values_list("ends_at", flat=True))
        self.assertEqual(round((ends[1] - ends[0]).total_seconds() / 86400), 7)

    def test_long_notification_with_long_name(self):
        User.objects.filter(pk=self.business.pk).update(username="b" * 150)
        self.business.refresh_from_db()
        credit_eco_points(self.business, Decimal("400"), "adjustment", "test")
        self.as_(self.business)
        self.assertEqual(self.post("/api/business/visibility/",
                                   {"kind": "notification", "message": "x" * 200}).status_code, 201)

    # ---------- lots and orders ----------

    def lot(self, price="1", qty=50):
        item = self.citizen_collection(qty).items.first()
        self.as_(self.collector)
        return self.post("/api/lots/", {"material": self.plastic.pk, "collection_items": [item.pk],
                                        "price_per_unit": price, "region": "Tunis"})

    def test_bad_filters_and_ids_are_clean_errors(self):
        self.as_(self.factory)
        self.assertLess(self.client.get("/api/lots/?material=abc").status_code, 500)
        for bad in ("abc", [1], {"a": 1}, 10 ** 30):
            self.assertEqual(self.post("/api/lots/orders/", {"lot_id": bad}).status_code, 400, bad)
        self.as_(self.collector)
        self.assertEqual(self.post("/api/lots/", {"material": 10 ** 30, "collection_items": [10 ** 30],
                                                  "price_per_unit": "1", "region": "x"}).status_code, 400)

    def test_price_too_large_to_store_is_refused_when_creating_the_lot(self):
        self.assertEqual(self.lot(price="9999999.999", qty=5000).status_code, 400)

    def test_admin_can_open_an_order(self):
        lot = self.lot().data
        self.as_(self.factory)
        oid = self.post("/api/lots/orders/", {"lot_id": lot["id"]}).data["id"]
        self.as_(User.objects.create_user("boss", password="pass1234!", role="admin", is_approved=True))
        self.assertEqual(self.client.get(f"/api/lots/orders/{oid}/").status_code, 200)

    def test_delivered_order_cannot_be_cancelled_or_delivered_again(self):
        lot = self.lot().data
        self.as_(self.factory)
        oid = self.post("/api/lots/orders/", {"lot_id": lot["id"]}).data["id"]
        self.as_(self.collector)
        self.assertEqual(self.post(f"/api/lots/orders/{oid}/deliver/").status_code, 200)
        self.assertEqual(self.post(f"/api/lots/orders/{oid}/deliver/").status_code, 400)
        self.as_(self.factory)
        self.assertEqual(self.post(f"/api/lots/orders/{oid}/cancel/").status_code, 400)
        self.assertEqual(Lot.objects.get(pk=lot["id"]).status, "delivered")
        self.assertEqual(get_eco_balance(self.factory), Decimal("50"))

    def test_role_matrix(self):
        admin = User.objects.create_user("boss", password="pass1234!", role="admin", is_approved=True)
        waiting = User.objects.create_user("newbiz", password="pass1234!", role="business")
        users = {"citizen": self.citizen, "collector": self.collector, "business": self.business,
                 "factory": self.factory, "admin": admin}
        everyone = set(users)
        matrix = {
            "/api/business/profile/": {"business", "factory"}, "/api/business/schedules/": {"business"},
            "/api/business/pickups/": everyone, "/api/business/eco-points/": {"business", "factory"},
            "/api/business/directory/": everyone, "/api/business/banners/": everyone,
            "/api/lots/": everyone, "/api/lots/items/": {"collector"}, "/api/lots/needs/": everyone,
            "/api/lots/orders/": everyone,
        }
        for url, allowed in matrix.items():
            self.as_(None)
            self.assertEqual(self.client.get(url).status_code, 401, url)
            self.as_(waiting)
            self.assertEqual(self.client.get(url).status_code, 403, f"unapproved {url}")
            for role, user in users.items():
                self.as_(user)
                self.assertEqual(self.client.get(url).status_code, 200 if role in allowed else 403, f"{role} {url}")
