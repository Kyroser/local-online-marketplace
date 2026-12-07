
from datetime import timedelta
from pathlib import Path

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.template.loader import render_to_string
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from core.templatetags.ui import category_icon, fa_digits, fa_price, is_new_listing
from listings.models import Category, Favorite, Listing

User = get_user_model()


class HomeViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(
            name="لوازم خانه",
            slug="home-stuff",
        )
        cls.owner = User.objects.create_user(
            login_id="+989125555555",
            phone="+989125555555",
            password="Str0ng-Pass!123",
        )
        cls.published = Listing.objects.create(
            owner=cls.owner,
            category=cls.category,
            title="مبل راحتی تمیز",
            description="مبل سالم و کم‌استفاده برای فروش گذاشته شده است.",
            price=2_000_000,
            city="تهران",
            status=Listing.Status.PUBLISHED,
            published_at=timezone.now(),
        )
        cls.pending = Listing.objects.create(
            owner=cls.owner,
            category=cls.category,
            title="آگهی در انتظار",
            description="این آگهی نباید در صفحه اصلی نمایش داده شود.",
            price=1_000_000,
            city="تهران",
            status=Listing.Status.PENDING,
        )

    def test_home_returns_200(self):
        response = self.client.get(reverse("core:home"))

        self.assertEqual(response.status_code, 200)

    def test_home_provides_hero_listings_and_category_counts(self):
        response = self.client.get(reverse("core:home"))

        self.assertEqual(len(response.context["hero_listings"]), 1)
        category = list(response.context["categories"])[0]
        self.assertEqual(category.published_count, 1)

    def test_home_renders_shared_card_variants(self):
        response = self.client.get(reverse("core:home"))

        self.assertContains(response, "listing-card--compact")
        self.assertContains(response, "listing-card-title")
        self.assertContains(response, "listing-price")

    def test_home_anonymous_favorite_links_to_login(self):
        response = self.client.get(reverse("core:home"))

        self.assertContains(
            response,
            reverse("accounts:login") + "?next=/",
        )

    def test_home_authenticated_card_uses_favorite_endpoint(self):
        self.client.force_login(self.owner)

        response = self.client.get(reverse("core:home"))

        self.assertContains(
            response,
            reverse("listings:toggle_favorite", args=[self.published.pk]),
        )
        self.assertContains(response, 'aria-pressed="false"')
        self.assertContains(response, "csrfmiddlewaretoken")

    def test_home_authenticated_card_reflects_saved_favorite(self):
        Favorite.objects.create(user=self.owner, listing=self.published)
        self.client.force_login(self.owner)

        response = self.client.get(reverse("core:home"))

        self.assertContains(response, "favorite-button is-active")
        self.assertContains(response, 'aria-pressed="true"')

    def test_home_uses_featured_card_when_feed_has_four_listings(self):
        for index in range(3):
            Listing.objects.create(
                owner=self.owner,
                category=self.category,
                title=f"آگهی تازه {index}",
                description="توضیحات کافی برای نمایش در صفحه اصلی.",
                price=1_000_000 + index,
                city="تهران",
                status=Listing.Status.PUBLISHED,
                published_at=timezone.now(),
            )

        response = self.client.get(reverse("core:home"))

        self.assertContains(response, "listing-card--featured")
        self.assertEqual(len(response.context["latest_listings"]), 4)

    def test_home_shows_new_badge_for_recent_listing(self):
        response = self.client.get(reverse("core:home"))

        self.assertContains(response, "badge-new")
        self.assertContains(response, "تازه")

    def test_home_shows_only_published_listings(self):
        response = self.client.get(reverse("core:home"))

        ids = [listing.pk for listing in response.context["latest_listings"]]
        self.assertIn(self.published.pk, ids)
        self.assertNotIn(self.pending.pk, ids)

    def test_home_lists_active_categories(self):
        response = self.client.get(reverse("core:home"))

        categories = list(response.context["categories"])
        self.assertIn(self.category, categories)


