"""
Sprint 3 API tests: scheduled and bulky pickups, Eco Points, green label,
visibility, lots, factory needs, orders and traceability — normal flows and attacks.
"""
from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework.test import APITestCase

from business.models import BusinessPickup, BusinessProfile, EcoPointTransaction, PickupSchedule
from business.services import credit_eco_points, generate_scheduled_pickups, get_eco_balance, green_label
from lots.models import Lot
from notifications.models import Notification
from pickups.services import validate_collection
from users.models import User
from waste.models import Declaration, Material


class Sprint3Base(APITestCase):
    def setUp(self):
        mk = User.objects.create_user
        self.citizen = mk("amira", password="pass1234!", role="citizen")
        self.collector = mk("sami", password="pass1234!", role="collector", is_approved=True)
        self.collector2 = mk("hedi", password="pass1234!", role="collector", is_approved=True)
        self.business = mk("cafe_jasmin", password="pass1234!", role="business", is_approved=True)
        self.factory = mk("plastitex", password="pass1234!", role="factory", is_approved=True)
        self.factory2 = mk("sfax_metal", password="pass1234!", role="factory", is_approved=True)
        self.plastic = Material.objects.create(name="Plastic", unit="kg", coins_per_unit=Decimal("2"),
                                               eco_points_per_unit=Decimal("1"))
        self.oil = Material.objects.create(name="Used Oil", unit="litre", coins_per_unit=Decimal("10"),
                                           eco_points_per_unit=Decimal("2"))
        self.today = timezone.localdate()

    def as_(self, user):
        self.client.force_authenticate(user)

    def schedule(self, weekday=None):
        self.as_(self.business)
        r = self.client.post("/api/business/schedules/", {
            "materials": [self.plastic.pk, self.oil.pk],
            "weekday": self.today.weekday() if weekday is None else weekday,
            "time_slot": "Morning", "address": "Avenue Habib Bourguiba, Tunis",
            "latitude": 36.80, "longitude": 10.18,
        }, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        return r.data["id"]

    def accepted_pickup(self):
        self.schedule()
        pickup = BusinessPickup.objects.get(business=self.business)
        self.as_(self.collector)
        self.assertEqual(self.client.post(f"/api/business/pickups/{pickup.pk}/accept/").status_code, 200)
        return pickup

    def completed_pickup(self, plastic="100", oil="20"):
        pickup = self.accepted_pickup()
        r = self.client.post(f"/api/business/pickups/{pickup.pk}/complete/", {"items": [
            {"material": self.plastic.pk, "quantity": plastic},
            {"material": self.oil.pk, "quantity": oil},
        ]}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        return pickup

    def citizen_collection(self, qty=50, collector=None):
        d = Declaration.objects.create(user=self.citizen, material=self.plastic, quantity=qty)
        return validate_collection(collector or self.collector, self.citizen,
                                   [{"declaration": d.pk, "verified_quantity": Decimal(qty)}])


class BusinessPickupTests(Sprint3Base):
    def test_schedule_creates_the_pickup_of_the_week_once(self):
        self.schedule()
        self.assertEqual(BusinessPickup.objects.filter(business=self.business).count(), 1)
        p = BusinessPickup.objects.get(business=self.business)
        self.assertEqual(p.date, self.today)
        self.assertEqual(generate_scheduled_pickups(), 0)  # running it again creates nothing
        self.assertEqual(generate_scheduled_pickups(today=self.today + timedelta(days=7)), 1)

    def test_stopping_a_schedule_cancels_its_open_pickups(self):
        sid = self.schedule()
        r = self.client.patch(f"/api/business/schedules/{sid}/", {"is_active": False}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(BusinessPickup.objects.get(schedule_id=sid).status, "cancelled")

    def test_collector_accepts_and_completes_pickup_business_earns_eco_points(self):
        pickup = self.accepted_pickup()
        self.as_(self.collector2)  # a second collector can't take it
        self.assertEqual(self.client.post(f"/api/business/pickups/{pickup.pk}/accept/").status_code, 400)
        self.as_(self.collector)
        r = self.client.post(f"/api/business/pickups/{pickup.pk}/complete/", {"items": [
            {"material": self.plastic.pk, "quantity": "100"}, {"material": self.oil.pk, "quantity": "20"},
        ]}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(Decimal(r.data["eco_points"]), Decimal("140"))  # 100 x 1 + 20 x 2
        self.assertEqual(get_eco_balance(self.business), Decimal("140"))
        self.assertTrue(Notification.objects.filter(user=self.business, kind="eco_points").exists())
        # completing twice is refused
        r = self.client.post(f"/api/business/pickups/{pickup.pk}/complete/", {"items": [
            {"material": self.plastic.pk, "quantity": "1"}]}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(EcoPointTransaction.objects.filter(user=self.business).count(), 1)

    def test_only_the_accepting_collector_can_complete(self):
        pickup = self.accepted_pickup()
        items = {"items": [{"material": self.plastic.pk, "quantity": "5"}]}
        self.as_(self.collector2)
        self.assertEqual(self.client.post(f"/api/business/pickups/{pickup.pk}/complete/", items,
                                          format="json").status_code, 403)
        self.as_(self.business)
        self.assertEqual(self.client.post(f"/api/business/pickups/{pickup.pk}/complete/", items,
                                          format="json").status_code, 403)

    def test_completion_needs_a_real_quantity(self):
        pickup = self.accepted_pickup()
        r = self.client.post(f"/api/business/pickups/{pickup.pk}/complete/", {"items": [
            {"material": self.plastic.pk, "quantity": "0"}]}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(get_eco_balance(self.business), 0)

    def test_bulky_pickup_request(self):
        tomorrow = (self.today + timedelta(days=1)).isoformat()
        self.as_(self.business)
        r = self.client.post("/api/business/pickups/bulky/", {
            "date": tomorrow, "address": "Lac 2", "description": "Old espresso machine and 4 chairs",
            "item_count": 5}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["kind"], "bulky")
        r = self.client.post("/api/business/pickups/bulky/", {
            "date": (self.today - timedelta(days=1)).isoformat(), "address": "x", "description": "x"}, format="json")
        self.assertEqual(r.status_code, 400)  # past date
        r = self.client.post("/api/business/pickups/bulky/", {"date": tomorrow, "address": "x"}, format="json")
        self.assertEqual(r.status_code, 400)  # nothing described
        self.as_(self.citizen)
        r = self.client.post("/api/business/pickups/bulky/", {
            "date": tomorrow, "address": "x", "description": "sofa"}, format="json")
        self.assertEqual(r.status_code, 403)
        # collectors see the bulky request
        self.as_(self.collector)
        kinds = [p["kind"] for p in self.client.get("/api/business/pickups/?kind=bulky").data]
        self.assertEqual(kinds, ["bulky"])


class EcoPointsTests(Sprint3Base):
    def test_green_label_needs_volume_and_regularity(self):
        self.assertIsNone(green_label(self.business)["level"])
        credit_eco_points(self.business, Decimal("120"), "adjustment", "test")
        self.assertEqual(green_label(self.business)["level"], "bronze")
        credit_eco_points(self.business, Decimal("500"), "adjustment", "test")
        label = green_label(self.business)
        self.assertEqual(label["level"], "bronze")  # enough points, but no regular pickups yet
        self.assertEqual(label["next"]["missing_activity"], 4)
        now = timezone.now()
        for i in range(4):
            BusinessPickup.objects.create(business=self.business, date=self.today, address="x",
                                          status="completed", completed_at=now)
        self.assertEqual(green_label(self.business)["level"], "silver")

    def test_buy_visibility_spends_points_and_features_the_business(self):
        BusinessProfile.objects.create(user=self.business, display_name="Café Jasmin")
        credit_eco_points(self.business, Decimal("250"), "adjustment", "test")
        self.as_(self.business)
        r = self.client.post("/api/business/visibility/", {"kind": "featured"}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(get_eco_balance(self.business), Decimal("50"))
        r = self.client.post("/api/business/visibility/", {"kind": "banner", "message": "Hi"}, format="json")
        self.assertEqual(r.status_code, 400)  # not enough points
        self.assertEqual(get_eco_balance(self.business), Decimal("50"))
        self.as_(self.citizen)
        directory = self.client.get("/api/business/directory/").data
        self.assertEqual(directory[0]["name"], "Café Jasmin")
        self.assertTrue(directory[0]["featured"])
        self.assertEqual(directory[0]["label"], "bronze")  # spending doesn't lower the label

    def test_notification_visibility_reaches_citizens_and_needs_a_message(self):
        credit_eco_points(self.business, Decimal("1000"), "adjustment", "test")
        self.as_(self.business)
        r = self.client.post("/api/business/visibility/", {"kind": "notification"}, format="json")
        self.assertEqual(r.status_code, 400)
        r = self.client.post("/api/business/visibility/", {"kind": "notification",
                                                           "message": "-10% all week"}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertTrue(Notification.objects.filter(user=self.citizen, message__contains="-10% all week").exists())
        self.as_(self.factory)  # only businesses buy visibility
        r = self.client.post("/api/business/visibility/", {"kind": "featured"}, format="json")
        self.assertEqual(r.status_code, 403)


class LotsAndOrdersTests(Sprint3Base):
    def make_lot(self):
        collection = self.citizen_collection(50)
        self.completed_pickup(plastic="100", oil="20")
        self.as_(self.collector)
        groups = {g["material_name"]: g for g in self.client.get("/api/lots/items/").data}
        self.assertEqual(Decimal(groups["Plastic"]["total"]), Decimal("150"))
        plastic = groups["Plastic"]["items"]
        r = self.client.post("/api/lots/", {
            "material": self.plastic.pk,
            "collection_items": [i["id"] for i in plastic if i["type"] == "collection"],
            "business_items": [i["id"] for i in plastic if i["type"] == "business"],
            "price_per_unit": "0.800", "region": "Tunis",
        }, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        return r.data, collection

    def test_collector_groups_items_into_a_lot(self):
        lot, _ = self.make_lot()
        self.assertEqual(Decimal(lot["quantity"]), Decimal("150"))
        self.assertEqual(Decimal(lot["total_price"]), Decimal("120.000"))
        groups = {g["material_name"] for g in self.client.get("/api/lots/items/").data}
        self.assertEqual(groups, {"Used Oil"})  # the plastic items are used now

    def test_lot_refuses_foreign_mixed_or_reused_items(self):
        mine = self.citizen_collection(10).items.first()
        theirs = self.citizen_collection(10, collector=self.collector2).items.first()
        self.completed_pickup()
        oil_item = BusinessPickup.objects.get(business=self.business).items.get(material=self.oil)
        self.as_(self.collector)
        base = {"material": self.plastic.pk, "price_per_unit": "1", "region": "Tunis"}
        r = self.client.post("/api/lots/", {**base, "collection_items": [theirs.pk]}, format="json")
        self.assertEqual(r.status_code, 400)  # another collector's item
        r = self.client.post("/api/lots/", {**base, "collection_items": [mine.pk],
                                            "business_items": [oil_item.pk]}, format="json")
        self.assertEqual(r.status_code, 400)  # two materials
        self.assertEqual(self.client.post("/api/lots/", {**base, "collection_items": [mine.pk]},
                                          format="json").status_code, 201)
        r = self.client.post("/api/lots/", {**base, "collection_items": [mine.pk]}, format="json")
        self.assertEqual(r.status_code, 400)  # already in a lot
        self.as_(self.citizen)
        self.assertEqual(self.client.post("/api/lots/", {**base, "collection_items": [mine.pk]},
                                          format="json").status_code, 403)

    def test_factory_need_is_notified_of_new_lots(self):
        self.as_(self.factory)
        r = self.client.post("/api/lots/needs/", {"material": self.plastic.pk, "quantity_per_month": "2000",
                                                 "region": "Tunis", "note": "PET for textile fibre"}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.as_(self.collector)
        self.assertEqual(len(self.client.get("/api/lots/needs/").data), 1)
        self.assertEqual(self.client.post("/api/lots/needs/", {"material": self.plastic.pk,
                         "quantity_per_month": "1", "region": "x"}, format="json").status_code, 403)
        self.make_lot()
        self.assertTrue(Notification.objects.filter(user=self.factory, kind="lot").exists())
        self.assertFalse(Notification.objects.filter(user=self.factory2, kind="lot").exists())

    def test_factory_orders_lot_once_delivery_gives_eco_points_and_traceability(self):
        lot, collection = self.make_lot()
        self.as_(self.factory)
        self.assertEqual([l["code"] for l in self.client.get("/api/lots/?material=%d" % self.plastic.pk).data],
                         [lot["code"]])
        r = self.client.post("/api/lots/orders/", {"lot_id": lot["id"]}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        order_id = r.data["id"]
        self.as_(self.factory2)
        self.assertEqual(self.client.post("/api/lots/orders/", {"lot_id": lot["id"]},
                                          format="json").status_code, 400)
        self.assertEqual(self.client.get(f"/api/lots/orders/{order_id}/").status_code, 403)
        self.as_(self.collector2)
        self.assertEqual(self.client.post(f"/api/lots/orders/{order_id}/deliver/").status_code, 403)
        self.as_(self.collector)
        r = self.client.post(f"/api/lots/orders/{order_id}/deliver/")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(Lot.objects.get(pk=lot["id"]).status, "delivered")
        self.assertEqual(get_eco_balance(self.factory), Decimal("150"))
        self.as_(self.factory)
        detail = self.client.get(f"/api/lots/orders/{order_id}/").data
        sources = [row["source"] for row in detail["traceability"]]
        self.assertIn("Citizen collection", sources)
        self.assertTrue(any("cafe_jasmin" in row["reference"] for row in detail["traceability"]))
        self.assertNotIn("amira", str(detail))  # citizens stay anonymous

    def test_cancelled_order_puts_the_lot_back(self):
        lot, _ = self.make_lot()
        self.as_(self.factory)
        order_id = self.client.post("/api/lots/orders/", {"lot_id": lot["id"]}, format="json").data["id"]
        self.assertEqual(self.client.post(f"/api/lots/orders/{order_id}/cancel/").status_code, 200)
        self.assertEqual(Lot.objects.get(pk=lot["id"]).status, "available")
        self.as_(self.factory2)
        self.assertEqual(self.client.post("/api/lots/orders/", {"lot_id": lot["id"]},
                                          format="json").status_code, 201)
