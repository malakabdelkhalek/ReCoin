from django.contrib import admin

from .models import DeclarationAlert, MaterialImpact


@admin.register(MaterialImpact)
class MaterialImpactAdmin(admin.ModelAdmin):
    list_display = ["material", "kg_per_unit", "co2_per_kg", "source"]


@admin.register(DeclarationAlert)
class DeclarationAlertAdmin(admin.ModelAdmin):
    list_display = ["declaration", "score", "status", "reviewed_by", "created_at"]
    list_filter = ["status"]
