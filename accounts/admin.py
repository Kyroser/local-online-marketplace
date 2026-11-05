
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    ordering = ("id",)
    list_display = (
        "id",
        "login_id",
        "email",
        "phone",
        "display_name",
        "is_staff",
        "is_active",
    )
    search_fields = ("login_id", "email", "phone", "display_name")

    fieldsets = (
        (None, {"fields": ("login_id", "password")}),
        (
            "اطلاعات شخصی",
            {
                "fields": (
                    "display_name",
                    "email",
                    "phone",
                    "first_name",
                    "last_name",
                )
            },
        ),
        (
            "دسترسی‌ها",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        ("تاریخ‌ها", {"fields": ("last_login", "date_joined")}),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "login_id",
                    "email",
                    "phone",
                    "display_name",
                    "password1",
                    "password2",
                    "is_staff",
                    "is_superuser",
                ),
            },
        ),
    )
