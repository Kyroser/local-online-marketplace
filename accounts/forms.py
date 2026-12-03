
import re

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

User = get_user_model()


class RegisterForm(forms.Form):
    identifier = forms.CharField(
        label="ایمیل یا شماره موبایل",
        max_length=254,
        widget=forms.TextInput(
            attrs={
                "autocomplete": "username",
                "placeholder": "مثلاً 09121234567 یا name@example.com",
            }
        ),
    )
    display_name = forms.CharField(
        label="نام نمایشی",
        max_length=80,
        widget=forms.TextInput(
            attrs={
                "autocomplete": "nickname",
                "autofocus": True,
                "placeholder": "نامی که در محله‌یار دیده می‌شود",
            }
        ),
    )
    password1 = forms.CharField(
        label="رمز عبور",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "new-password",
                "placeholder": "حداقل ۸ کاراکتر",
            }
        ),
    )
    password2 = forms.CharField(
        label="تکرار رمز عبور",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "new-password",
                "placeholder": "رمز عبور را دوباره وارد کن",
            }
        ),
    )

    def clean_identifier(self):
        value = self.cleaned_data["identifier"].strip()

        if "@" in value:
            value = value.lower()
            try:
                forms.EmailField().clean(value)
            except ValidationError:
                raise forms.ValidationError("ایمیل معتبر وارد کنید.")

            if User.objects.filter(email__iexact=value).exists():
                raise forms.ValidationError("این ایمیل قبلاً ثبت شده است.")

            if User.objects.filter(login_id__iexact=value).exists():
                raise forms.ValidationError("این شناسه قبلاً ثبت شده است.")

            self.identifier_type = "email"
            return value

        if value.startswith("0098"):
            value = "+" + value[2:]
        elif value.startswith("09") and len(value) == 11:
            value = "+98" + value[1:]
        elif value.startswith("98") and len(value) == 12:
            value = "+" + value

        if not re.fullmatch(r"\+989\d{9}", value):
            raise forms.ValidationError(
                "شماره موبایل معتبر وارد کنید؛ مانند 09121234567."
            )

        if User.objects.filter(phone=value).exists():
            raise forms.ValidationError("این شماره قبلاً ثبت شده است.")

        if User.objects.filter(login_id=value).exists():
            raise forms.ValidationError("این شناسه قبلاً ثبت شده است.")

        self.identifier_type = "phone"
        return value

    def clean(self):
        cleaned = super().clean()
        password1 = cleaned.get("password1")
        password2 = cleaned.get("password2")

        if password1 and password2 and password1 != password2:
            self.add_error("password2", "رمزهای عبور یکسان نیستند.")

        if password1:
            try:
                validate_password(password1)
            except ValidationError as exc:
                self.add_error("password1", exc)

        return cleaned

    def save(self):
        identifier = self.cleaned_data["identifier"]
        is_email = self.identifier_type == "email"

        user = User(
            login_id=identifier,
            email=identifier if is_email else None,
            phone=None if is_email else identifier,
            display_name=self.cleaned_data["display_name"].strip(),
        )
        user.set_password(self.cleaned_data["password1"])
        user.save()
        return user


class LoginForm(forms.Form):
    identifier = forms.CharField(
        label="ایمیل یا شماره موبایل",
        max_length=254,
        widget=forms.TextInput(
            attrs={
                "autocomplete": "username",
                "autofocus": True,
                "placeholder": "ایمیل یا شماره موبایل",
            }
        ),
    )
    password = forms.CharField(
        label="رمز عبور",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "current-password",
                "placeholder": "رمز عبور",
            }
        ),
    )

class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["display_name"]
        labels = {
            "display_name": "نام نمایشی",
        }
        widgets = {
            "display_name": forms.TextInput(
                attrs={
                    "autocomplete": "nickname",
                    "placeholder": "نامی که در سایت نمایش داده می‌شود",
                    "maxlength": "80",
                }
            ),
        }
