from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db.models import Q
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
)
from rest_framework.response import Response

from account.models import User
from booking.models import Bus, Flight, Train
from location.models import Places


def home_page(request):
    """Landing page: featured destinations come from the database."""
    places = Places.objects.filter(featured=True).order_by("name")[:6]
    if not places:
        places = Places.objects.order_by("-created_at")[:6]
    return render(request, "home.html", {"places": places})


def search_view(request):
    """Search destinations and transport (bus/train/flight) by place name."""
    query = request.GET.get("q", "").strip()
    places = buses = trains = flights = []
    if query:
        places = Places.objects.filter(
            Q(name__icontains=query)
            | Q(country__icontains=query)
            | Q(description__icontains=query)
        )
        route_filter = Q(source__icontains=query) | Q(destination__icontains=query)
        buses = Bus.objects.filter(route_filter)[:10]
        trains = Train.objects.filter(route_filter)[:10]
        flights = Flight.objects.filter(route_filter)[:10]
    return render(
        request,
        "search_results.html",
        {
            "q": query,
            "places": places,
            "buses": buses,
            "trains": trains,
            "flights": flights,
            "total": (
                len(places) + len(buses) + len(trains) + len(flights) if query else 0
            ),
        },
    )


def signup_view(request):
    if request.user.is_authenticated:
        return redirect("main")

    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        phone_number = request.POST.get("phone_number", "").strip()
        full_name = request.POST.get("full_name", "").strip()
        password = request.POST.get("password", "")

        error = None
        try:
            validate_email(email)
        except ValidationError:
            error = "Please enter a valid email address."

        if error is None and User.objects.filter(email__iexact=email).exists():
            error = "This user is already existing"

        if error is None:
            try:
                validate_password(password)
            except ValidationError as exc:
                error = " ".join(exc.messages)

        if error:
            messages.error(request, error)
        else:
            user = User.objects.create_user(
                email=email,
                phone_number=phone_number,
                full_name=full_name,
                password=password,
            )
            login(request, user)  # automatically log in the user after signup
            messages.success(request, f"Welcome {user.full_name}, account created!")
            return redirect("main")

    return render(request, "signup.html")


def login_view(request):
    next_url = request.POST.get("next") or request.GET.get("next", "")

    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")

        user = authenticate(request, email=email, password=password)
        if user is not None:
            login(request, user)
            if next_url and url_has_allowed_host_and_scheme(
                next_url, allowed_hosts={request.get_host()}
            ):
                return redirect(next_url)
            return redirect("main")
        messages.error(request, "Invalid Credentials")

    return render(request, "login.html", {"next": next_url})


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("home")


@login_required
def main_page(request):
    return render(request, "main.html")


@api_view(["POST"])
@authentication_classes([])
@permission_classes([])
def token_view(request):
    """
    Returns an API token for the user.
    sample request body:
    {
        "email": "you@example.com",
        "password": "your_password"
    }
    """
    email = request.data.get("email", "")
    password = request.data.get("password")

    user = authenticate(request, email=email.strip().lower(), password=password)
    if user is not None:
        token, _created = Token.objects.get_or_create(user=user)
        return Response({"token": token.key}, status=status.HTTP_200_OK)
    return Response(
        {"error": "Invalid credentials"},
        status=status.HTTP_400_BAD_REQUEST,
    )


def contact_view(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        messages.success(
            request, f"Thanks {name or 'for reaching out'}! We will get back to you soon."
        )
        return redirect("contact_view")
    return render(request, "contact.html")
