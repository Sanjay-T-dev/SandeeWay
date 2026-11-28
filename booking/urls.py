from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    BookingViewSet,
    BusViewSet,
    FlightViewSet,
    TrainCrud,
    TrainViewSet,
    Train_ud,
    book_vehicle,
    booking_confirmed,
    booking_view,
    bulk_create_bus,
    bulk_create_trains,
    bus_html,
    bus_ud,
    busdetail,
    cancel_booking,
    flight_html,
    select_vehicle,
    train_html,
)

app_name = "travel"

# Create a router and register the viewsets with it
router = DefaultRouter()
router.register("bookview", BookingViewSet, basename="booking")
router.register("busview", BusViewSet, basename="bus")
router.register("trainview", TrainViewSet, basename="train")
router.register("flightview", FlightViewSet, basename="flight")

urlpatterns = [
    # HTML pages
    path("bus/", bus_html, name="bus_html"),
    path("train/", train_html, name="train_html"),
    path("flights/", flight_html, name="flight_data_view"),
    path("select/<str:kind>/<int:id>/", select_vehicle, name="select_vehicle"),
    path("book/<str:kind>/<int:id>/", book_vehicle, name="book_vehicle"),
    path("booking", booking_view, name="booking"),
    path("booking/<int:id>/", booking_confirmed, name="booking_confirmed"),
    path("booking/<int:id>/cancel/", cancel_booking, name="cancel_booking"),
    # JSON API
    path("bus_api", busdetail),
    path("bus_ud/<int:id>", bus_ud),
    path("Train", TrainCrud.as_view()),
    path("Train_ud/<int:id>", Train_ud),
    path("bulk_create", bulk_create_trains),
    path("bulk_create_bus", bulk_create_bus),
    path("", include(router.urls)),
]
