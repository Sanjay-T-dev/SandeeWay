import csv
import os
import tempfile
from datetime import date, timedelta

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from account.models import User

from .models import Booking, Bus, Flight, Train

LOG_FILE = os.path.join(tempfile.mkdtemp(), "booking_details.csv")


def make_user(email="user@example.com", **extra):
    return User.objects.create_user(
        email=email, password="StrongPass#123", full_name="Test User", **extra
    )


@override_settings(BOOKING_LOG_FILE=LOG_FILE)
class BookingBaseTest(TestCase):
    def setUp(self):
        tomorrow = timezone.now() + timedelta(days=1)
        self.user = make_user("a@example.com")
        self.other = make_user("b@example.com")
        self.bus = Bus.objects.create(
            bus_number="TN01", name="Orange", bus_type="AC", seat_type="SL",
            source="Chennai", destination="Thanjavur",
            departure_time=tomorrow, arrival_time=tomorrow + timedelta(hours=8),
            price=500,
        )
        self.bus2 = Bus.objects.create(
            bus_number="TN02", name="KPN", source="Chennai", destination="Madurai",
            departure_time=tomorrow, arrival_time=tomorrow + timedelta(hours=9),
            price=900,
        )
        self.train = Train.objects.create(
            engine_number="T1", name="Pandian", source="Chennai",
            destination="Madurai", departure_time=tomorrow, price=300,
        )
        self.flight = Flight.objects.create(
            flight_number="6E1", airline="IndiGo", class_type="E", source="Chennai",
            destination="Delhi", departure_time=tomorrow, price=4000,
        )
        self.future = (date.today() + timedelta(days=3)).isoformat()


