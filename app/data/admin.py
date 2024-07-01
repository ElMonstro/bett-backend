from django.contrib import admin

from app.data.models import ApiKey
from app.data.models import User
from app.data.models import UserWallet


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("username", "is_staff", "is_active")
    list_filter = ("is_staff", "is_active")
    search_fields = ("username",)
    ordering = ("username",)
    readonly_fields = (
        "phone_number",
        "username",
        "name",
        "password",
        "last_login",
        "occurred_at",
        "currency",
        "system_generated",
    )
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


@admin.register(UserWallet)
class UserWalletAdmin(admin.ModelAdmin):
    list_display = ("user", "balance", "bonus_balance")
    ordering = ("balance",)
    readonly_fields = (
        "user",
        "updated_by",
        "occurred_at",
    )

    def has_delete_permission(self, request, obj=None):
        return False

    def has_add_permission(self, request, obj=None):
        return False