class DesignSystemAssetTests(TestCase):
    def test_self_hosted_font_assets_exist(self):
        font_path = finders.find(
            "fonts/vazirmatn/Vazirmatn-Variable.woff2"
        )

        self.assertIsNotNone(font_path)
        self.assertGreater(Path(font_path).stat().st_size, 50_000)
        self.assertIsNotNone(
            finders.find("fonts/vazirmatn/OFL.txt")
        )

    def test_design_system_stylesheets_exist(self):
        for stylesheet in ("tokens.css", "app.css", "pages.css"):
            with self.subTest(stylesheet=stylesheet):
                self.assertIsNotNone(finders.find(f"css/{stylesheet}"))

    def test_css_does_not_load_external_fonts(self):
        for stylesheet in ("tokens.css", "app.css", "pages.css"):
            path = finders.find(f"css/{stylesheet}")
            content = Path(path).read_text(encoding="utf-8")
            self.assertNotIn("fonts.googleapis.com", content)
            self.assertNotIn("fonts.gstatic.com", content)

    def test_icon_sprite_and_favicon_exist(self):
        sprite_path = finders.find("icons/sprite.svg")
        favicon_path = finders.find("icons/favicon.svg")

        self.assertIsNotNone(sprite_path)
        self.assertIsNotNone(favicon_path)

        sprite = Path(sprite_path).read_text(encoding="utf-8")
        self.assertIn('id="icon-search"', sprite)
        self.assertIn('id="icon-heart"', sprite)

    def test_hero_webp_is_available_and_referenced(self):
        hero_path = finders.find("images/hero-neighborhood.webp")
        self.assertIsNotNone(hero_path)

        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "images/hero-neighborhood.webp")
        self.assertContains(response, 'rel="preload"')
        self.assertContains(response, 'fetchpriority="high"')

    def test_base_uses_local_design_system_and_brand(self):
        response = self.client.get(reverse("core:home"))

        self.assertContains(
            response,
            "fonts/vazirmatn/Vazirmatn-Variable.woff2",
        )
        self.assertContains(response, "css/tokens.css")
        self.assertContains(response, "css/app.css")
        self.assertContains(response, "css/pages.css")
        self.assertContains(response, "icons/favicon.svg")
        self.assertContains(response, "icons/sprite.svg")
        self.assertContains(response, "محله‌یار")
        self.assertContains(response, "بازار محله، نزدیک و قابل‌اعتماد")
        self.assertNotContains(response, "fonts.googleapis.com")

    def test_base_has_accessible_landmarks_and_skip_link(self):
        response = self.client.get(reverse("core:home"))

        self.assertContains(response, 'class="skip-link"')
        self.assertContains(response, 'id="main-content"')
        self.assertContains(response, 'aria-label="منوی اصلی"')
        self.assertContains(response, 'lang="fa"')
        self.assertContains(response, 'dir="rtl"')

    def test_interaction_assets_exist(self):
        for asset in (
            "js/listing-gallery.js",
            "js/form-media.js",
            "js/listing-map.js",
        ):
            with self.subTest(asset=asset):
                self.assertIsNotNone(finders.find(asset))

    def test_authenticated_header_exposes_account_menu(self):
        user = User.objects.create_user(
            login_id="+989127777777",
            phone="+989127777777",
            password="Str0ng-Pass!123",
            display_name="کاربر آزمایشی",
        )
        self.client.force_login(user)

        response = self.client.get(reverse("core:home"))

        self.assertContains(response, 'class="user-menu"')
        self.assertContains(response, "آگهی‌های من")
        self.assertContains(response, "خروج از حساب")
        self.assertContains(response, 'class="mobile-menu"')

    def test_brand_is_consistent_on_auth_pages(self):
        for url_name in ("accounts:login", "accounts:register"):
            with self.subTest(url_name=url_name):
                response = self.client.get(reverse(url_name))
                self.assertContains(response, "محله‌یار")
                self.assertNotContains(response, "بازار محلی |")


class EmptyHomeTests(TestCase):
    def test_home_renders_empty_states_without_data(self):
        response = self.client.get(reverse("core:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "هنوز دسته‌بندی‌ای فعال نشده است")
        self.assertContains(response, "اولین آگهی محله در راه است")
        self.assertNotContains(response, "listing-card--compact")
        self.assertNotContains(response, "listing-card--featured")


class TemplateFilterTests(TestCase):
    def test_persian_digits_and_price_format(self):
        self.assertEqual(fa_digits("2026"), "۲۰۲۶")
        self.assertEqual(
            fa_price("5,000,000 تومان"),
            "۵٬۰۰۰٬۰۰۰ تومان",
        )

    def test_category_icon_mapping(self):
        self.assertEqual(
            category_icon(Category(slug="real-estate")),
            "home",
        )
        self.assertEqual(
            category_icon(Category(slug="home-appliances")),
            "sofa",
        )
        self.assertEqual(category_icon(Category(slug="unknown")), "tag")

    def test_new_listing_filter_uses_seven_day_window(self):
        recent = Listing(published_at=timezone.now())
        old = Listing(
            published_at=timezone.now() - timedelta(days=8)
        )

        self.assertTrue(is_new_listing(recent))
        self.assertFalse(is_new_listing(old))


class ErrorPageTests(TestCase):
    @override_settings(DEBUG=False)
    def test_custom_404_page_renders(self):
        response = self.client.get("/this-page-does-not-exist/")

        self.assertEqual(response.status_code, 404)
        self.assertContains(
            response,
            "این صفحه در محله پیدا نشد",
            status_code=404,
        )
        self.assertContains(response, "صفحه اصلی", status_code=404)

    def test_custom_500_template_renders(self):
        request = RequestFactory().get("/")
        html = render_to_string("500.html", request=request)

        self.assertIn("مشکلی پیش آمد", html)
        self.assertIn("بازگشت به خانه", html)


class HealthCheckTests(TestCase):
    def test_health_endpoint_reports_database_ok(self):
        response = self.client.get(reverse("core:health"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"status": "ok", "database": "ok"},
        )
