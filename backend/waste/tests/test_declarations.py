"""Sprint 1: materials and declarations."""
from rest_framework.test import APITestCase

from users.models import User
from waste.models import Declaration, Material


class DeclarationTests(APITestCase):
    def setUp(self):
        self.amira = User.objects.create_user("amira", password="x")
        self.karim = User.objects.create_user("karim", password="x")
        self.sami = User.objects.create_user("sami", password="x", role="collector", is_approved=True)
        self.plastic = Material.objects.create(name="Plastic", unit="unit", coins_per_unit=5)

    def declare(self, who, **data):
        self.client.force_authenticate(who)
        return self.client.post("/api/waste/declarations/", {"material": self.plastic.pk, "quantity": "3", **data})

    def test_materials_are_public(self):
        self.assertEqual(self.client.get("/api/waste/materials/").status_code, 200)

    def test_owner_and_status_are_set_by_the_server(self):
        response = self.declare(self.amira, user=self.karim.pk, status="verified")
        self.assertEqual(response.status_code, 201)
        declaration = Declaration.objects.get()
        self.assertEqual((declaration.user, declaration.status), (self.amira, "pending"))

    def test_quantity_must_be_positive(self):
        for quantity in ("0", "-2"):
            self.assertIn("quantity", self.declare(self.amira, quantity=quantity).data)

    def test_a_collector_cannot_declare(self):
        self.assertEqual(self.declare(self.sami).status_code, 403)

    def test_everyone_sees_only_their_own_with_the_same_number_of_queries(self):
        for _ in range(5):
            self.declare(self.amira)
        self.declare(self.karim)
        self.client.force_authenticate(self.amira)
        with self.assertNumQueries(1):
            rows = self.client.get("/api/waste/declarations/").data
        self.assertEqual(len(rows), 5)
