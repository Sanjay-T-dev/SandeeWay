from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from account.models import User


class RouteMixin:
    """Small helpers shared by Bus, Train and Flight (no database fields)."""

    @property
    def route(self):
        return f"{self.source or '?'} → {self.destination or '?'}"

    @property
    def duration(self):
        if (
            self.departure_time
            and self.arrival_time
            and self.arrival_time > self.departure_time
        ):
            total_minutes = int(
                (self.arrival_time - self.departure_time).total_seconds() // 60
            )
            hours, minutes = divmod(total_minutes, 60)
            return f"{hours}h {minutes:02d}m"
        return ""

    @property
    def is_available(self):
        """Bookable until it departs."""
        return self.departure_time is None or self.departure_time > timezone.now()

    def get_price_with_offer(self, discount_percentage):
        price = self.price or 0
        if 0 < discount_percentage < 100:
            return price - (price * (discount_percentage / 100))
        return price


class Bus(RouteMixin, models.Model):
    BUS_TYPE = [("AC", "airconditioned prime bus"), ("Non Ac", "normal bus")]
    SEAT_TYPE = [("SL", "sleeper"), ("SE", "seater")]

    bus_number = models.CharField(max_length=100, blank=True, null=True)
    name = models.CharField(max_length=100, blank=True, null=True)
    bus_type = models.CharField(max_length=100, choices=BUS_TYPE, blank=True, null=True)
    seat_type = models.CharField(
        max_length=100, choices=SEAT_TYPE, blank=True, null=True
    )
    source = models.CharField(max_length=100, blank=True, null=True)
    destination = models.CharField(max_length=100, blank=True, null=True)
    arrival_time = models.DateTimeField(blank=True, null=True)
    departure_time = models.DateTimeField(blank=True, null=True)
    price = models.FloatField(blank=True, null=True)

    class Meta:
        verbose_name = "Bus"

    def __str__(self):
        return self.name if self.name else "unknown bus"

    def clean(self):
        if not self.bus_number:
            raise ValidationError({"bus_number": "Bus number cannot be empty"})

    def offer_discount(self, discount_percentage):
        if 0 < discount_percentage < 100:
            self.price = self.get_price_with_offer(discount_percentage)
            self.save()
        else:
            raise ValueError("Discount percentage must be between 0 and 100")

    @classmethod
    def average_price(cls):
        """Average price of all buses in the database."""
        return cls.objects.aggregate(models.Avg("price"))["price__avg"]

    # --- generic labels used by the templates -------------------------------
    @property
    def display_name(self):
        return self.name or "Unknown bus"

    @property
    def vehicle_number(self):
        return self.bus_number or "-"

    @property
    def type_label(self):
        return self.get_bus_type_display() if self.bus_type else "-"

    @property
    def seat_label(self):
        return self.get_seat_type_display() if self.seat_type else "-"


class Train(RouteMixin, models.Model):
    Train_TYPE = [("AC", "airconditioned prime train"), ("Non Ac", "normal train")]
    SEAT_TYPE = [
        ("SL", "sleeper"),
        ("G", "general"),
        ("SC", "secondclass"),
        ("FC", "first class"),
    ]

    engine_number = models.CharField(max_length=100, blank=True, null=True)
    name = models.CharField(max_length=100, blank=True, null=True)
    train_type = models.CharField(
        max_length=100, choices=Train_TYPE, blank=True, null=True
    )
    seat_type = models.CharField(
        max_length=100, choices=SEAT_TYPE, blank=True, null=True
    )
    source = models.CharField(max_length=100, blank=True, null=True)
    destination = models.CharField(max_length=100, blank=True, null=True)
    arrival_time = models.DateTimeField(blank=True, null=True)
    departure_time = models.DateTimeField(blank=True, null=True)
    price = models.FloatField(blank=True, null=True)

    def __str__(self):
        return self.name or "unknown train"

    @property
    def display_name(self):
        return self.name or "Unknown train"

    @property
    def vehicle_number(self):
        return self.engine_number or "-"

    @property
    def type_label(self):
        return self.get_train_type_display() if self.train_type else "-"

    @property
    def seat_label(self):
        return self.get_seat_type_display() if self.seat_type else "-"


class Flight(RouteMixin, models.Model):
    CLASS_TYPE = [("E", "economic"), ("B", "business")]

    flight_number = models.CharField(max_length=100, blank=True, null=True)
    airline = models.CharField(max_length=100, blank=True, null=True)
    class_type = models.CharField(
        max_length=100, choices=CLASS_TYPE, blank=True, null=True
    )
    source = models.CharField(max_length=100, blank=True, null=True)
    destination = models.CharField(max_length=100, blank=True, null=True)
    arrival_time = models.DateTimeField(blank=True, null=True)
    departure_time = models.DateTimeField(blank=True, null=True)
    price = models.FloatField(blank=True, null=True)

    def __str__(self):
        return self.airline or "unknown flight"

    @property
    def display_name(self):
        return self.airline or "Unknown airline"

    @property
    def vehicle_number(self):
        return self.flight_number or "-"

    @property
    def type_label(self):
        return "Flight"

    @property
    def seat_label(self):
        return self.get_class_type_display() if self.class_type else "-"


class Booking(models.Model):
    TRANSPORT_CHOICES = [
        ("Bus", "Bus"),
        ("Train", "Train"),
        ("Flight", "Flight"),
    ]
    STATUS_CONFIRMED = "confirmed"
    STATUS_CANCELLED = "cancelled"

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    transport_type = models.CharField(
        max_length=10, choices=TRANSPORT_CHOICES, blank=True, null=True
    )
    transport_id = models.PositiveBigIntegerField()  # will store ID of Bus/Flight/Train
    travel_date = models.DateField()
    booking_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=50, default="confirmed")
    passengers = models.PositiveSmallIntegerField(default=1)
    total_price = models.FloatField(default=0)

    def __str__(self):
        return f"{self.user} - {self.transport_type} #{self.transport_id}"

    @property
    def transport(self):
        """The Bus / Train / Flight object this booking points to (or None)."""
        model = {"Bus": Bus, "Train": Train, "Flight": Flight}.get(self.transport_type)
        if model is None:
            return None
        return model.objects.filter(id=self.transport_id).first()

    @property
    def is_cancelled(self):
        return self.status == self.STATUS_CANCELLED

    def clean(self):
        if self.transport_type and self.transport is None:
            raise ValidationError(
                f"{self.transport_type} with id {self.transport_id} does not exist."
            )
