
import shutil
import tempfile
from io import BytesIO
from pathlib import Path

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from .models import Category, Favorite, Listing, ListingImage, ListingReport

User = get_user_model()

STRONG_PASSWORD = "Str0ng-Pass!123"


def make_image(name="photo.png", size=(20, 20), color="red"):
    buffer = BytesIO()
    Image.new("RGB", size, color).save(buffer, format="PNG")
    buffer.seek(0)
    return SimpleUploadedFile(
        name,
        buffer.read(),
        content_type="image/png",
    )


class ListingTestDataMixin:
    @classmethod
    def setUpTestData(cls):
        cls.real_estate = Category.objects.create(
            name="املاک",
            slug="real-estate",
        )
        cls.cars = Category.objects.create(
            name="خودرو",
            slug="cars",
        )
        cls.owner = User.objects.create_user(
            login_id="+989121111111",
            phone="+989121111111",
            password=STRONG_PASSWORD,
            display_name="مالک",
        )
        cls.other = User.objects.create_user(
            login_id="+989122222222",
            phone="+989122222222",
            password=STRONG_PASSWORD,
            display_name="کاربر دیگر",
        )
        cls.staff = User.objects.create_user(
            login_id="+989123333333",
            phone="+989123333333",
            password=STRONG_PASSWORD,
            display_name="مدیر",
            is_staff=True,
        )

        cls.published = Listing.objects.create(
            owner=cls.owner,
            category=cls.real_estate,
            title="آپارتمان ۱۰۰ متری در ونک",
            description="آپارتمان نوساز با نور مناسب و پارکینگ.",
            price=5_000_000,
            city="تهران",
            neighborhood="ونک",
            latitude="35.757500",
            longitude="51.410300",
            status=Listing.Status.PUBLISHED,
            published_at=timezone.now(),
        )
        cls.cheap = Listing.objects.create(
            owner=cls.owner,
            category=cls.cars,
            title="پژو ۲۰۶ مدل ۹۵",
            description="خودرو سالم با بیمه و معاینه فنی معتبر.",
            price=1_000_000,
            city="کرج",
            neighborhood="گوهردشت",
            status=Listing.Status.PUBLISHED,
            published_at=timezone.now(),
        )
        cls.pending = Listing.objects.create(
            owner=cls.owner,
            category=cls.real_estate,
            title="آگهی در انتظار تأیید",
            description="این آگهی هنوز منتشر نشده است و باید بررسی شود.",
            price=3_000_000,
            city="تهران",
            neighborhood="سعادت‌آباد",
            status=Listing.Status.PENDING,
        )


class MapAssetTests(TestCase):
    def test_tile_provider_avoids_blocked_osm_endpoint(self):
        path = finders.find("js/listing-map.js")
        self.assertIsNotNone(path)

        content = Path(path).read_text(encoding="utf-8")

        self.assertIn("server.arcgisonline.com", content)
        self.assertIn("tile.openstreetmap.fr/hot", content)
        self.assertNotIn("tile.openstreetmap.org", content)
        self.assertNotIn("basemaps.cartocdn.com", content)


class ListingModelTests(TestCase):
    def test_display_price_for_missing_price(self):
        listing = Listing(price=None, is_negotiable=False)
        self.assertEqual(listing.display_price, "قیمت نامشخص")

    def test_display_price_for_negotiable_listing(self):
        listing = Listing(price=None, is_negotiable=True)
        self.assertEqual(listing.display_price, "توافقی")

    def test_display_price_for_free_listing(self):
        listing = Listing(price=0, is_negotiable=False)
        self.assertEqual(listing.display_price, "رایگان")


