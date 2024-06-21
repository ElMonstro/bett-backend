from django.contrib import admin

from app.data.models import ApiKey
from app.data.models import User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("username", "is_staff", "is_active")
    list_filter = ("is_staff", "is_active")
    search_fields = ("username",)
    ordering = ("username",)
    readonly_fields = ("phone_number", "username", "name", "password", "last_login", "occurred_at")
    fields = (
        "phone_number",
        "name",
        "last_login",
        "occurred_at",
        "is_staff",
        "is_active",
        "system_generated",
        "currency",
    )


@admin.register(ApiKey)
class ApiKeyAdmin(admin.ModelAdmin):
    pass
