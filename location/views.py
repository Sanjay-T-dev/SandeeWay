import mimetypes

from django.db.models import Q
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from rest_framework.viewsets import ModelViewSet

from account.permissions import IsStaffOrReadOnly

from .models import PlaceImage, Places
from .serializers import LocationSerializer


def hello(request):
    return HttpResponse("Hello, world! This is the location app.")


def location_details(request, pk):
    """JSON details of one place."""
    try:
        place = Places.objects.get(pk=pk)
    except Places.DoesNotExist:
        return JsonResponse({"error": "Location not found"}, status=404)

    data = {
        "name": place.name,
        "country": place.country,
        "description": place.description,
        "latitude": place.latitude,
        "longitude": place.longitude,
        "images": [image.image.url for image in place.images.all()],
    }
    return JsonResponse(data)


def download_image(request, image_id):
    image = get_object_or_404(PlaceImage, id=image_id)
    try:
        file_handle = image.image.open("rb")
    except (FileNotFoundError, ValueError):
        raise Http404("Image file not found")
    content_type = mimetypes.guess_type(image.image.name)[0] or "image/jpeg"
    return FileResponse(file_handle, content_type=content_type)


def destinations(request):
    """All destinations, with an optional ?q= search."""
    query = request.GET.get("q", "").strip()
    places = Places.objects.all().order_by("name")
    if query:
        places = places.filter(
            Q(name__icontains=query)
            | Q(country__icontains=query)
            | Q(description__icontains=query)
        )
    return render(request, "destinations.html", {"places": places, "q": query})


def destination_detail(request, pk):
    place = get_object_or_404(Places, pk=pk)
    return render(
        request,
        "destination_detail.html",
        {"place": place, "images": place.images.all()},
    )


class PlacesViewSet(ModelViewSet):
    queryset = Places.objects.all().order_by("name")
    serializer_class = LocationSerializer
    permission_classes = [IsStaffOrReadOnly]
