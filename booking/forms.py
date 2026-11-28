from django import forms
from django.forms import ModelForm

from .models import Bus, Flight, Train


class _VehicleForm(ModelForm):
    """Shared validation for Bus / Train / Flight forms."""

    departure_time = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}), required=False
    )
    arrival_time = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}), required=False
    )

    def clean_price(self):
        price = self.cleaned_data.get("price")
        if price is not None and price < 0:
            raise forms.ValidationError("Price cannot be negative.")
        return price

    def clean(self):
        cleaned = super().clean()
        departure = cleaned.get("departure_time")
        arrival = cleaned.get("arrival_time")
        if departure and arrival and arrival <= departure:
            self.add_error("arrival_time", "Arrival must be after departure.")
        return cleaned


class FlightForm(_VehicleForm):
    class Meta:
        model = Flight
        fields = "__all__"


class BusForm(_VehicleForm):
    class Meta:
        model = Bus
        fields = "__all__"


class TrainForm(_VehicleForm):
    class Meta:
        model = Train
        fields = "__all__"
