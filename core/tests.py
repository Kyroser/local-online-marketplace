
from django.contrib.auth import get_user_model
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
