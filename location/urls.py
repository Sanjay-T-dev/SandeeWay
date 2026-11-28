from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    PlacesViewSet,
    destination_detail,
    destinations,
    download_image,
    hello,
    location_details,
)

router = DefaultRouter()
router.register(r"places", PlacesViewSet, basename="places")


urlpatterns = [
    path("", hello, name="hello"),
    path("destinations/", destinations, name="destinations"),
    path("destinations/<int:pk>/", destination_detail, name="destination_detail"),
    path("place/<int:pk>/", location_details, name="location_details"),
    path("download_image/<int:image_id>/", download_image, name="download_image"),
    path("api/", include(router.urls)),
]
