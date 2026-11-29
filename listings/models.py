
import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils.text import slugify

from .validators import validate_image


class Category(models.Model):
    name = models.CharField("نام دسته‌بندی", max_length=80, unique=True)
    slug = models.SlugField("شناسه آدرس", max_length=100, unique=True)
    description = models.CharField("توضیحات", max_length=250, blank=True)
    icon = models.CharField("نماد", max_length=20, blank=True)
    is_active = models.BooleanField("فعال", default=True)
    order = models.PositiveSmallIntegerField("ترتیب نمایش", default=0)

    class Meta:
        ordering = ("order", "name")
        verbose_name = "دسته‌بندی"
        verbose_name_plural = "دسته‌بندی‌ها"

    def __str__(self):
        return self.name


class Listing(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        PENDING = "pending", "در انتظار تأیید"
        PUBLISHED = "published", "منتشرشده"
        REJECTED = "rejected", "ردشده"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="listings",
        verbose_name="صاحب آگهی",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="listings",
        verbose_name="دسته‌بندی",
    )
    title = models.CharField("عنوان", max_length=120)
    slug = models.SlugField("شناسه آدرس", max_length=150, unique=True)
    description = models.TextField("توضیحات", max_length=5000)

    price = models.PositiveBigIntegerField(
        "قیمت (تومان)",
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(10**15)],
    )
    is_negotiable = models.BooleanField("قیمت توافقی", default=False)

    city = models.CharField("شهر", max_length=80)
    neighborhood = models.CharField("محله", max_length=100, blank=True)

    latitude = models.DecimalField(
        "عرض جغرافیایی",
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
    )
    longitude = models.DecimalField(
        "طول جغرافیایی",
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
    )

    status = models.CharField(
        "وضعیت",
        max_length=12,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    rejection_reason = models.CharField(
        "دلیل رد",
        max_length=500,
        blank=True,
    )

    created_at = models.DateTimeField("تاریخ ثبت", auto_now_add=True)
    updated_at = models.DateTimeField("آخرین ویرایش", auto_now=True)
    published_at = models.DateTimeField(
        "تاریخ انتشار",
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "آگهی"
        verbose_name_plural = "آگهی‌ها"
        indexes = [
            models.Index(fields=["status", "-created_at"]),
            models.Index(fields=["category", "status"]),
            models.Index(fields=["city", "status"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(price__isnull=True)
                    | Q(price__gte=0)
                ),
                name="listing_price_nonnegative",
            ),
            models.CheckConstraint(
                condition=(
                    Q(latitude__isnull=True, longitude__isnull=True)
                    | Q(latitude__isnull=False, longitude__isnull=False)
                ),
                name="listing_location_complete",
            ),
            models.CheckConstraint(
                condition=(
                    Q(latitude__isnull=True)
                    | Q(latitude__gte=-90, latitude__lte=90)
                ),
                name="listing_latitude_range",
            ),
            models.CheckConstraint(
                condition=(
                    Q(longitude__isnull=True)
                    | Q(longitude__gte=-180, longitude__lte=180)
                ),
                name="listing_longitude_range",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title, allow_unicode=True)[:120]
            suffix = uuid.uuid4().hex[:8]
            self.slug = f"{base or 'agahi'}-{suffix}"
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    @property
    def location_label(self):
        if self.neighborhood:
            return f"{self.city}، {self.neighborhood}"
        return self.city

    @property
    def has_location(self):
        return self.latitude is not None and self.longitude is not None

    @property
    def display_price(self):
        if self.is_negotiable:
            return "توافقی"
        if self.price is None:
            return "قیمت نامشخص"
        if self.price == 0:
            return "رایگان"
        return f"{self.price:,} تومان"


def listing_image_upload_to(instance, filename):
    extension = filename.rsplit(".", 1)[-1].lower()
    safe_extension = extension if extension in {"jpg", "jpeg", "png", "webp"} else "jpg"
    return f"listings/{instance.listing_id}/{uuid.uuid4().hex}.{safe_extension}"


class ListingImage(models.Model):
    listing = models.ForeignKey(
        Listing,
        on_delete=models.CASCADE,
        related_name="images",
        verbose_name="آگهی",
    )
    image = models.ImageField(
        "تصویر",
        upload_to=listing_image_upload_to,
        validators=[validate_image],
    )
    alt_text = models.CharField("متن جایگزین تصویر", max_length=150, blank=True)
    order = models.PositiveSmallIntegerField("ترتیب نمایش", default=0)
    created_at = models.DateTimeField("تاریخ بارگذاری", auto_now_add=True)

    class Meta:
        ordering = ("order", "id")
        verbose_name = "تصویر آگهی"
        verbose_name_plural = "تصاویر آگهی"

    def __str__(self):
        return f"تصویر آگهی: {self.listing.title}"


class Favorite(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="favorites",
    )
    listing = models.ForeignKey(
        Listing,
        on_delete=models.CASCADE,
        related_name="favorited_by",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "listing"],
                name="unique_user_listing_favorite",
            )
        ]

    def __str__(self):
        return f"{self.user} - {self.listing.title}"


class ListingReport(models.Model):
    class Reason(models.TextChoices):
        SCAM = "scam", "کلاهبرداری یا آگهی مشکوک"
        WRONG_CATEGORY = "wrong_category", "دسته‌بندی اشتباه"
        INAPPROPRIATE = "inappropriate", "محتوای نامناسب"
        DUPLICATE = "duplicate", "آگهی تکراری"
        OTHER = "other", "سایر موارد"

    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار بررسی"
        REVIEWED = "reviewed", "بررسی شده"
        DISMISSED = "dismissed", "رد گزارش"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="listing_reports",
        verbose_name="گزارش‌دهنده",
    )

    listing = models.ForeignKey(
        Listing,
        on_delete=models.CASCADE,
        related_name="reports",
        verbose_name="آگهی",
    )

    reason = models.CharField(
        max_length=30,
        choices=Reason.choices,
        verbose_name="دلیل گزارش",
    )

    description = models.TextField(
        blank=True,
        verbose_name="توضیحات تکمیلی",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name="وضعیت گزارش",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ثبت",
    )

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "listing"],
                name="unique_user_listing_report",
            )
        ]
        verbose_name = "گزارش آگهی"
        verbose_name_plural = "گزارش‌های آگهی"

    def __str__(self):
        return f"{self.listing.title} - {self.get_reason_display()}"
