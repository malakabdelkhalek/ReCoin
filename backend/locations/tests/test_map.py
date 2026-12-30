"""Sprint 1: drop-off points on the map."""
from django.contrib.gis.geos import Point
from rest_framework.test import APITestCase

from locations.models import DropOffPoint
from users.models import User


class MapTests(APITestCase):
    def setUp(self):
        DropOffPoint.objects.create(name="Lafayette", location=Point(10.18, 36.81, srid=4326))
        DropOffPoint.objects.create(name="Closed", location=Point(10.2, 36.8, srid=4326), is_active=False)

    def test_login_is_required(self):
        self.assertEqual(self.client.get("/api/locations/dropoff-points/").status_code, 401)

    def test_active_points_with_latitude_and_longitude(self):
        self.client.force_authenticate(User.objects.create_user("amira", password="x"))
        rows = self.client.get("/api/locations/dropoff-points/").data
        self.assertEqual([r["name"] for r in rows], ["Lafayette"])
        self.assertEqual((rows[0]["latitude"], rows[0]["longitude"]), (36.81, 10.18))  # PostGIS stores x = longitude
