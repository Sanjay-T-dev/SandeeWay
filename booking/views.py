from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet

from account.permissions import IsStaffOrReadOnly

from .forms import BusForm, FlightForm, TrainForm
from .models import Booking, Bus, Flight, Train
from .serializers import (
    BookingSerializer,
    BusSerializer,
    FlightSerializer,
    TrainSerializer,
)

# One place that describes the three kinds of transport; the generic views
# below use it, so we do not repeat the same code for bus / train / flight.
VEHICLES = {
    "bus": {
        "model": Bus,
        "form": BusForm,
        "label": "Bus",
        "title": "Buses",
        "icon": "🚌",
        "list_url": "travel:bus_html",
    },
    "train": {
        "model": Train,
        "form": TrainForm,
        "label": "Train",
        "title": "Trains",
        "icon": "🚆",
        "list_url": "travel:train_html",
    },
    "flight": {
        "model": Flight,
        "form": FlightForm,
        "label": "Flight",
        "title": "Flights",
        "icon": "✈️",
        "list_url": "travel:flight_data_view",
    },
}

MAX_PASSENGERS = 10


def get_vehicle_config(kind):
    config = VEHICLES.get(kind)
    if config is None:
        raise Http404("Unknown transport type")
    return config


def filter_vehicles(queryset, params):
    """Apply ?source= &destination= &date= &max_price= &sort= to a queryset."""
    source = params.get("source", "").strip()
    destination = params.get("destination", "").strip()
    travel_date = params.get("date", "").strip()
    max_price = params.get("max_price", "").strip()
    sort = params.get("sort", "").strip()

    if source:
        queryset = queryset.filter(source__icontains=source)
    if destination:
        queryset = queryset.filter(destination__icontains=destination)
    if travel_date:
        parsed = parse_date(travel_date)
        if parsed:
            queryset = queryset.filter(departure_time__date=parsed)
    if max_price:
        try:
            queryset = queryset.filter(price__lte=float(max_price))
        except ValueError:
            pass  # ignore a wrong number instead of crashing

    allowed_sorts = {
        "price": "price",
        "-price": "-price",
        "departure": "departure_time",
        "-departure": "-departure_time",
    }
    return queryset.order_by(allowed_sorts.get(sort, "-id"))


# ---------------------------------------------------------------------------
# HTML pages
# ---------------------------------------------------------------------------
def vehicle_list(request, kind):
    """List (with search/filter) and, for staff, add Bus / Train / Flight."""
    config = get_vehicle_config(kind)
    form = None

    if request.user.is_staff:
        form = config["form"](request.POST or None)
        if request.method == "POST":
            if form.is_valid():
                form.save()
                messages.success(request, f"✅ {config['label']} record created.")
                return redirect(config["list_url"])
            messages.error(request, f"❌ Invalid {config['label'].lower()} data.")
    elif request.method == "POST":
        messages.error(request, "Only admin users can add records.")
        return redirect(config["list_url"])

    vehicles = filter_vehicles(config["model"].objects.all(), request.GET)
    page_obj = Paginator(vehicles, 10).get_page(request.GET.get("page"))

    # keep the filters in the pagination links
    params = request.GET.copy()
    params.pop("page", None)

    return render(
        request,
        "vehicle_list.html",
        {
            "kind": kind,
            "config": config,
            "page_obj": page_obj,
            "form": form,
            "filters": request.GET,
            "querystring": params.urlencode(),
        },
    )


def flight_html(request):
    return vehicle_list(request, "flight")


def bus_html(request):
    return vehicle_list(request, "bus")


def train_html(request):
    return vehicle_list(request, "train")


@login_required
def select_vehicle(request, kind, id):
    """Details of the chosen vehicle + the small form to book it."""
    config = get_vehicle_config(kind)
    vehicle = get_object_or_404(config["model"], id=id)
    default_date = (
        vehicle.departure_time.date() if vehicle.departure_time else date.today()
    )
    return render(
        request,
        "selected_vehicle.html",
        {
            "kind": kind,
            "config": config,
            "vehicle": vehicle,
            "default_date": max(default_date, date.today()).isoformat(),
            "today": date.today().isoformat(),
            "passenger_options": range(1, MAX_PASSENGERS + 1),
        },
    )


