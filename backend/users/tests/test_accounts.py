"""Sprint 1: accounts, roles and approval."""
from django.contrib.admin.sites import site
from django.core.cache import cache
from rest_framework.test import APITestCase

from notifications.models import Notification
from users.admin import CustomUserAdmin
from users.models import User

PASSWORD = "Bright-Street-26"


class AccountTests(APITestCase):
    def setUp(self):
        cache.clear()  # the login limit is counted in the cache
        self.admin = User.objects.create_superuser("root", "root@recoin.tn", PASSWORD)

    def register(self, **changes):
        data = {"username": "amira", "email": "amira@mail.tn", "password": PASSWORD, "role": "citizen", **changes}
        return self.client.post("/api/users/register/", data)

    def test_citizen_is_approved_at_once_and_password_is_hashed(self):
        response = self.register()
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("password", response.data)
        user = User.objects.get(username="amira")
        self.assertTrue(user.is_approved)
        self.assertNotEqual(user.password, PASSWORD)
        self.assertTrue(user.check_password(PASSWORD))

    def test_partner_waits_for_approval(self):
        self.register(username="cafe", email="cafe@mail.tn", role="business")
        cafe = User.objects.get(username="cafe")
        self.assertFalse(cafe.is_approved)
        self.client.force_authenticate(cafe)
        self.assertEqual(self.client.get("/api/rewards/business/offers/").status_code, 403)

    def test_nobody_can_register_as_admin(self):
        self.assertEqual(self.register(role="admin").status_code, 400)

    def test_email_is_unique_whatever_the_case(self):
        self.register()
        self.assertIn("email", self.register(username="other", email="AMIRA@mail.tn").data)

    def test_password_too_close_to_the_username_is_refused(self):
        response = self.register(username="recyclingqueen", password="recyclingqueen1")
        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.data)

    def test_login_gives_tokens_and_is_limited(self):
        self.register()
        good = {"username": "amira", "password": PASSWORD}
        self.assertIn("access", self.client.post("/api/users/login/", good).data)
        codes = [self.client.post("/api/users/login/", {**good, "password": "wrong"}).status_code for _ in range(30)]
        self.assertEqual(codes[0], 401)
        self.assertEqual(codes[-1], 429)

    def test_profile_cannot_change_role_or_approval(self):
        self.register()
        user = User.objects.get(username="amira")
        self.client.force_authenticate(user)
        self.client.patch("/api/users/profile/", {"role": "admin", "is_approved": False, "phone": "22 111 222"})
        user.refresh_from_db()
        self.assertEqual((user.role, user.is_approved, user.phone), ("citizen", True, "22 111 222"))

    def test_only_an_admin_approves_and_the_person_is_told(self):
        self.register(username="cafe", email="cafe@mail.tn", role="business")
        cafe = User.objects.get(username="cafe")
        url = f"/api/users/admin/approve/{cafe.pk}/"
        self.assertEqual(self.client.post(url).status_code, 401)
        self.client.force_authenticate(cafe)
        self.assertEqual(self.client.post(url).status_code, 403)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.post(url).status_code, 200)
        self.assertEqual(self.client.post(url).status_code, 404)  # already approved
        self.assertEqual(Notification.objects.filter(user=cafe).count(), 1)

    def test_approving_from_the_django_admin_also_tells_the_person(self):
        self.register(username="cafe", email="cafe@mail.tn", role="business")
        CustomUserAdmin(User, site).approve_users(None, User.objects.filter(username="cafe"))
        cafe = User.objects.get(username="cafe")
        self.assertTrue(cafe.is_approved)
        self.assertEqual(Notification.objects.filter(user=cafe).count(), 1)
