from django.contrib.gis import admin
from .models import (
    BusinessPickup, BusinessPickupItem, BusinessProfile, EcoPointTransaction, PickupSchedule, VisibilityPurchase,
)


@admin.register(BusinessProfile)
class BusinessProfileAdmin(admin.GISModelAdmin):
    list_display = ["display_name", "user", "category", "address"]


@admin.register(PickupSchedule)
class PickupScheduleAdmin(admin.GISModelAdmin):
    list_display = ["business", "weekday", "time_slot", "is_active"]
    list_filter = ["weekday", "is_active"]


class BusinessPickupItemInline(admin.TabularInline):
    model = BusinessPickupItem
    extra = 0


@admin.register(BusinessPickup)
class BusinessPickupAdmin(admin.GISModelAdmin):
    list_display = ["id", "business", "kind", "date", "collector", "status", "eco_points"]
    list_filter = ["kind", "status"]
    inlines = [BusinessPickupItemInline]


@admin.register(EcoPointTransaction)
class EcoPointTransactionAdmin(admin.ModelAdmin):
    list_display = ["user", "amount", "reason", "description", "created_at"]
    list_filter = ["reason"]


@admin.register(VisibilityPurchase)
class VisibilityPurchaseAdmin(admin.ModelAdmin):
    list_display = ["business", "kind", "cost", "starts_at", "ends_at"]
    list_filter = ["kind"]
