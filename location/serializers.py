from rest_framework.serializers import ModelSerializer

from .models import Places


class LocationSerializer(ModelSerializer):
    class Meta:
        model = Places
        fields = "__all__"
