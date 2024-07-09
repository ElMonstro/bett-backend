# admin.py

import csv

import pandas as pd  # type: ignore
from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.http import HttpResponse

from app.data.models import ApiKey
from app.data.models import User
from app.data.models import UserWallet

from .models import Round
from .models import Transaction


# Custom form for changing User instances
class CustomUserChangeForm(forms.ModelForm):
    """Custom form for changing User instances."""

    class Meta:
        """_summary_"""

        model = User
        fields = "__all__"  # noqa: DJ007


# Custom form for creating User instances
class CustomUserCreationForm(forms.ModelForm):
    password1 = forms.CharField(label="Password", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Password confirmation", widget=forms.PasswordInput)

    class Meta:
        """_summary_

        Args:
        """

        model = User
        fields = ("phone_number", "name")  # Specify editable fields

    def clean_password2(self):
        """_summary_

        Raises:
            forms.ValidationError: _description_

        Returns:
            _type_: _description_
        """
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            msg = "Passwords don't match"
            raise forms.ValidationError(msg)
        return password2

    def save(self, commit=True):  # noqa: FBT002
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


# Custom admin class for User model


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """_summary_

    Args:
        BaseUserAdmin (_type_): _description_

    Returns:
        _type_: _description_
    """

    form = CustomUserChangeForm
    add_form = CustomUserCreationForm

    list_display = (
        "phone_number",
        "username",
        "is_staff",
        "is_active",
        "system_generated",
        "currency",
    )

    list_filter = (
        "is_staff",
        "is_active",
        "groups__name",
    )

    search_fields = ("phone_number", "username", "name")

    ordering = ("phone_number",)

    readonly_fields = ("username", "last_login", "password", "name", "currency", "phone_number")

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "phone_number",
                    "username",
                    "name",
                    "password",
                    "is_staff",
                    "is_active",
                    "system_generated",
                    "currency",
                )
            },
        ),
        ("Permissions", {"fields": ("is_superuser", "user_permissions", "groups")}),
        ("Important Dates", {"fields": ("last_login",)}),
    )

    add_fieldsets = (
        (
            None,
            {"classes": ("wide",), "fields": ("phone_number", "name", "password1", "password2")},
        ),
    )

    def has_add_permission(self, request):
        """Limit the ability to add users through the admin."""
        return False  # Disables adding new users through the admin interface

    def has_delete_permission(self, request, obj=None):
        """Limit the ability to delete users through the admin."""
        return False  # Disables deleting users through the admin interface

    def get_queryset(self, request):
        """Customize the queryset to include users based on the admin's request."""
        qs = super().get_queryset(request)
        return qs

    def save_model(self, request, obj, form, change):
        """Override save_model to add custom logic."""
        if not change:
            # Add custom logic for new user creation
            pass
        super().save_model(request, obj, form, change)

    def export_to_csv(self, request, queryset):
        """Export the selected users to a CSV file."""
        if not request.user.has_perm("auth.view_user"):
            self.message_user(
                request, "You do not have permission to export users.", level="error"
            )
            return HttpResponse("You do not have permission to export users.", status=403)

        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = "attachment; filename=users.csv"
        writer = csv.writer(response)
        writer.writerow(
            [
                "Phone Number",
                "Username",
                "Name",
                "Is Staff",
                "Is Active",
                "System Generated",
                "Currency",
                "Last Login",
            ]
        )
        for user in queryset:
            writer.writerow(
                [
                    user.phone_number,
                    user.username,
                    user.name,
                    user.is_staff,
                    user.is_active,
                    user.system_generated,
                    user.currency,
                    user.last_login,
                ]
            )
        return response

    export_to_csv.short_description = "Export Selected Users to CSV"

    def export_to_excel(self, request, queryset):
        """Export the selected users to an Excel file."""
        if not request.user.has_perm("auth.view_user"):
            self.message_user(
                request, "You do not have permission to export users.", level="error"
            )
            return HttpResponse("You do not have permission to export users.", status=403)

        df = pd.DataFrame(
            list(
                queryset.values(
                    "phone_number",
                    "username",
                    "name",
                    "is_staff",
                    "is_active",
                    "system_generated",
                    "currency",
                    "last_login",
                )
            )
        )
        response = HttpResponse(content_type="application/vnd.ms-excel")
        response["Content-Disposition"] = "attachment; filename=users.xlsx"
        with pd.ExcelWriter(response, engine="openpyxl") as writer:
            df.to_excel(writer, sheet_name="Users", index=False)
        return response

    export_to_excel.short_description = "Export Selected Users to Excel"

    def get_actions(self, request):
        """Add custom actions to the admin interface."""
        actions = super().get_actions(request)
        actions["export_to_csv"] = (
            self.export_to_csv,
            "export_to_csv",
            self.export_to_csv.short_description,
        )
        actions["export_to_excel"] = (
            self.export_to_excel,
            "export_to_excel",
            self.export_to_excel.short_description,
        )

        if not request.user.has_perm("auth.view_user"):
            del actions["export_to_csv"]
            del actions["export_to_excel"]
        return actions


