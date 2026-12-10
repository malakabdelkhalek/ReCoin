from django.contrib.gis import admin
from .models import Collection, CollectionItem, PickupRequest


@admin.register(PickupRequest)
class PickupRequestAdmin(admin.GISModelAdmin):
    list_display = ["id", "citizen", "collector", "preferred_date", "status", "created_at"]
    list_filter = ["status"]


class CollectionItemInline(admin.TabularInline):
    model = CollectionItem
    extra = 0
    readonly_fields = ["declaration", "declared_quantity", "verified_quantity", "coins"]


@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    list_display = ["id", "citizen", "collector", "total_coins", "pickup", "dropoff_point", "created_at"]
    inlines = [CollectionItemInline]