@login_required
@require_POST
def book_vehicle(request, kind, id):
    """Creates the booking. It is a POST, so refreshing the page cannot book twice."""
    config = get_vehicle_config(kind)
    vehicle = get_object_or_404(config["model"], id=id)

    try:
        passengers = int(request.POST.get("passengers", 1))
    except (TypeError, ValueError):
        passengers = 1
    passengers = min(max(passengers, 1), MAX_PASSENGERS)

    travel_date = parse_date(request.POST.get("travel_date", ""))
    if travel_date is None:
        travel_date = (
            vehicle.departure_time.date() if vehicle.departure_time else date.today()
        )
    if travel_date < date.today():
        messages.error(request, "Travel date cannot be in the past.")
        return redirect("travel:select_vehicle", kind=kind, id=vehicle.id)

    booking = Booking.objects.create(
        user=request.user,
        transport_type=config["label"],
        transport_id=vehicle.id,
        travel_date=travel_date,
        passengers=passengers,
        total_price=(vehicle.price or 0) * passengers,
    )
    messages.success(request, "Booking confirmed! 🎉")
    return redirect("travel:booking_confirmed", id=booking.id)


@login_required
def booking_confirmed(request, id):
    booking = get_object_or_404(Booking, id=id, user=request.user)
    return render(
        request,
        "booking_confirmed.html",
        {"booking": booking, "vehicle": booking.transport},
    )


@login_required
def booking_view(request):
    """My bookings."""
    bookings = Booking.objects.filter(user=request.user).order_by("-booking_date")
    rows = [
        {"booking": booking, "vehicle": booking.transport}
        for booking in bookings
    ]
    return render(
        request,
        "booking.html",
        {"rows": rows, "today": date.today()},
    )


@login_required
@require_POST
def cancel_booking(request, id):
    booking = get_object_or_404(Booking, id=id, user=request.user)
    if booking.is_cancelled:
        messages.info(request, "This booking is already cancelled.")
    elif booking.travel_date < date.today():
        messages.error(request, "A past trip cannot be cancelled.")
    else:
        booking.status = Booking.STATUS_CANCELLED
        booking.save(update_fields=["status"])
        messages.success(request, "Booking cancelled.")
    return redirect("travel:booking")