# Custom admin class for ApiKey model
@admin.register(ApiKey)
class ApiKeyAdmin(admin.ModelAdmin):
    """_summary_

    Args:
        admin (_type_): _description_

    Returns:
        _type_: _description_
    """

    list_display = ("identifier", "name", "description", "active")
    list_filter = ("active", "name")
    search_fields = ("identifier", "name")
    ordering = ("name",)
    readonly_fields = ("identifier", "created_at", "updated_at")
    fields = ("identifier", "name", "description", "active", "created_at", "updated_at")

    def has_add_permission(self, request):
        return False  # Disable adding new ApiKeys through the admin

    def has_delete_permission(self, request, obj=None):
        return False  # Disable deleting ApiKeys through the admin


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    """_summary_

    Args:
        admin (_type_): _description_

    Returns:
        _type_: _description_
    """

    list_display = (
        "user",
        "phone_number",
        "amount",
        "transaction_id",
        "mpesa_receipt",
        "transaction_date",
        "result_code",
        "timestamp",
        "type",
        "created_at",
        "updated_at",
    )
    list_filter = ("mpesa_receipt", "transaction_date", "type", "created_at", "updated_at")
    search_fields = ("transaction_id", "result_code", "user__username", "phone_number")
    ordering = ("-transaction_date",)
    fieldsets = (
        (
            None,
            {
                "fields": (
                    "user",
                    "phone_number",
                    "amount",
                    "transaction_id",
                    "mpesa_receipt",
                    "transaction_date",
                    "result_code",
                    "timestamp",
                    "type",
                )
            },
        ),
        ("Important Dates", {"fields": ("created_at", "updated_at")}),
    )
    readonly_fields = ("created_at", "updated_at")
    actions = ["mark_as_completed", "mark_as_failed", "export_to_csv"]

    def mark_as_completed(self, request, queryset):
        """_summary_

        Args:
            request (_type_): _description_
            queryset (_type_): _description_
        """
        queryset.update(result_code="0")
        self.message_user(request, "Selected transactions marked as completed.")

    mark_as_completed.short_description = "Mark selected transactions as completed"

    def mark_as_failed(self, request, queryset):
        queryset.update(result_code="FAILED")
        self.message_user(request, "Selected transactions marked as failed.")

    mark_as_failed.short_description = "Mark selected transactions as failed"

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        """Limit the ability to delete users through the admin."""
        return False  # Disables deleting users through the admin interface

    def export_to_csv(self, queryset):
        """_summary_

        Args:
            queryset (_type_): _description_

        Returns:
            _type_: _description_
        """
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = "attachment; filename=transactions.csv"
        writer = csv.writer(response)
        writer.writerow(
            [
                "User",
                "Phone Number",
                "Amount",
                "Transaction ID",
                "Mpesa Receipt",
                "Transaction Date",
                "Result Code",
                "Timestamp",
                "Type",
                "Created At",
                "Updated At",
            ]
        )
        for transaction in queryset:
            writer.writerow(
                [
                    transaction.user.username,
                    transaction.phone_number,
                    transaction.amount,
                    transaction.transaction_id,
                    transaction.mpesa_receipt,
                    transaction.transaction_date,
                    transaction.result_code,
                    transaction.timestamp,
                    transaction.type,
                    transaction.created_at,
                    transaction.updated_at,
                ]
            )
        return response

    export_to_csv.short_description = "Export selected transactions to CSV"

    class UserFilter(admin.SimpleListFilter):
        title = "User"
        parameter_name = "user_id"

        def lookups(self, request, model_admin):
            users = User.objects.all()
            return [(user.id, user.username) for user in users]

        def queryset(self, request, queryset):
            if self.value():
                return queryset.filter(user_id=self.value())
            return queryset

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        user_id = request.GET.get("user_id")
        if user_id:
            qs = qs.filter(user_id=user_id)
        return qs


