from django.test import TestCase
from django.urls import reverse

from .models import Places


class LocationTests(TestCase):
    def setUp(self):
        self.goa = Places.objects.create(
            name="Goa", country="India", latitude=15.3, longitude=74.1,
            description="Beaches",
        )
        Places.objects.create(name="Paris", country="France", latitude=48.8, longitude=2.3)

    def test_hello_is_ok(self):
        self.assertEqual(self.client.get(reverse("hello")).status_code, 200)

    def test_destinations_list_and_filter(self):
        response = self.client.get(reverse("destinations"))
        self.assertEqual(len(response.context["places"]), 2)
        response = self.client.get(reverse("destinations"), {"q": "goa"})
        self.assertEqual(len(response.context["places"]), 1)

    def test_destination_detail(self):
        response = self.client.get(reverse("destination_detail", args=[self.goa.id]))
        self.assertContains(response, "Goa")
        self.assertEqual(
            self.client.get(reverse("destination_detail", args=[9999])).status_code, 404
        )

    def test_json_details(self):
        response = self.client.get(reverse("location_details", args=[self.goa.id]))
        self.assertEqual(response.json()["name"], "Goa")
        self.assertEqual(
            self.client.get(reverse("location_details", args=[9999])).status_code, 404
        )

    def test_places_api_needs_login(self):
        self.assertIn(self.client.get("/location/api/places/").status_code, (401, 403))
