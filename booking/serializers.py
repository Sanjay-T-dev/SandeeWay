from rest_framework.serializers import (
    ModelSerializer,
    SerializerMethodField,
    ValidationError,
)

from .models import Booking, Bus, Flight, Train

TRANSPORT_MODELS = {"Bus": Bus, "Train": Train, "Flight": Flight}


class BookingSerializer(ModelSerializer):
    travel_details = SerializerMethodField()

    def get_travel_details(self, obj):
        transport = obj.transport
        if transport is None:
            return {"error": f"{obj.transport_type} not found"}
        return {
            "name": transport.display_name,
            "source": transport.source,
            "destination": transport.destination,
            "departure_time": transport.departure_time,
            "arrival_time": transport.arrival_time,
            "price": transport.price,
        }

    def validate(self, attrs):
        transport_type = attrs.get(
            "transport_type", getattr(self.instance, "transport_type", None)
        )
        transport_id = attrs.get(
            "transport_id", getattr(self.instance, "transport_id", None)
        )
        passengers = attrs.get("passengers", getattr(self.instance, "passengers", 1))

        model = TRANSPORT_MODELS.get(transport_type)
        if model is None:
            raise ValidationError({"transport_type": "Choose Bus, Train or Flight."})
        transport = model.objects.filter(id=transport_id).first()
        if transport is None:
            raise ValidationError(
                {"transport_id": f"{transport_type} with this id does not exist."}
            )
        attrs["total_price"] = (transport.price or 0) * passengers
        return attrs

    class Meta:
        model = Booking
        fields = "__all__"
        read_only_fields = ["user", "booking_date", "status", "total_price"]


class BusSerializer(ModelSerializer):
    class Meta:
        model = Bus
        fields = "__all__"


class TrainSerializer(ModelSerializer):
    class Meta:
        model = Train
        fields = "__all__"


class FlightSerializer(ModelSerializer):
    class Meta:
        model = Flight
        fields = "__all__"
