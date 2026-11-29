
from django.contrib import admin
from django.utils import timezone

from .models import Category, Listing, ListingImage, Favorite, ListingReport

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_active", "order")
    list_filter = ("is_active",)
    search_fields = ("name", "slug")
    ordering = ("order", "name")


class ListingImageInline(admin.TabularInline):
    model = ListingImage
    extra = 0
    max_num = 8


@admin.action(description="تأیید و انتشار آگهی‌های انتخاب‌شده")
def approve_listings(modeladmin, request, queryset):
    queryset.update(
        status=Listing.Status.PUBLISHED,
        published_at=timezone.now(),
        rejection_reason="",
    )


@admin.action(description="انتقال آگهی‌ها به صف بررسی")
def send_to_review(modeladmin, request, queryset):
    queryset.update(
        status=Listing.Status.PENDING,
        published_at=None,
        rejection_reason="",
    )


@admin.action(description="رد آگهی‌های انتخاب‌شده")
def reject_listings(modeladmin, request, queryset):
    queryset.update(
        status=Listing.Status.REJECTED,
        published_at=None,
    )


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "owner",
        "category",
        "city",
        "status",
        "created_at",
        "published_at",
    )
    list_filter = ("status", "category", "city", "created_at")
    search_fields = (
        "title",
        "description",
        "city",
        "neighborhood",
        "owner__login_id",
    )
    readonly_fields = ("created_at", "updated_at", "published_at")
    inlines = [ListingImageInline]
    actions = [approve_listings, send_to_review, reject_listings]
    list_select_related = ("owner", "category")


@admin.register(ListingImage)
class ListingImageAdmin(admin.ModelAdmin):
    list_display = ("listing", "order", "created_at")
    list_select_related = ("listing",)

@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ("user", "listing", "created_at")
    list_filter = ("created_at",)
    search_fields = (
        "user__login_id",
        "listing__title",
    )
    readonly_fields = ("created_at",)

@admin.register(ListingReport)
class ListingReportAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "listing",
        "user",
        "reason",
        "status",
        "created_at",
    )

    list_display_links = ("id", "listing")
    list_editable = ("status",)

    list_filter = ("status", "reason", "created_at")

    search_fields = (
        "listing__title",
        "user__login_id",
        "user__email",
        "user__phone",
        "user__display_name",
        "description",
    )

    readonly_fields = ("created_at",)

    ordering = ("-created_at",)

    date_hierarchy = "created_at"