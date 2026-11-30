
from pathlib import Path

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from listings.models import Category, Listing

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
        pages_css_path = finders.find("css/pages.css")

        self.assertIsNotNone(hero_path)
        self.assertIn(
            "hero-neighborhood.webp",
            Path(pages_css_path).read_text(encoding="utf-8"),
        )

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
