from django.contrib import admin

from .models import Booking, Bus, Flight, Train


@admin.register(Bus)
class BusAdmin(admin.ModelAdmin):
    # listing the details as a table in admin
    list_display = (
        "name",
        "bus_number",
        "bus_type",
        "seat_type",
        "source",
        "destination",
        "departure_time",
        "price",
    )
    # these columns open the record, so they cannot be in list_editable
    list_display_links = ("bus_number", "seat_type")
    list_editable = ("name", "price", "source", "destination")
    list_per_page = 10
    search_fields = ("name", "bus_number", "source", "destination")
    list_filter = ("bus_type", "seat_type", "source", "destination")
    ordering = ("price", "name")


@admin.register(Train)
class TrainAdmin(admin.ModelAdmin):
    list_display = (
        "engine_number",
        "name",
        "train_type",
        "seat_type",
        "source",
        "destination",
        "departure_time",
        "price",
    )
    list_per_page = 10
    search_fields = ("name", "engine_number", "source", "destination")
    list_filter = ("train_type", "seat_type", "source", "destination")


@admin.register(Flight)
class FlightAdmin(admin.ModelAdmin):
    list_display = (
        "flight_number",
        "airline",
        "class_type",
        "source",
        "destination",
        "departure_time",
        "price",
    )
    list_per_page = 10
    search_fields = ("airline", "flight_number", "source", "destination")
    list_filter = ("class_type", "source", "destination")


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    # bring the vehicle details into the booking list
    @admin.display(description="Vehicle")
    def get_vehicle_details(self, obj):
        transport = obj.transport
        return transport.display_name if transport else "Unknown"

    @admin.display(description="Number")
    def get_vehicle_number(self, obj):
        transport = obj.transport
        return transport.vehicle_number if transport else "Unknown"

    list_display = (
        "user",
        "transport_type",
        "get_vehicle_details",
        "get_vehicle_number",
        "travel_date",
        "passengers",
        "total_price",
        "booking_date",
        "status",
    )
    list_filter = ("status", "transport_type")
    search_fields = ("user__email", "user__full_name", "status")
    readonly_fields = ("booking_date",)