@admin.register(Round)
class RoundAdmin(admin.ModelAdmin):
    """_summary_

    Args:
        admin (_type_): _description_

    Returns:
        _type_: _description_
    """

    # Display all fields in the list view
    list_display = (
        "provider_round_id",
        "user",
        "bet_amount",
        "win_amount",
        "game_id",
        "provider",
        #"round_type",
        "refund_amount",
        "created_at",
    )

    # Add filters in the sidebar
    list_filter = ("provider",
                  # "round_type",
                   "created_at", "updated_at")

    # Add search fields
    search_fields = ("provider_round_id", "user__username", "game_id", "provider",
                     #"round_type"
                     )

    # Default ordering by creation date (newest first)
    ordering = ("-created_at",)

    # Configure fields for the round form
    fieldsets = (
        (
            None,
            {
                "fields": (
                    "provider_round_id",
                    "user",
                    "bet_amount",
                    "win_amount",
                    "game_id",
                    "txid_rounds",
                    "provider",
                    #"round_type",
                    "refund_amount",
                )
            },
        ),
        ("Important Dates", {"fields": ("created_at", "updated_at")}),
    )

    # Set fields as read-only
    readonly_fields = ("provider_round_id", "user", "win_amount",
                       "txid_rounds",
                       "provider",
                       #'round_type',
                       "game_id",
                       "bet_amount",
                       "refund_amount",
                       "created_at", "updated_at")

    # Add custom actions for bulk actions
    actions = ["refund_amount", "export_to_csv"]

    def refund_amount(self, request, queryset):
        for round_instance in queryset:
            if round_instance.refund_amount and round_instance.refund_amount > 0:
                # Add logic for refunding the amount
                self.message_user(
                    request,
                    f"Refunded {round_instance.refund_amount} for round {round_instance.provider_round_id}",
                )
            else:
                self.message_user(
                    request, f"No refund amount set for round {round_instance.provider_round_id}"
                )

    refund_amount.short_description = "Process refund for selected rounds"

    def export_to_csv(self, queryset):
        """_summary_

        Args:
            request (_type_): _description_
            queryset (_type_): _description_

        Returns:
            _type_: _description_
        """
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = "attachment; filename=rounds.csv"
        writer = csv.writer(response)
        writer.writerow(
            [
                "Provider Round ID",
                "User",
                "Bet Amount",
                "Win Amount",
                "Game ID",
                "TXID Rounds",
                "Provider",
                "Round Type",
                "Refund Amount",
                "Created At",
                "Updated At",
            ]
        )
        for round_instance in queryset:
            writer.writerow(
                [
                    round_instance.provider_round_id,
                    round_instance.user.username,
                    round_instance.bet_amount,
                    round_instance.win_amount,
                    round_instance.game_id,
                    round_instance.txid_rounds,
                    round_instance.provider,
                  #  round_instance.round_type,
                    round_instance.refund_amount,
                    round_instance.created_at,
                    round_instance.updated_at,
                ]
            )
        return response

    export_to_csv.short_description = "Export selected rounds to CSV"

    def get_queryset(self, request):
        return super().get_queryset(request)
        # You can add more custom query logic here if needed

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        """Limit the ability to delete users through the admin."""
        return False  # Disables deleting users through the admin interface


@admin.register(UserWallet)
class UserWalletAdmin(admin.ModelAdmin):
    list_display = ("user", "balance", "bonus_balance", "updated_at")
    list_filter = ("updated_at",)
    search_fields = ("user__username", "user__phone_number")
    ordering = ("-updated_at",)
    fieldsets = (
        (None, {"fields": ("user", "balance", "bonus_balance")}),
        ("Important Dates", {"fields": ("updated_at",)}),
    )
    readonly_fields = ("updated_at",
                       "user",)

    actions = ["reset_balance", "export_to_csv"]

    def reset_balance(self, request, queryset):
        """_summary_

        Args:
            request (_type_): _description_
            queryset (_type_): _description_
        """
        for wallet_instance in queryset:
            wallet_instance.balance = 0
            wallet_instance.bonus_balance = 0
            wallet_instance.save()
            self.message_user(
                request,
                f"Reset balance and bonus balance for user {wallet_instance.user.username}",
            )

    reset_balance.short_description = "Reset balance and bonus balance for selected wallets"

    def export_to_csv(self, queryset):
        """_summary_

        Args:
            queryset (_type_): _description_

        Returns:
            _type_: _description_
        """
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = "attachment; filename=user_wallets.csv"
        writer = csv.writer(response)
        writer.writerow(["User", "Balance", "Bonus Balance", "Updated At"])
        for wallet_instance in queryset:
            writer.writerow(
                [
                    wallet_instance.user.username,
                    wallet_instance.balance,
                    wallet_instance.bonus_balance,
                    wallet_instance.updated_at,
                ]
            )
        return response

    def get_queryset(self, request):
        # You can add more custom query logic here if needed
        return super().get_queryset(request)

    def has_delete_permission(self, request, obj=None):
        """Limit the ability to delete users through the admin."""
        return False  # Disables deleting users through the admin interface