class ListingListTests(ListingTestDataMixin, TestCase):
    def test_list_shows_only_published_listings(self):
        response = self.client.get(reverse("listings:list"))

        self.assertEqual(response.status_code, 200)
        ids = [listing.pk for listing in response.context["page_obj"]]
        self.assertIn(self.published.pk, ids)
        self.assertIn(self.cheap.pk, ids)
        self.assertNotIn(self.pending.pk, ids)

    def test_filter_by_category(self):
        response = self.client.get(
            reverse("listings:list"),
            {"category": "cars"},
        )

        ids = [listing.pk for listing in response.context["page_obj"]]
        self.assertEqual(ids, [self.cheap.pk])

    def test_filter_by_city(self):
        response = self.client.get(
            reverse("listings:list"),
            {"city": "تهران"},
        )

        ids = [listing.pk for listing in response.context["page_obj"]]
        self.assertEqual(ids, [self.published.pk])

    def test_search_matches_title_and_neighborhood(self):
        by_title = self.client.get(
            reverse("listings:list"),
            {"q": "پژو"},
        )
        by_neighborhood = self.client.get(
            reverse("listings:list"),
            {"q": "ونک"},
        )

        self.assertEqual(
            [item.pk for item in by_title.context["page_obj"]],
            [self.cheap.pk],
        )
        self.assertEqual(
            [item.pk for item in by_neighborhood.context["page_obj"]],
            [self.published.pk],
        )

    def test_filter_by_price_range(self):
        response = self.client.get(
            reverse("listings:list"),
            {"min_price": "2000000", "max_price": "6000000"},
        )

        ids = [listing.pk for listing in response.context["page_obj"]]
        self.assertEqual(ids, [self.published.pk])

    def test_invalid_price_is_ignored(self):
        response = self.client.get(
            reverse("listings:list"),
            {"min_price": "abc", "max_price": "-5"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["page_obj"]), 2)

    def test_sort_by_price(self):
        ascending = self.client.get(
            reverse("listings:list"),
            {"sort": "price_asc"},
        )
        descending = self.client.get(
            reverse("listings:list"),
            {"sort": "price_desc"},
        )

        self.assertEqual(
            [item.pk for item in ascending.context["page_obj"]],
            [self.cheap.pk, self.published.pk],
        )
        self.assertEqual(
            [item.pk for item in descending.context["page_obj"]],
            [self.published.pk, self.cheap.pk],
        )

    def test_sort_places_listings_without_price_last(self):
        negotiable = Listing.objects.create(
            owner=self.owner,
            category=self.real_estate,
            title="آگهی توافقی",
            description="قیمت این آگهی توافقی است و عددی ندارد.",
            price=None,
            is_negotiable=True,
            city="تهران",
            status=Listing.Status.PUBLISHED,
            published_at=timezone.now(),
        )

        ascending = self.client.get(
            reverse("listings:list"),
            {"sort": "price_asc"},
        )
        descending = self.client.get(
            reverse("listings:list"),
            {"sort": "price_desc"},
        )

        ascending_ids = [item.pk for item in ascending.context["page_obj"]]
        descending_ids = [item.pk for item in descending.context["page_obj"]]

        self.assertEqual(ascending_ids[-1], negotiable.pk)
        self.assertEqual(descending_ids[-1], negotiable.pk)

    def test_map_data_only_contains_listings_with_location(self):
        response = self.client.get(reverse("listings:list"))

        map_data = response.context["map_listings"]
        self.assertEqual(len(map_data), 1)
        self.assertEqual(map_data[0]["id"], self.published.pk)
        self.assertContains(response, "/static/vendor/leaflet/leaflet.js")
        self.assertNotContains(response, "unpkg.com")


