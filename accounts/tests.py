
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()

STRONG_PASSWORD = "Str0ng-Pass!123"


class RegistrationTests(TestCase):
    def test_register_with_email_normalizes_and_logs_in(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "identifier": "Test@Example.COM",
                "display_name": "کاربر آزمایشی",
                "password1": STRONG_PASSWORD,
                "password2": STRONG_PASSWORD,
            },
        )

        self.assertRedirects(response, reverse("core:home"))
        user = User.objects.get()
        self.assertEqual(user.email, "test@example.com")
        self.assertEqual(user.login_id, "test@example.com")
        self.assertIsNone(user.phone)
        self.assertEqual(
            int(self.client.session["_auth_user_id"]),
            user.pk,
        )

    def test_register_with_phone_normalizes_number(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "identifier": "09121234567",
                "display_name": "کاربر موبایل",
                "password1": STRONG_PASSWORD,
                "password2": STRONG_PASSWORD,
            },
        )

        self.assertRedirects(response, reverse("core:home"))
        user = User.objects.get()
        self.assertEqual(user.phone, "+989121234567")
        self.assertEqual(user.login_id, "+989121234567")
        self.assertIsNone(user.email)

    def test_register_rejects_invalid_identifier(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "identifier": "not-an-email-or-phone",
                "display_name": "کاربر",
                "password1": STRONG_PASSWORD,
                "password2": STRONG_PASSWORD,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("identifier", response.context["form"].errors)
        self.assertEqual(User.objects.count(), 0)

    def test_register_rejects_duplicate_email_case_insensitive(self):
        User.objects.create_user(
            login_id="user@example.com",
            email="user@example.com",
            password=STRONG_PASSWORD,
        )

        response = self.client.post(
            reverse("accounts:register"),
            {
                "identifier": "USER@example.com",
                "display_name": "تکراری",
                "password1": STRONG_PASSWORD,
                "password2": STRONG_PASSWORD,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("identifier", response.context["form"].errors)
        self.assertEqual(User.objects.count(), 1)

    def test_register_rejects_duplicate_phone_with_other_format(self):
        User.objects.create_user(
            login_id="+989121234567",
            phone="+989121234567",
            password=STRONG_PASSWORD,
        )

        response = self.client.post(
            reverse("accounts:register"),
            {
                "identifier": "09121234567",
                "display_name": "تکراری",
                "password1": STRONG_PASSWORD,
                "password2": STRONG_PASSWORD,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("identifier", response.context["form"].errors)

    def test_register_rejects_password_mismatch(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "identifier": "user@example.com",
                "display_name": "کاربر",
                "password1": STRONG_PASSWORD,
                "password2": STRONG_PASSWORD + "x",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("password2", response.context["form"].errors)
        self.assertEqual(User.objects.count(), 0)

    def test_register_rejects_weak_password(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "identifier": "user@example.com",
                "display_name": "کاربر",
                "password1": "123456",
                "password2": "123456",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("password1", response.context["form"].errors)
        self.assertEqual(User.objects.count(), 0)


class LoginTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.phone_user = User.objects.create_user(
            login_id="+989121111111",
            phone="+989121111111",
            password=STRONG_PASSWORD,
            display_name="کاربر موبایل",
        )
        cls.email_user = User.objects.create_user(
            login_id="user@example.com",
            email="user@example.com",
            password=STRONG_PASSWORD,
            display_name="کاربر ایمیل",
        )

    def test_login_with_phone_accepts_common_formats(self):
        for identifier in ("09121111111", "00989121111111", "+989121111111"):
            with self.subTest(identifier=identifier):
                self.client.logout()
                response = self.client.post(
                    reverse("accounts:login"),
                    {
                        "identifier": identifier,
                        "password": STRONG_PASSWORD,
                    },
                )
                self.assertRedirects(response, reverse("core:home"))
                self.assertEqual(
                    int(self.client.session["_auth_user_id"]),
                    self.phone_user.pk,
                )

    def test_login_with_email_is_case_insensitive(self):
        response = self.client.post(
            reverse("accounts:login"),
            {
                "identifier": "USER@Example.com",
                "password": STRONG_PASSWORD,
            },
        )

        self.assertRedirects(response, reverse("core:home"))
        self.assertEqual(
            int(self.client.session["_auth_user_id"]),
            self.email_user.pk,
        )

    def test_login_rejects_wrong_password(self):
        response = self.client.post(
            reverse("accounts:login"),
            {
                "identifier": "user@example.com",
                "password": "Wrong-Pass!999",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertIn(
            "اطلاعات ورود صحیح نیست",
            response.context["form"].non_field_errors()[0],
        )

    def test_inactive_user_cannot_login(self):
        self.email_user.is_active = False
        self.email_user.save(update_fields=["is_active"])

        response = self.client.post(
            reverse("accounts:login"),
            {
                "identifier": "user@example.com",
                "password": STRONG_PASSWORD,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_safe_next_redirect(self):
        response = self.client.post(
            reverse("accounts:login") + "?next=/listings/my/",
            {
                "identifier": "user@example.com",
                "password": STRONG_PASSWORD,
                "next": "/listings/my/",
            },
        )

        self.assertRedirects(response, "/listings/my/")

    def test_login_ignores_external_next_redirect(self):
        response = self.client.post(
            reverse("accounts:login"),
            {
                "identifier": "user@example.com",
                "password": STRONG_PASSWORD,
                "next": "https://evil.example.com/",
            },
        )

        self.assertRedirects(response, reverse("core:home"))


class ProfileTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            login_id="user@example.com",
            email="user@example.com",
            password=STRONG_PASSWORD,
            display_name="نام قبلی",
        )

    def test_profile_requires_login(self):
        response = self.client.get(reverse("accounts:profile"))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

    def test_profile_updates_display_name(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("accounts:profile"),
            {"display_name": "نام جدید"},
        )

        self.assertRedirects(response, reverse("accounts:profile"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.display_name, "نام جدید")

    def test_logout_requires_post(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("accounts:logout"))

        self.assertEqual(response.status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)


class AuthPageDesignTests(TestCase):
    def test_login_form_has_password_toggle_and_autocomplete(self):
        response = self.client.get(reverse("accounts:login"))

        self.assertContains(response, "data-password-toggle")
        self.assertContains(response, 'autocomplete="username"')
        self.assertContains(response, 'autocomplete="current-password"')
        self.assertContains(response, "ورود به حساب")

    def test_register_form_has_password_toggle_and_autocomplete(self):
        response = self.client.get(reverse("accounts:register"))

        self.assertContains(response, "data-password-toggle")
        self.assertContains(response, 'autocomplete="username"')
        self.assertContains(response, 'autocomplete="new-password"')
        self.assertContains(response, "ساخت حساب کاربری")

    def test_invalid_login_preserves_next_value(self):
        response = self.client.post(
            reverse("accounts:login"),
            {
                "identifier": "user@example.com",
                "password": "wrong-password",
                "next": reverse("listings:create"),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'value="' + reverse("listings:create") + '"',
        )
