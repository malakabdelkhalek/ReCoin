from django.contrib.gis.geos import Point
from django.utils import timezone
from rest_framework import serializers

from waste.models import Declaration
from waste.serializers import DeclarationSerializer
from .models import Collection, CollectionItem, PickupRequest


class PickupRequestSerializer(serializers.ModelSerializer):
    citizen_name = serializers.CharField(source="citizen.username", read_only=True)
    citizen_phone = serializers.SerializerMethodField()
    collector_name = serializers.CharField(source="collector.username", read_only=True, default=None)
    declaration_details = DeclarationSerializer(source="declarations", many=True, read_only=True)
    declarations = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Declaration.objects.all(), write_only=True
    )
    latitude = serializers.FloatField(
        write_only=True, required=False, allow_null=True, min_value=-90, max_value=90)
    longitude = serializers.FloatField(
        write_only=True, required=False, allow_null=True, min_value=-180, max_value=180)
    lat = serializers.SerializerMethodField()
    lng = serializers.SerializerMethodField()

    class Meta:
        model = PickupRequest
        fields = [
            "id", "citizen_name", "citizen_phone", "collector_name", "declarations",
            "declaration_details", "address", "latitude", "longitude", "lat", "lng",
            "preferred_date", "time_slot", "note", "status",
            "created_at", "accepted_at", "completed_at",
        ]
        read_only_fields = ["id", "status", "created_at", "accepted_at", "completed_at"]

    def get_citizen_phone(self, obj):
        """The phone number is only shared with the collector who accepted the pickup."""
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if user and (user.pk in (obj.citizen_id, obj.collector_id) or user.role == "admin"):
            return obj.citizen.phone
        return ""

    def validate(self, attrs):
        if (attrs.get("latitude") is None) != (attrs.get("longitude") is None):
            raise serializers.ValidationError({"location": "Send both latitude and longitude, or neither."})
        return attrs

    def get_lat(self, obj):
        return obj.location.y if obj.location else None

    def get_lng(self, obj):
        return obj.location.x if obj.location else None

    def validate_preferred_date(self, value):
        if value < timezone.localdate():
            raise serializers.ValidationError("The date can't be in the past.")
        return value

    def validate_declarations(self, value):
        user = self.context["request"].user
        if not value:
            raise serializers.ValidationError("Choose at least one declaration.")
        for d in value:
            if d.user_id != user.pk or d.status != Declaration.Status.PENDING:
                raise serializers.ValidationError(f"Declaration {d.pk} is not one of your pending declarations.")
            if d.pickup_requests.filter(status__in=["pending", "accepted"]).exists():
                raise serializers.ValidationError(f"Declaration {d.pk} is already in an open pickup request.")
        return value

    def create(self, validated_data):
        lat = validated_data.pop("latitude", None)
        lng = validated_data.pop("longitude", None)
        if lat is not None and lng is not None:
            validated_data["location"] = Point(lng, lat, srid=4326)
        validated_data["citizen"] = self.context["request"].user
        return super().create(validated_data)


class CollectionItemSerializer(serializers.ModelSerializer):
    material_name = serializers.CharField(source="declaration.material.name", read_only=True)
    unit = serializers.CharField(source="declaration.material.unit", read_only=True)

    class Meta:
        model = CollectionItem
        fields = ["declaration", "material_name", "unit", "declared_quantity", "verified_quantity", "coins"]


class CollectionSerializer(serializers.ModelSerializer):
    citizen_name = serializers.CharField(source="citizen.username", read_only=True)
    collector_name = serializers.CharField(source="collector.username", read_only=True)
    dropoff_point_name = serializers.CharField(source="dropoff_point.name", read_only=True, default=None)
    items = CollectionItemSerializer(many=True, read_only=True)

    class Meta:
        model = Collection
        fields = [
            "id", "citizen_name", "collector_name", "pickup", "dropoff_point",
            "dropoff_point_name", "total_coins", "items", "created_at",
        ]


class ValidateItemSerializer(serializers.Serializer):
    declaration = serializers.IntegerField()
    verified_quantity = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=0)


class ValidateCollectionSerializer(serializers.Serializer):
    qr_code = serializers.CharField()
    pickup = serializers.IntegerField(required=False, allow_null=True)
    dropoff_point = serializers.IntegerField(required=False, allow_null=True)
    items = ValidateItemSerializer(many=True)
