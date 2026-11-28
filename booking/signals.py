import csv

from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Booking


# every time a booking is created store the user and booking details in a csv file
@receiver(post_save, sender=Booking)
def csv_booking_details(sender, instance, created, **kwargs):
    if not created:
        return

    transport = instance.transport  # Bus / Train / Flight, or None
    name = ""
    if transport is not None:
        name = transport.display_name

    with open(settings.BOOKING_LOG_FILE, "a", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(
            [
                instance.user.full_name or instance.user.email,
                instance.user.email,
                instance.transport_type,
                name or "Unknown",
                instance.travel_date,
                instance.booking_date,
                instance.status,
                instance.passengers,
                instance.total_price,
                transport.source if transport else "Unknown",
                transport.destination if transport else "Unknown",
            ]
        )
