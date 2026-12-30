from django.utils import timezone
from rest_framework import serializers
from .models import CoinTransaction, Coupon, Offer


class CoinTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CoinTransaction
        fields = ["id", "amount", "reason", "description", "created_at"]


class OfferSerializer(serializers.ModelSerializer):
    business_name = serializers.CharField(source="business.username", read_only=True)
    business_address = serializers.CharField(source="business.address", read_only=True)
    redeemed_count = serializers.IntegerField(read_only=True, default=0)  # see OfferQuerySet

    class Meta:
        model = Offer
        fields = [
            "id", "business", "business_name", "business_address", "title", "description",
            "coin_cost", "stock", "valid_until", "is_active", "redeemed_count", "created_at",
        ]
        read_only_fields = ["id", "business", "created_at"]

    def validate_coin_cost(self, value):
        if value < 1:
            raise serializers.ValidationError("Cost must be at least 1 Coin.")
        return value

    def validate_valid_until(self, value):
        if value and value < timezone.localdate():
            raise serializers.ValidationError("The end date is in the past.")
        return value


class CouponSerializer(serializers.ModelSerializer):
    offer_title = serializers.CharField(source="offer.title", read_only=True)
    business_name = serializers.CharField(source="offer.business.username", read_only=True)
    citizen_name = serializers.CharField(source="citizen.username", read_only=True)

    class Meta:
        model = Coupon
        fields = [
            "id", "code", "offer", "offer_title", "business_name", "citizen_name",
            "coins_spent", "status", "created_at", "used_at",
        ]
        read_only_fields = fields