# ---------------------------------------------------------------------------
# JSON API (Django REST Framework)
# ---------------------------------------------------------------------------
def _update_or_delete(request, model, serializer_class, id):
    """Shared PUT / DELETE logic for the bus and train endpoints."""
    instance = get_object_or_404(model, id=id)
    if request.method == "DELETE":
        instance.delete()
        return Response({"message": "record deleted"})

    serializer = serializer_class(instance, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response({"message": "record updated", "details": serializer.data})


@api_view(["GET", "POST"])
@permission_classes([IsStaffOrReadOnly])
def busdetail(request):
    if request.method == "POST":
        serializer = BusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        instance = serializer.save()
        return Response(
            {
                "message": "record created",
                "details": {
                    "id": instance.id,
                    "name": instance.name,
                    "veh_no": instance.bus_number,
                },
            },
            status=201,
        )

    buses_list = [
        {
            "vehicle_number": record.bus_number,
            "travels_name": record.name,
            "boardingpoint": record.source,
            "destined_location": record.destination,
            "boarding_time": record.arrival_time,
        }
        for record in Bus.objects.all()
    ]
    return Response(buses_list)


@api_view(["PUT", "DELETE"])
@permission_classes([IsStaffOrReadOnly])
def bus_ud(request, id):
    """Update (PUT) or delete (DELETE) one bus."""
    return _update_or_delete(request, Bus, BusSerializer, id)


class TrainCrud(APIView):
    permission_classes = [IsStaffOrReadOnly]

    def get(self, request):
        return Response(TrainSerializer(Train.objects.all(), many=True).data)

    def post(self, request):
        serializer = TrainSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response("Train record created successfully", status=201)


@api_view(["PUT", "DELETE"])
@permission_classes([IsStaffOrReadOnly])
def Train_ud(request, id):
    """Update (PUT) or delete (DELETE) one train."""
    return _update_or_delete(request, Train, TrainSerializer, id)


def _bulk_create(request, model, serializer_class, label):
    if request.method == "POST":
        # many=True lets us send a list of records in one request
        serializer = serializer_class(data=request.data, many=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(f"Bulk creation of {label} successful", status=201)
    return Response(serializer_class(model.objects.all(), many=True).data)


@api_view(["GET", "POST"])
@permission_classes([IsStaffOrReadOnly])
def bulk_create_bus(request):
    return _bulk_create(request, Bus, BusSerializer, "buses")


@api_view(["GET", "POST"])
@permission_classes([IsStaffOrReadOnly])
def bulk_create_trains(request):
    return _bulk_create(request, Train, TrainSerializer, "trains")


class BookingViewSet(ModelViewSet):
    """Bookings of the logged-in user (staff can see everybody's)."""

    serializer_class = BookingSerializer

    def get_queryset(self):
        bookings = Booking.objects.all().order_by("-booking_date")
        if self.request.user.is_staff:
            return bookings
        return bookings.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(url_name="my_bookings", detail=False, methods=["get"])
    def my_bookings(self, request):
        """My bookings grouped by the type of transport."""
        bookings = Booking.objects.filter(user=request.user).order_by("-booking_date")
        data = self.get_serializer(bookings, many=True).data
        return Response(
            {
                "bus_bookings": [b for b in data if b["transport_type"] == "Bus"],
                "train_bookings": [b for b in data if b["transport_type"] == "Train"],
                "flight_bookings": [b for b in data if b["transport_type"] == "Flight"],
            }
        )

    @action(url_name="cancel", detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        booking = self.get_object()
        booking.status = Booking.STATUS_CANCELLED
        booking.save(update_fields=["status"])
        return Response(self.get_serializer(booking).data)


class _VehicleViewSet(ModelViewSet):
    """Base class: read for everybody logged in, write for staff only."""

    permission_classes = [IsStaffOrReadOnly]
    filter_backends = [SearchFilter, OrderingFilter]
    ordering_fields = ["price", "departure_time", "arrival_time"]

    def get_queryset(self):
        return self.queryset.order_by("-id")  # newest first

    def _classify(self, field_name):
        groups = {"AC": [], "Non Ac": []}
        for vehicle in self.filter_queryset(self.get_queryset()):
            key = getattr(vehicle, field_name) or "Unknown"
            groups.setdefault(key, []).append(self.get_serializer(vehicle).data)
        return Response(groups)


class BusViewSet(_VehicleViewSet):
    """A viewset for viewing and editing Bus instances. Try ?search=chennai"""

    queryset = Bus.objects.all()
    serializer_class = BusSerializer
    search_fields = ["name", "bus_number", "source", "destination"]

    @action(url_name="bus_classification", detail=False, methods=["get"])
    def bus_classification(self, request):
        """Buses grouped by their type (AC / Non Ac)."""
        return self._classify("bus_type")


class TrainViewSet(_VehicleViewSet):
    """A viewset for viewing and editing Train instances."""

    queryset = Train.objects.all()
    serializer_class = TrainSerializer
    search_fields = ["name", "engine_number", "source", "destination"]

    @action(url_name="train_classification", detail=False, methods=["get"])
    def train_classification(self, request):
        """Trains grouped by their type (AC / Non Ac)."""
        return self._classify("train_type")


class FlightViewSet(_VehicleViewSet):
    """A viewset for viewing and editing Flight instances."""

    queryset = Flight.objects.all()
    serializer_class = FlightSerializer
    search_fields = ["airline", "flight_number", "source", "destination"]
