from django.contrib import admin
from .models import Lot, LotEntry, MaterialNeed, Order


class LotEntryInline(admin.TabularInline):
    model = LotEntry
    extra = 0
    readonly_fields = ["collection_item", "business_item", "quantity"]


@admin.register(Lot)
class LotAdmin(admin.ModelAdmin):
    list_display = ["code", "collector", "material", "quantity", "region", "price_per_unit", "status"]
    list_filter = ["status", "material"]
    inlines = [LotEntryInline]


@admin.register(MaterialNeed)
class MaterialNeedAdmin(admin.ModelAdmin):
    list_display = ["factory", "material", "quantity_per_month", "region", "is_active"]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["id", "factory", "lot", "total_price", "status", "created_at", "delivered_at"]
    list_filter = ["status"]
