from django.test import TestCase
from django.urls import reverse

from account.models import User
from booking.models import Bus
from location.models import Places


def make_user(email="user@example.com", password="StrongPass#123", **extra):
    return User.objects.create_user(
        email=email, password=password, full_name="Test User", **extra
    )


class AuthTests(TestCase):
    def test_signup_creates_user_and_logs_in(self):
        response = self.client.post(
            reverse("signup"),
            {
                "full_name": "Asha",
                "phone_number": "9876543210",
                "email": "Asha@Example.com",
                "password": "StrongPass#123",
            },
        )
        self.assertRedirects(response, reverse("main"))
        self.assertTrue(User.objects.filter(email="asha@example.com").exists())

    def test_signup_rejects_weak_password(self):
        response = self.client.post(
            reverse("signup"),
            {
                "full_name": "Asha",
                "phone_number": "1",
                "email": "asha@example.com",
                "password": "123",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email="asha@example.com").exists())

    def test_signup_rejects_duplicate_email(self):
        make_user("dup@example.com")
        self.client.post(
            reverse("signup"),
            {
                "full_name": "Other",
                "phone_number": "1",
                "email": "dup@example.com",
                "password": "StrongPass#123",
            },
        )
        self.assertEqual(User.objects.filter(email="dup@example.com").count(), 1)

    def test_login_redirects_to_next(self):
        make_user("log@example.com")
        response = self.client.post(
            reverse("login"),
            {
                "email": "log@example.com",
                "password": "StrongPass#123",
                "next": reverse("travel:booking"),
            },
        )
        self.assertRedirects(response, reverse("travel:booking"))

    def test_login_wrong_password(self):
        make_user("log@example.com")
        response = self.client.post(
            reverse("login"), {"email": "log@example.com", "password": "nope"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Invalid Credentials")

    def test_main_requires_login(self):
        response = self.client.get(reverse("main"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])

    def test_logout_needs_post(self):
        make_user("out@example.com")
        self.client.login(email="out@example.com", password="StrongPass#123")
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("home"))

    def test_token_view(self):
        make_user("tok@example.com")
        good = self.client.post(
            reverse("token_view"),
            {"email": "tok@example.com", "password": "StrongPass#123"},
            content_type="application/json",
        )
        self.assertEqual(good.status_code, 200)
        self.assertIn("token", good.json())
        bad = self.client.post(
            reverse("token_view"),
            {"email": "tok@example.com", "password": "wrong"},
            content_type="application/json",
        )
        self.assertEqual(bad.status_code, 400)


class HomeAndSearchTests(TestCase):
    def setUp(self):
        Places.objects.create(
            name="Paris", country="France", latitude=1, longitude=2, featured=True,
            description="City of lights",
        )
        Places.objects.create(name="Hidden", latitude=1, longitude=2)
        Bus.objects.create(
            bus_number="B1", name="Orange", source="Chennai", destination="Paris Nagar",
            price=100,
        )

    def test_home_shows_featured_places_from_database(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Paris")
        self.assertNotContains(response, "Hidden")

    def test_search_finds_places_and_routes(self):
        response = self.client.get(reverse("search"), {"q": "paris"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total"], 2)  # 1 place + 1 bus

    def test_search_without_query(self):
        response = self.client.get(reverse("search"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total"], 0)

    def test_contact_page(self):
        self.assertEqual(self.client.get(reverse("contact_view")).status_code, 200)
        response = self.client.post(
            reverse("contact_view"), {"name": "Ravi"}, follow=True
        )
        self.assertContains(response, "Thanks Ravi")