class VehicleListTests(BookingBaseTest):
    def test_lists_are_public(self):
        for name in ("travel:bus_html", "travel:train_html", "travel:flight_data_view"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_destination_filter(self):
        response = self.client.get(reverse("travel:bus_html"), {"destination": "thanj"})
        self.assertEqual([b.name for b in response.context["page_obj"]], ["Orange"])

    def test_max_price_filter_and_bad_value(self):
        response = self.client.get(reverse("travel:bus_html"), {"max_price": "600"})
        self.assertEqual([b.name for b in response.context["page_obj"]], ["Orange"])
        response = self.client.get(reverse("travel:bus_html"), {"max_price": "abc"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["page_obj"]), 2)

    def test_date_filter(self):
        day = timezone.localtime(self.bus.departure_time).date().isoformat()
        response = self.client.get(reverse("travel:bus_html"), {"date": day})
        self.assertEqual(len(response.context["page_obj"]), 2)

    def test_sort_by_price(self):
        response = self.client.get(reverse("travel:bus_html"), {"sort": "-price"})
        self.assertEqual(
            [b.name for b in response.context["page_obj"]], ["KPN", "Orange"]
        )

    def test_only_staff_can_add(self):
        data = {
            "bus_number": "NEW1", "name": "Added", "bus_type": "AC", "seat_type": "SE",
            "source": "A", "destination": "B", "price": "100",
        }
        self.client.force_login(self.user)
        self.client.post(reverse("travel:bus_html"), data)
        self.assertFalse(Bus.objects.filter(bus_number="NEW1").exists())

        staff = make_user("staff@example.com", is_staff=True)
        self.client.force_login(staff)
        self.client.post(reverse("travel:bus_html"), data)
        self.assertTrue(Bus.objects.filter(bus_number="NEW1").exists())


class BookingFlowTests(BookingBaseTest):
    def test_select_requires_login(self):
        url = reverse("travel:select_vehicle", args=["bus", self.bus.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])

    def test_unknown_kind_is_404(self):
        self.client.force_login(self.user)
        url = reverse("travel:select_vehicle", args=["boat", 1])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_book_each_kind(self):
        self.client.force_login(self.user)
        for kind, vehicle, label in (
            ("bus", self.bus, "Bus"),
            ("train", self.train, "Train"),
            ("flight", self.flight, "Flight"),  # used to crash in the old signal
        ):
            response = self.client.post(
                reverse("travel:book_vehicle", args=[kind, vehicle.id]),
                {"travel_date": self.future, "passengers": "2"},
            )
            booking = Booking.objects.get(transport_type=label)
            self.assertRedirects(
                response, reverse("travel:booking_confirmed", args=[booking.id])
            )
            self.assertEqual(booking.total_price, vehicle.price * 2)
            self.assertEqual(booking.user, self.user)

    def test_booking_is_written_to_csv_log(self):
        self.client.force_login(self.user)
        self.client.post(
            reverse("travel:book_vehicle", args=["flight", self.flight.id]),
            {"travel_date": self.future, "passengers": "1"},
        )
        with open(LOG_FILE, newline="", encoding="utf-8") as handle:
            rows = list(csv.reader(handle))
        self.assertTrue(any("IndiGo" in row for row in rows))

    def test_get_does_not_create_booking(self):
        self.client.force_login(self.user)
        response = self.client.get(
            reverse("travel:book_vehicle", args=["bus", self.bus.id])
        )
        self.assertEqual(response.status_code, 405)
        self.assertEqual(Booking.objects.count(), 0)

    def test_past_date_is_rejected(self):
        self.client.force_login(self.user)
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        self.client.post(
            reverse("travel:book_vehicle", args=["bus", self.bus.id]),
            {"travel_date": yesterday, "passengers": "1"},
        )
        self.assertEqual(Booking.objects.count(), 0)

    def test_passenger_count_is_limited(self):
        self.client.force_login(self.user)
        self.client.post(
            reverse("travel:book_vehicle", args=["bus", self.bus.id]),
            {"travel_date": self.future, "passengers": "999"},
        )
        self.assertEqual(Booking.objects.get().passengers, 10)

    def test_my_bookings_shows_only_own(self):
        Booking.objects.create(
            user=self.user, transport_type="Bus", transport_id=self.bus.id,
            travel_date=date.today() + timedelta(days=2), total_price=500,
        )
        Booking.objects.create(
            user=self.other, transport_type="Train", transport_id=self.train.id,
            travel_date=date.today() + timedelta(days=2), total_price=300,
        )
        self.client.force_login(self.user)
        response = self.client.get(reverse("travel:booking"))
        self.assertEqual(len(response.context["rows"]), 1)

    def test_cancel_own_booking_only(self):
        booking = Booking.objects.create(
            user=self.user, transport_type="Bus", transport_id=self.bus.id,
            travel_date=date.today() + timedelta(days=2), total_price=500,
        )
        url = reverse("travel:cancel_booking", args=[booking.id])

        self.client.force_login(self.other)
        self.assertEqual(self.client.post(url).status_code, 404)

        self.client.force_login(self.user)
        self.client.post(url)
        booking.refresh_from_db()
        self.assertEqual(booking.status, "cancelled")

    def test_confirmation_page_is_private(self):
        booking = Booking.objects.create(
            user=self.user, transport_type="Bus", transport_id=self.bus.id,
            travel_date=date.today() + timedelta(days=2), total_price=500,
        )
        self.client.force_login(self.other)
        url = reverse("travel:booking_confirmed", args=[booking.id])
        self.assertEqual(self.client.get(url).status_code, 404)


class ApiTests(BookingBaseTest):
    def test_booking_api_shows_only_own_bookings(self):
        mine = Booking.objects.create(
            user=self.user, transport_type="Bus", transport_id=self.bus.id,
            travel_date=date.today() + timedelta(days=2), total_price=500,
        )
        Booking.objects.create(
            user=self.other, transport_type="Bus", transport_id=self.bus.id,
            travel_date=date.today() + timedelta(days=2), total_price=500,
        )
        self.client.force_login(self.user)
        response = self.client.get("/booking/bookview/")
        self.assertEqual([b["id"] for b in response.json()], [mine.id])

    def test_booking_api_create_sets_user_and_price(self):
        self.client.force_login(self.user)
        response = self.client.post(
            "/booking/bookview/",
            {
                "transport_type": "Bus",
                "transport_id": self.bus.id,
                "travel_date": self.future,
                "passengers": 2,
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        booking = Booking.objects.get()
        self.assertEqual(booking.user, self.user)
        self.assertEqual(booking.total_price, 1000)

    def test_booking_api_rejects_unknown_vehicle(self):
        self.client.force_login(self.user)
        response = self.client.post(
            "/booking/bookview/",
            {
                "transport_type": "Bus",
                "transport_id": 99999,
                "travel_date": self.future,
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    def test_vehicle_api_is_read_only_for_normal_users(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/booking/busview/").status_code, 200)
        response = self.client.post(
            "/booking/busview/", {"bus_number": "X"}, content_type="application/json"
        )
        self.assertEqual(response.status_code, 403)

    def test_vehicle_api_search_and_classification(self):
        self.client.force_login(self.user)
        response = self.client.get("/booking/busview/", {"search": "thanjavur"})
        self.assertEqual(len(response.json()), 1)
        response = self.client.get("/booking/busview/bus_classification/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Unknown", response.json())  # bus2 has no type


class ModelAndCommandTests(BookingBaseTest):
    def test_route_and_duration(self):
        self.assertEqual(self.bus.route, "Chennai → Thanjavur")
        self.assertEqual(self.bus.duration, "8h 00m")

    def test_booking_transport_property(self):
        booking = Booking(user=self.user, transport_type="Train", transport_id=self.train.id)
        self.assertEqual(booking.transport, self.train)
        booking.transport_id = 99999
        self.assertIsNone(booking.transport)

    def test_seed_command_is_idempotent(self):
        call_command("seed_data", verbosity=0)
        counts = (Bus.objects.count(), Train.objects.count(), Flight.objects.count())
        call_command("seed_data", verbosity=0)
        self.assertEqual(
            counts, (Bus.objects.count(), Train.objects.count(), Flight.objects.count())
        )
        self.assertGreater(Flight.objects.count(), 5)
