
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.db.models import Q


class UserManager(BaseUserManager):
    use_in_migrations = True

    
    def create_user(self, login_id=None, password=None, **extra_fields):
        email = extra_fields.get("email")
        phone = extra_fields.get("phone")

        if not login_id:
            login_id = email or phone

        if not login_id:
            raise ValueError("ایمیل یا شماره موبایل الزامی است.")

        login_id = login_id.strip()
        if "@" in login_id:
            login_id = login_id.lower()

        if email:
            email = self.normalize_email(email.strip())
            extra_fields["email"] = email

        if phone:
            phone = phone.strip()
            extra_fields["phone"] = phone

        # اگر مدیر یا کد دیگری فقط شناسه ورود را داده باشد،
        # آن را به یکی از راه‌های تماس نیز اختصاص می‌دهیم.
        if not email and not phone:
            if "@" in login_id:
                extra_fields["email"] = login_id
            else:
                extra_fields["phone"] = login_id

        user = self.model(login_id=login_id, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, login_id=None, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("مدیر باید is_staff=True داشته باشد.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("مدیر باید is_superuser=True داشته باشد.")

        return self.create_user(login_id, password, **extra_fields)



class User(AbstractUser):
    username = None

    login_id = models.CharField(
        "شناسه ورود",
        max_length=254,
        unique=True,
    )
    email = models.EmailField(
        "ایمیل",
        unique=True,
        null=True,
        blank=True,
    )
    phone = models.CharField(
        "شماره موبایل",
        max_length=20,
        unique=True,
        null=True,
        blank=True,
    )
    display_name = models.CharField(
        "نام نمایشی",
        max_length=80,
        blank=True,
    )
    date_joined = models.DateTimeField(
        "تاریخ عضویت",
        auto_now_add=True,
    )

    USERNAME_FIELD = "login_id"
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        verbose_name = "کاربر"
        verbose_name_plural = "کاربران"
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(email__isnull=False)
                    | Q(phone__isnull=False)
                ),
                name="user_requires_email_or_phone",
            ),
        ]

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.strip().lower()
        if self.phone:
            self.phone = self.phone.strip()
        if self.login_id:
            self.login_id = (
                self.login_id.strip().lower()
                if "@" in self.login_id
                else self.login_id.strip()
            )
        super().save(*args, **kwargs)

    def __str__(self):
        return self.display_name or self.login_id