class ListingDetailTests(ListingTestDataMixin, TestCase):
    def test_published_detail_is_public(self):
        response = self.client.get(
            reverse(
                "listings:detail",
                args=[self.published.pk, self.published.slug],
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.published.title)

    def test_pending_detail_hidden_from_anonymous(self):
        response = self.client.get(
            reverse(
                "listings:detail",
                args=[self.pending.pk, self.pending.slug],
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_pending_detail_visible_to_owner_and_staff(self):
        url = reverse(
            "listings:detail",
            args=[self.pending.pk, self.pending.slug],
        )

        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(url).status_code, 200)

        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(url).status_code, 200)

        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_detail_shows_map_for_listing_with_location(self):
        response = self.client.get(
            reverse(
                "listings:detail",
                args=[self.published.pk, self.published.slug],
            )
        )

        self.assertContains(response, 'id="listing-detail-map"')
        self.assertContains(response, "/static/vendor/leaflet/leaflet.js")
        self.assertNotContains(response, "unpkg.com")

    def test_detail_hides_map_without_location(self):
        response = self.client.get(
            reverse(
                "listings:detail",
                args=[self.cheap.pk, self.cheap.slug],
            )
        )

        self.assertNotContains(response, 'id="listing-detail-map"')


class ListingOwnershipTests(ListingTestDataMixin, TestCase):
    def test_create_requires_login(self):
        response = self.client.get(reverse("listings:create"))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

    def test_owner_can_open_edit_page(self):
        self.client.force_login(self.owner)

        response = self.client.get(
            reverse("listings:edit", args=[self.published.pk])
        )

        self.assertEqual(response.status_code, 200)

    def test_other_user_cannot_edit_listing(self):
        self.client.force_login(self.other)

        response = self.client.get(
            reverse("listings:edit", args=[self.published.pk])
        )

        self.assertEqual(response.status_code, 404)

    def test_other_user_cannot_delete_listing(self):
        self.client.force_login(self.other)

        response = self.client.post(
            reverse("listings:delete", args=[self.published.pk])
        )

        self.assertEqual(response.status_code, 404)
        self.assertTrue(
            Listing.objects.filter(pk=self.published.pk).exists()
        )

    def test_owner_can_delete_listing_with_post(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("listings:delete", args=[self.cheap.pk])
        )

        self.assertRedirects(response, reverse("listings:my_listings"))
        self.assertFalse(
            Listing.objects.filter(pk=self.cheap.pk).exists()
        )

    def test_delete_requires_post(self):
        self.client.force_login(self.owner)

        response = self.client.get(
            reverse("listings:delete", args=[self.published.pk])
        )

        self.assertEqual(response.status_code, 405)
        self.assertTrue(
            Listing.objects.filter(pk=self.published.pk).exists()
        )

    def test_my_listings_only_shows_own_listings(self):
        other_listing = Listing.objects.create(
            owner=self.other,
            category=self.cars,
            title="آگهی کاربر دیگر",
            description="توضیحات کافی برای این آگهی آزمایشی نوشته شده است.",
            price=900_000,
            city="تهران",
            status=Listing.Status.PUBLISHED,
            published_at=timezone.now(),
        )
        self.client.force_login(self.owner)

        response = self.client.get(reverse("listings:my_listings"))

        ids = [item.pk for item in response.context["page_obj"]]
        self.assertIn(self.published.pk, ids)
        self.assertNotIn(other_listing.pk, ids)


class ListingFormTests(ListingTestDataMixin, TestCase):
    def post_data(self, **overrides):
        data = {
            "category": self.real_estate.pk,
            "title": "آگهی آزمایشی معتبر",
            "description": "این توضیحات برای عبور از اعتبارسنجی فرم کافی است.",
            "price": "2500000",
            "city": "تهران",
            "neighborhood": "ونک",
            "latitude": "35.700000",
            "longitude": "51.400000",
        }
        data.update(overrides)
        return data

    def test_create_listing_sets_owner_status_and_location(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("listings:create"),
            self.post_data(),
        )

        self.assertRedirects(response, reverse("listings:my_listings"))
        listing = Listing.objects.get(title="آگهی آزمایشی معتبر")
        self.assertEqual(listing.owner, self.owner)
        self.assertEqual(listing.status, Listing.Status.PENDING)
        self.assertIsNone(listing.published_at)
        self.assertEqual(str(listing.latitude), "35.700000")
        self.assertEqual(str(listing.longitude), "51.400000")

    def test_create_rejects_partial_coordinates(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("listings:create"),
            self.post_data(longitude=""),
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("latitude", response.context["form"].errors)
        self.assertFalse(
            Listing.objects.filter(title="آگهی آزمایشی معتبر").exists()
        )

    def test_negotiable_listing_clears_price(self):
        self.client.force_login(self.owner)

        self.client.post(
            reverse("listings:create"),
            self.post_data(is_negotiable="on"),
        )

        listing = Listing.objects.get(title="آگهی آزمایشی معتبر")
        self.assertIsNone(listing.price)
        self.assertTrue(listing.is_negotiable)

    def test_title_and_description_validation(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("listings:create"),
            self.post_data(title="کم", description="خیلی کوتاه"),
        )

        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertIn("title", form.errors)
        self.assertIn("description", form.errors)

    def test_edit_published_listing_sends_it_back_to_review(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("listings:edit", args=[self.published.pk]),
            self.post_data(
                title="آپارتمان ویرایش‌شده",
                description="توضیحات جدید و کامل برای آگهی ویرایش‌شده.",
            ),
        )

        self.assertRedirects(response, reverse("listings:my_listings"))
        self.published.refresh_from_db()
        self.assertEqual(self.published.status, Listing.Status.PENDING)
        self.assertIsNone(self.published.published_at)
        self.assertEqual(self.published.title, "آپارتمان ویرایش‌شده")

    def test_create_page_loads_local_leaflet_assets(self):
        self.client.force_login(self.owner)

        response = self.client.get(reverse("listings:create"))

        self.assertContains(response, "/static/vendor/leaflet/leaflet.js")
        self.assertContains(response, "/static/vendor/leaflet/leaflet.css")
        self.assertContains(response, "/static/js/listing-map.js")
        self.assertContains(response, 'id="listing-location-map"')
        self.assertNotContains(response, "unpkg.com")
        self.assertNotContains(response, "jsdelivr")

    def test_local_leaflet_assets_exist(self):
        self.assertIsNotNone(finders.find("vendor/leaflet/leaflet.js"))
        self.assertIsNotNone(finders.find("vendor/leaflet/leaflet.css"))
        self.assertIsNotNone(finders.find("vendor/leaflet/images/marker-icon.png"))
        self.assertIsNotNone(finders.find("js/listing-map.js"))

    def test_edit_page_prefills_existing_coordinates(self):
        self.client.force_login(self.owner)

        response = self.client.get(
            reverse("listings:edit", args=[self.published.pk])
        )

        self.assertContains(response, 'value="35.757500"')
        self.assertContains(response, 'value="51.410300"')

    def test_edit_preserves_coordinates_when_fields_are_absent(self):
        self.client.force_login(self.owner)
        data = self.post_data(title="آپارتمان بدون تغییر موقعیت")
        data.pop("latitude")
        data.pop("longitude")

        response = self.client.post(
            reverse("listings:edit", args=[self.published.pk]),
            data,
        )

        self.assertRedirects(response, reverse("listings:my_listings"))
        self.published.refresh_from_db()
        self.assertEqual(str(self.published.latitude), "35.757500")
        self.assertEqual(str(self.published.longitude), "51.410300")

    def test_edit_can_clear_coordinates_explicitly(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("listings:edit", args=[self.published.pk]),
            self.post_data(latitude="", longitude=""),
        )

        self.assertRedirects(response, reverse("listings:my_listings"))
        self.published.refresh_from_db()
        self.assertIsNone(self.published.latitude)
        self.assertIsNone(self.published.longitude)

    def test_out_of_range_coordinates_are_rejected(self):
        self.client.force_login(self.owner)

        cases = (
            ("91", "51.400000", "latitude"),
            ("-91", "51.400000", "latitude"),
            ("35.700000", "181", "longitude"),
            ("35.700000", "-181", "longitude"),
        )

        for latitude, longitude, field in cases:
            with self.subTest(latitude=latitude, longitude=longitude):
                response = self.client.post(
                    reverse("listings:create"),
                    self.post_data(
                        latitude=latitude,
                        longitude=longitude,
                    ),
                )

                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context["form"].errors)
                self.assertFalse(
                    Listing.objects.filter(
                        title="آگهی آزمایشی معتبر"
                    ).exists()
                )

    def test_database_rejects_out_of_range_coordinates(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Listing.objects.create(
                    owner=self.owner,
                    category=self.real_estate,
                    title="آگهی خارج از محدوده",
                    description="این رکورد نباید در دیتابیس ذخیره شود.",
                    price=1_000_000,
                    city="تهران",
                    latitude="91.000000",
                    longitude="51.400000",
                    status=Listing.Status.PENDING,
                )


class ImageUploadTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(name="کالای دیجیتال", slug="digital")
        cls.owner = User.objects.create_user(
            login_id="+989124444444",
            phone="+989124444444",
            password=STRONG_PASSWORD,
        )

    def setUp(self):
        self.media_dir = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media_dir)
        self.override.enable()
        self.addCleanup(self.override.disable)
        self.addCleanup(shutil.rmtree, self.media_dir, True)

    def post_data(self, **overrides):
        data = {
            "category": self.category.pk,
            "title": "آگهی با تصویر",
            "description": "این توضیحات برای عبور از اعتبارسنجی فرم کافی است.",
            "price": "1000000",
            "city": "تهران",
            "neighborhood": "",
            "latitude": "",
            "longitude": "",
        }
        data.update(overrides)
        return data

    def test_valid_images_are_saved(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("listings:create"),
            self.post_data(images=[make_image("a.png"), make_image("b.png")]),
        )

        self.assertRedirects(response, reverse("listings:my_listings"))
        listing = Listing.objects.get(title="آگهی با تصویر")
        self.assertEqual(listing.images.count(), 2)
        self.assertEqual(
            list(listing.images.values_list("order", flat=True)),
            [0, 1],
        )

    def test_new_image_on_edit_gets_next_order(self):
        self.client.force_login(self.owner)
        self.client.post(
            reverse("listings:create"),
            self.post_data(images=[make_image("a.png")]),
        )
        listing = Listing.objects.get(title="آگهی با تصویر")

        response = self.client.post(
            reverse("listings:edit", args=[listing.pk]),
            self.post_data(images=[make_image("b.png")]),
        )

        self.assertRedirects(response, reverse("listings:my_listings"))
        self.assertEqual(
            list(listing.images.values_list("order", flat=True)),
            [0, 1],
        )

    def test_more_than_eight_images_rejected(self):
        self.client.force_login(self.owner)
        images = [make_image(f"{index}.png") for index in range(9)]

        response = self.client.post(
            reverse("listings:create"),
            self.post_data(images=images),
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("images", response.context["form"].errors)
        self.assertFalse(
            Listing.objects.filter(title="آگهی با تصویر").exists()
        )

    def test_non_image_file_rejected(self):
        self.client.force_login(self.owner)
        fake = SimpleUploadedFile(
            "fake.png",
            b"this is not an image",
            content_type="image/png",
        )

        response = self.client.post(
            reverse("listings:create"),
            self.post_data(images=[fake]),
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("images", response.context["form"].errors)
        self.assertFalse(
            Listing.objects.filter(title="آگهی با تصویر").exists()
        )


class FavoriteTests(ListingTestDataMixin, TestCase):
    def test_toggle_favorite_requires_login(self):
        response = self.client.post(
            reverse("listings:toggle_favorite", args=[self.published.pk])
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

    def test_toggle_favorite_adds_and_removes(self):
        self.client.force_login(self.other)
        url = reverse(
            "listings:toggle_favorite",
            args=[self.published.pk],
        )

        self.client.post(url)
        self.assertTrue(
            Favorite.objects.filter(
                user=self.other,
                listing=self.published,
            ).exists()
        )

        self.client.post(url)
        self.assertFalse(
            Favorite.objects.filter(
                user=self.other,
                listing=self.published,
            ).exists()
        )

    def test_favorites_page_only_shows_published_listings(self):
        Favorite.objects.create(user=self.other, listing=self.published)
        Favorite.objects.create(user=self.other, listing=self.pending)
        self.client.force_login(self.other)

        response = self.client.get(reverse("listings:my_favorites"))

        ids = [item.listing_id for item in response.context["favorites"]]
        self.assertIn(self.published.pk, ids)
        self.assertNotIn(self.pending.pk, ids)

    def test_detail_shows_current_favorite_state(self):
        self.client.force_login(self.other)
        detail_url = reverse(
            "listings:detail",
            args=[self.published.pk, self.published.slug],
        )

        before = self.client.get(detail_url)
        self.assertContains(before, "افزودن به علاقه‌مندی‌ها")

        Favorite.objects.create(user=self.other, listing=self.published)
        after = self.client.get(detail_url)
        self.assertContains(after, "حذف از علاقه‌مندی‌ها")


class ReportTests(ListingTestDataMixin, TestCase):
    def test_report_requires_login(self):
        response = self.client.get(
            reverse("listings:report", args=[self.published.pk])
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

    def test_report_is_created(self):
        self.client.force_login(self.other)

        response = self.client.post(
            reverse("listings:report", args=[self.published.pk]),
            {"reason": ListingReport.Reason.SCAM, "description": "مشکوک است."},
        )

        self.assertRedirects(
            response,
            reverse(
                "listings:detail",
                args=[self.published.pk, self.published.slug],
            ),
        )
        self.assertEqual(
            ListingReport.objects.filter(
                user=self.other,
                listing=self.published,
            ).count(),
            1,
        )

    def test_duplicate_report_is_prevented(self):
        ListingReport.objects.create(
            user=self.other,
            listing=self.published,
            reason=ListingReport.Reason.SCAM,
        )
        self.client.force_login(self.other)

        self.client.post(
            reverse("listings:report", args=[self.published.pk]),
            {"reason": ListingReport.Reason.DUPLICATE, "description": ""},
        )

        self.assertEqual(
            ListingReport.objects.filter(
                user=self.other,
                listing=self.published,
            ).count(),
            1,
        )

    def test_cannot_report_unpublished_listing(self):
        self.client.force_login(self.other)

        response = self.client.get(
            reverse("listings:report", args=[self.pending.pk])
        )

        self.assertEqual(response.status_code, 404)

    def test_owner_cannot_report_own_listing(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("listings:report", args=[self.published.pk]),
            {"reason": ListingReport.Reason.SCAM, "description": ""},
        )

        self.assertRedirects(
            response,
            reverse(
                "listings:detail",
                args=[self.published.pk, self.published.slug],
            ),
        )
        self.assertEqual(ListingReport.objects.count(), 0)

    def test_report_requires_reason(self):
        self.client.force_login(self.other)

        response = self.client.post(
            reverse("listings:report", args=[self.published.pk]),
            {"reason": "", "description": ""},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("reason", response.context["form"].errors)
        self.assertEqual(ListingReport.objects.count(), 0)


class SharedListingCardTests(ListingTestDataMixin, TestCase):
    def test_list_page_uses_shared_card_and_favorite_endpoint(self):
        Favorite.objects.create(user=self.other, listing=self.published)
        self.client.force_login(self.other)

        response = self.client.get(reverse("listings:list"))

        self.assertContains(response, "listing-card-title")
        self.assertContains(
            response,
            reverse("listings:toggle_favorite", args=[self.published.pk]),
        )
        self.assertContains(response, "favorite-button is-active")
        self.assertContains(response, 'aria-pressed="true"')
        self.assertContains(response, "۵٬۰۰۰٬۰۰۰ تومان")

    def test_favorites_page_uses_shared_card(self):
        Favorite.objects.create(user=self.other, listing=self.published)
        self.client.force_login(self.other)

        response = self.client.get(reverse("listings:my_favorites"))

        self.assertContains(response, "listing-card")
        self.assertContains(response, "favorite-button is-active")
        self.assertContains(response, "favorite-form")
        self.assertContains(response, "حذف از علاقه‌مندی‌ها")
        self.assertNotContains(response, "هنوز آگهی‌ای را ذخیره نکرده‌ای")

    def test_favorites_page_empty_state_is_outside_grid(self):
        self.client.force_login(self.other)

        response = self.client.get(reverse("listings:my_favorites"))

        self.assertContains(response, "هنوز آگهی‌ای را ذخیره نکرده‌ای")
        self.assertContains(response, "empty-state")
        self.assertNotContains(response, "listing-card--default")

    def test_my_listings_uses_dashboard_card(self):
        self.client.force_login(self.owner)

        response = self.client.get(reverse("listings:my_listings"))

        self.assertContains(response, "listing-card--dashboard")
        self.assertContains(response, "listing-card-actions")
        self.assertContains(
            response,
            reverse("listings:edit", args=[self.published.pk]),
        )
        self.assertContains(
            response,
            reverse("listings:delete", args=[self.published.pk]),
        )
        self.assertContains(response, "منتشرشده")

    def test_favorite_card_post_updates_home_state(self):
        self.client.force_login(self.other)

        response = self.client.post(
            reverse("listings:toggle_favorite", args=[self.published.pk]),
            {"next": reverse("core:home")},
        )

        self.assertRedirects(response, reverse("core:home"))
        self.assertTrue(
            Favorite.objects.filter(
                user=self.other,
                listing=self.published,
            ).exists()
        )

        home = self.client.get(reverse("core:home"))
        self.assertContains(home, "favorite-button is-active")
        self.assertContains(home, 'aria-pressed="true"')

    def test_shared_card_shows_new_badge_for_recent_listing(self):
        response = self.client.get(reverse("listings:list"))

        self.assertContains(response, "badge-new")
        self.assertContains(response, "تازه")
        self.assertContains(response, "همین حالا")


class DetailPageRedesignTests(ListingTestDataMixin, TestCase):
    def setUp(self):
        self.media_dir = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media_dir)
        self.override.enable()
        self.addCleanup(self.override.disable)
        self.addCleanup(shutil.rmtree, self.media_dir, True)

    def test_gallery_and_seller_information_render(self):
        ListingImage.objects.create(
            listing=self.published,
            image=make_image("one.png"),
            alt_text="نمای اتاق",
        )
        ListingImage.objects.create(
            listing=self.published,
            image=make_image("two.png"),
            alt_text="نمای آشپزخانه",
        )

        response = self.client.get(
            reverse(
                "listings:detail",
                args=[self.published.pk, self.published.slug],
            )
        )

        self.assertContains(response, "gallery-main-image")
        self.assertContains(response, "gallery-thumb")
        self.assertContains(response, "gallery-dialog")
        self.assertContains(response, "listing-gallery.js")
        self.assertContains(response, "عضو از")
        self.assertContains(response, "آگهی منتشرشده")
        self.assertContains(response, "نکات ایمنی")
        self.assertEqual(response.context["seller_published_count"], 2)
        self.assertTrue(response.context["has_images"])

    def test_detail_without_images_shows_placeholder(self):
        response = self.client.get(
            reverse(
                "listings:detail",
                args=[self.published.pk, self.published.slug],
            )
        )

        self.assertContains(response, "detail-placeholder")
        self.assertContains(response, "تصویری برای این آگهی ثبت نشده است")
        self.assertFalse(response.context["has_images"])

    def test_detail_contains_real_share_and_report_actions(self):
        self.client.force_login(self.other)

        response = self.client.get(
            reverse(
                "listings:detail",
                args=[self.published.pk, self.published.slug],
            )
        )

        self.assertContains(response, "data-share-url")
        self.assertContains(response, "data-share-feedback")
        self.assertContains(
            response,
            reverse("listings:report", args=[self.published.pk]),
        )
        self.assertContains(response, "افزودن به علاقه‌مندی‌ها")


class ListingFormPageTests(ListingTestDataMixin, TestCase):
    def test_create_page_has_grouped_sections_and_media_preview(self):
        self.client.force_login(self.owner)

        response = self.client.get(reverse("listings:create"))

        self.assertContains(response, "اطلاعات اصلی")
        self.assertContains(response, "قیمت")
        self.assertContains(response, "موقعیت")
        self.assertContains(response, "تصاویر")
        self.assertContains(response, "data-image-input")
        self.assertContains(response, "data-image-preview")
        self.assertContains(response, "form-media.js")
        self.assertContains(response, "listing-location-map")
        self.assertContains(response, "listing-map.js")

    def test_invalid_form_has_error_summary(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("listings:create"),
            {
                "category": self.real_estate.pk,
                "title": "کم",
                "description": "کوتاه",
                "price": "",
                "city": "ت",
                "neighborhood": "",
                "latitude": "",
                "longitude": "",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "چند مورد نیاز به اصلاح دارد")
        self.assertContains(response, "form-error-summary")


class DashboardPageTests(ListingTestDataMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.rejected = Listing.objects.create(
            owner=cls.owner,
            category=cls.real_estate,
            title="آگهی ردشده",
            description="این آگهی برای بررسی وضعیت ردشده ساخته شده است.",
            price=2_000_000,
            city="تهران",
            neighborhood="ونک",
            status=Listing.Status.REJECTED,
            rejection_reason="اطلاعات ناقص",
        )
        cls.draft = Listing.objects.create(
            owner=cls.owner,
            category=cls.real_estate,
            title="پیش‌نویس آگهی",
            description="این آگهی پیش‌نویس است و هنوز ثبت نشده است.",
            price=2_500_000,
            city="تهران",
            neighborhood="ونک",
            status=Listing.Status.DRAFT,
        )

    def test_dashboard_stats_and_status_tabs(self):
        Favorite.objects.create(user=self.owner, listing=self.published)
        self.client.force_login(self.owner)

        response = self.client.get(reverse("listings:my_listings"))

        self.assertEqual(response.context["counts"]["total"], 5)
        self.assertEqual(response.context["counts"]["published"], 2)
        self.assertEqual(response.context["counts"]["pending"], 1)
        self.assertEqual(response.context["counts"]["rejected"], 1)
        self.assertEqual(response.context["counts"]["draft"], 1)
        self.assertEqual(response.context["favorites_count"], 1)
        self.assertContains(response, "کل آگهی‌ها")
        self.assertContains(response, "در انتظار تأیید")
        self.assertContains(response, "علاقه‌مندی‌ها")

    def test_dashboard_status_filter_limits_listings(self):
        self.client.force_login(self.owner)

        response = self.client.get(
            reverse("listings:my_listings") + "?status=rejected"
        )

        self.assertEqual(response.context["status_filter"], "rejected")
        self.assertEqual(
            [item.pk for item in response.context["page_obj"].object_list],
            [self.rejected.pk],
        )
        self.assertContains(response, "آگهی ردشده")

    def test_dashboard_invalid_status_falls_back_to_all(self):
        self.client.force_login(self.owner)

        response = self.client.get(
            reverse("listings:my_listings") + "?status=unknown"
        )

        self.assertEqual(response.context["status_filter"], "")
        self.assertEqual(response.context["page_obj"].paginator.count, 5)

    def test_profile_shows_real_listing_and_favorite_stats(self):
        Favorite.objects.create(user=self.owner, listing=self.published)
        self.client.force_login(self.owner)

        response = self.client.get(reverse("accounts:profile"))

        self.assertEqual(response.context["listing_counts"]["published"], 2)
        self.assertEqual(response.context["listing_counts"]["pending"], 1)
        self.assertEqual(response.context["favorites_count"], 1)
        self.assertContains(response, "اطلاعات حساب")
        self.assertContains(response, "علاقه‌مندی‌ها")


class ReportPageDesignTests(ListingTestDataMixin, TestCase):
    def test_report_page_renders_new_layout(self):
        self.client.force_login(self.other)

        response = self.client.get(
            reverse("listings:report", args=[self.published.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "report-card")
        self.assertContains(response, "report-layout")
        self.assertContains(response, self.published.title)
        self.assertContains(response, "دلیل گزارش")
        self.assertContains(response, "csrfmiddlewaretoken")
