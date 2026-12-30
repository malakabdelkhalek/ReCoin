from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User
from .services import approve_account


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ["username", "email", "role", "is_approved", "date_joined"]
    list_filter = ["role", "is_approved"]
    fieldsets = UserAdmin.fieldsets + (
        ("ReCoin", {"fields": ("role", "phone", "address", "is_approved", "show_in_rankings")}),
    )
    actions = ["approve_users"]

    @admin.action(description="Approve selected users")
    def approve_users(self, request, queryset):
        # One by one, not queryset.update(): each person must also get the notification
        for user in queryset.filter(is_approved=False):
            approve_account(user)
