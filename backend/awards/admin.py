from django.contrib import admin

from .models import Award, AwardEdition

admin.site.register(AwardEdition)


@admin.register(Award)
class AwardAdmin(admin.ModelAdmin):
    list_display = ["edition", "category", "winner", "area", "kg", "code"]
