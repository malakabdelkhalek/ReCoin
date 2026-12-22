from django.contrib.gis.geos import Point
from django.utils import timezone
from rest_framework import serializers

from waste.models import Material
from .models import (
    BusinessPickup, BusinessPickupItem, BusinessProfile, EcoPointTransaction, PickupSchedule,
    VisibilityPurchase,
)


class LocationMixin(serializers.Serializer):
    """Accept latitude/longitude, store a PostGIS point, return lat/lng."""
    latitude = serializers.FloatField(
        write_only=True, required=False, allow_null=True, min_value=-90, max_value=90)
    longitude = serializers.FloatField(
        write_only=True, required=False, allow_null=True, min_value=-180, max_value=180)
    lat = serializers.SerializerMethodField()
    lng = serializers.SerializerMethodField()

    def validate(self, attrs):
        if (attrs.get("latitude") is None) != (attrs.get("longitude") is None):
            raise serializers.ValidationError({"location": "Send both latitude and longitude, or neither."})
        return attrs

    def get_lat(self, obj):
        return obj.location.y if obj.location else None

    def get_lng(self, obj):
        return obj.location.x if obj.location else None

    def pop_location(self, data):
        lat, lng = data.pop("latitude", None), data.pop("longitude", None)
        if lat is not None and lng is not None:
            data["location"] = Point(lng, lat, srid=4326)
        return data


class BusinessProfileSerializer(LocationMixin, serializers.ModelSerializer):
    class Meta:
        model = BusinessProfile
        fields = ["display_name", "category", "address", "latitude", "longitude", "lat", "lng"]

    def update(self, instance, validated_data):
        return super().update(instance, self.pop_location(validated_data))


class PickupScheduleSerializer(LocationMixin, serializers.ModelSerializer):
    materials = serializers.PrimaryKeyRelatedField(many=True, queryset=Material.objects.all())
    material_names = serializers.SerializerMethodField()
    weekday_name = serializers.CharField(source="get_weekday_display", read_only=True)

    class Meta:
        model = PickupSchedule
        fields = ["id", "materials", "material_names", "weekday", "weekday_name", "time_slot",
                  "address", "latitude", "longitude", "lat", "lng", "note", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]

    def get_material_names(self, obj):
        return [m.name for m in obj.materials.all()]

    def validate_materials(self, value):
        if not value:
            raise serializers.ValidationError("Choose at least one material.")
        return value

    def create(self, validated_data):
        validated_data["business"] = self.context["request"].user
        return super().create(self.pop_location(validated_data))

    def update(self, instance, validated_data):
        return super().update(instance, self.pop_location(validated_data))


class BusinessPickupItemSerializer(serializers.ModelSerializer):
    material_name = serializers.CharField(source="material.name", read_only=True)
    unit = serializers.CharField(source="material.unit", read_only=True)

    class Meta:
        model = BusinessPickupItem
        fields = ["id", "material", "material_name", "unit", "quantity", "eco_points"]


class BusinessPickupSerializer(LocationMixin, serializers.ModelSerializer):
    business_name = serializers.SerializerMethodField()
    business_phone = serializers.CharField(source="business.phone", read_only=True)
    collector_name = serializers.CharField(source="collector.username", read_only=True, default=None)
    kind_name = serializers.CharField(source="get_kind_display", read_only=True)
    items = BusinessPickupItemSerializer(many=True, read_only=True)

    class Meta:
        model = BusinessPickup
        fields = ["id", "kind", "kind_name", "business_name", "business_phone", "collector_name",
                  "date", "time_slot", "address", "latitude", "longitude", "lat", "lng",
                  "description", "item_count", "photo", "status", "eco_points", "items",
                  "created_at", "accepted_at", "completed_at"]
        read_only_fields = ["id", "kind", "status", "eco_points", "created_at", "accepted_at", "completed_at"]

    def get_business_name(self, obj):
        profile = getattr(obj.business, "business_profile", None)
        return profile.display_name if profile else obj.business.username


class BulkyPickupSerializer(BusinessPickupSerializer):
    """US12: one request to remove bulky items (machines, furniture)."""

    def validate_date(self, value):
        if value < timezone.localdate():
            raise serializers.ValidationError("The date can't be in the past.")
        return value

    def validate(self, attrs):
        if not attrs.get("description", "").strip():
            raise serializers.ValidationError({"description": "Describe the items to remove."})
        return super().validate(attrs)

    def create(self, validated_data):
        validated_data["business"] = self.context["request"].user
        validated_data["kind"] = BusinessPickup.Kind.BULKY
        return super().create(self.pop_location(validated_data))


class CompleteItemSerializer(serializers.Serializer):
    material = serializers.IntegerField(min_value=1, max_value=2**63 - 1)
    quantity = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=0)


class CompletePickupSerializer(serializers.Serializer):
    items = CompleteItemSerializer(many=True)


class EcoPointTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = EcoPointTransaction
        fields = ["id", "amount", "reason", "description", "created_at"]


class VisibilityPurchaseSerializer(serializers.ModelSerializer):
    kind_name = serializers.CharField(source="get_kind_display", read_only=True)
    is_active = serializers.SerializerMethodField()

    class Meta:
        model = VisibilityPurchase
        fields = ["id", "kind", "kind_name", "message", "cost", "starts_at", "ends_at", "is_active", "created_at"]

    def get_is_active(self, obj):
        return obj.ends_at > timezone.now()


class BuyVisibilitySerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=VisibilityPurchase.Kind.choices)
    message = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
