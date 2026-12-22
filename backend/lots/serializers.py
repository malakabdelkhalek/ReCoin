from decimal import Decimal

from rest_framework import serializers

from .models import Lot, MaterialNeed, Order


BIG_ID = 2**63 - 1  # largest id the database accepts


class LotSerializer(serializers.ModelSerializer):
    material_name = serializers.CharField(source="material.name", read_only=True)
    unit = serializers.CharField(source="material.unit", read_only=True)
    collector_name = serializers.CharField(source="collector.username", read_only=True)
    entries_count = serializers.IntegerField(source="entries.count", read_only=True)
    total_price = serializers.SerializerMethodField()

    class Meta:
        model = Lot
        fields = ["id", "code", "material", "material_name", "unit", "quantity", "region",
                  "price_per_unit", "total_price", "status", "collector_name", "entries_count", "created_at"]

    def get_total_price(self, obj):
        return (obj.quantity * obj.price_per_unit).quantize(Decimal("0.001"))


class CreateLotSerializer(serializers.Serializer):
    material = serializers.IntegerField(min_value=1, max_value=BIG_ID)
    collection_items = serializers.ListField(child=serializers.IntegerField(min_value=1, max_value=BIG_ID), required=False, default=list)
    business_items = serializers.ListField(child=serializers.IntegerField(min_value=1, max_value=BIG_ID), required=False, default=list)
    price_per_unit = serializers.DecimalField(max_digits=10, decimal_places=3)
    region = serializers.CharField(max_length=100)


class PlaceOrderSerializer(serializers.Serializer):
    lot_id = serializers.IntegerField(min_value=1, max_value=BIG_ID)


class LotFilterSerializer(serializers.Serializer):
    material = serializers.IntegerField(required=False, min_value=1, max_value=BIG_ID)
    region = serializers.CharField(required=False, allow_blank=True)


class MaterialNeedSerializer(serializers.ModelSerializer):
    material_name = serializers.CharField(source="material.name", read_only=True)
    unit = serializers.CharField(source="material.unit", read_only=True)
    factory_name = serializers.SerializerMethodField()

    class Meta:
        model = MaterialNeed
        fields = ["id", "material", "material_name", "unit", "quantity_per_month", "region", "note",
                  "is_active", "factory_name", "created_at"]
        read_only_fields = ["id", "created_at"]

    def get_factory_name(self, obj):
        profile = getattr(obj.factory, "business_profile", None)
        return profile.display_name if profile else obj.factory.username

    def validate_quantity_per_month(self, value):
        if value <= 0:
            raise serializers.ValidationError("The quantity must be positive.")
        return value

    def create(self, validated_data):
        validated_data["factory"] = self.context["request"].user
        return super().create(validated_data)


class OrderSerializer(serializers.ModelSerializer):
    lot = LotSerializer(read_only=True)
    lot_id = serializers.IntegerField(write_only=True)
    factory_name = serializers.CharField(source="factory.username", read_only=True)

    class Meta:
        model = Order
        fields = ["id", "lot", "lot_id", "factory_name", "total_price", "status", "eco_points",
                  "created_at", "delivered_at"]
        read_only_fields = ["id", "total_price", "status", "eco_points", "created_at", "delivered_at"]
