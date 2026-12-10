from django.contrib import admin
from .models import CoinTransaction, Coupon, Offer


@admin.register(CoinTransaction)
class CoinTransactionAdmin(admin.ModelAdmin):
    list_display = ["user", "amount", "reason", "description", "created_at"]
    list_filter = ["reason"]
    search_fields = ["user__username", "description"]


@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    list_display = ["title", "business", "coin_cost", "stock", "valid_until", "is_active"]
    list_filter = ["is_active"]


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ["code", "offer", "citizen", "coins_spent", "status", "created_at", "used_at"]
    list_filter = ["status"]
    search_fields = ["code", "citizen__username"]
