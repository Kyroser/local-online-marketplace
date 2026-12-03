from django import forms
from django.core.exceptions import ValidationError

from .models import Category, Listing, ListingImage, ListingReport
from .validators import validate_image


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True

    def __init__(self, attrs=None):
        default_attrs = {
            "accept": "image/jpeg,image/png,image/webp",
            "data-image-input": "",
        }
        if attrs:
            default_attrs.update(attrs)
        super().__init__(default_attrs)


class MultipleFileField(forms.FileField):
    widget = MultipleFileInput

    def clean(self, data, initial=None):
        if not data:
            return []

        files = data if isinstance(data, (list, tuple)) else [data]
        cleaned_files = []

        for uploaded_file in files:
            cleaned_file = super().clean(uploaded_file, initial)
            validate_image(cleaned_file)
            cleaned_files.append(cleaned_file)

        return cleaned_files



class ListingForm(forms.ModelForm):
    images = MultipleFileField(
        label="تصاویر آگهی",
        required=False,
    )

    class Meta:
        model = Listing
        fields = (
            "category",
            "title",
            "description",
            "price",
            "is_negotiable",
            "city",
            "neighborhood",
            "latitude",
            "longitude",
        )
        widgets = {
            "category": forms.Select(),
            "title": forms.TextInput(
                attrs={
                    "placeholder": "مثلاً دوچرخه شهری سالم",
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "rows": 7,
                    "placeholder": "جزئیات کالا یا خدمت، وضعیت و شرایط را بنویس...",
                }
            ),
            "price": forms.NumberInput(
                attrs={
                    "min": 0,
                    "inputmode": "numeric",
                    "placeholder": "مبلغ به تومان",
                }
            ),
            "city": forms.TextInput(attrs={"placeholder": "مثلاً تهران"}),
            "neighborhood": forms.TextInput(
                attrs={"placeholder": "مثلاً ونک"}
            ),
            "latitude": forms.HiddenInput(),
            "longitude": forms.HiddenInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Category.objects.filter(
            is_active=True
        )
        self.fields["price"].required = False

    def clean_title(self):
        title = self.cleaned_data["title"].strip()

        if len(title) < 5:
            raise ValidationError("عنوان باید حداقل ۵ حرف داشته باشد.")

        return title

    def clean_description(self):
        description = self.cleaned_data["description"].strip()

        if len(description) < 20:
            raise ValidationError(
                "توضیحات آگهی باید حداقل ۲۰ حرف داشته باشد."
            )

        return description

    def clean_city(self):
        city = self.cleaned_data["city"].strip()

        if len(city) < 2:
            raise ValidationError("نام شهر معتبر وارد کنید.")

        return city

    def clean_neighborhood(self):
        return self.cleaned_data["neighborhood"].strip()

    def clean(self):
        cleaned = super().clean()

        if cleaned.get("is_negotiable"):
            cleaned["price"] = None

        # اگر کلیدهای مختصات اصلاً ارسال نشده باشند (مثلاً کلاینت ناقص)،
        # مقدار قبلی آگهی حفظ می‌شود. ارسال مقدار خالی عمداً پاک‌کردن است.
        if (
            self.instance.pk
            and "latitude" not in self.data
            and "longitude" not in self.data
        ):
            cleaned["latitude"] = self.instance.latitude
            cleaned["longitude"] = self.instance.longitude

        latitude = cleaned.get("latitude")
        longitude = cleaned.get("longitude")

        if (latitude is None) != (longitude is None):
            self.add_error(
                "latitude",
                "برای ثبت موقعیت، عرض و طول جغرافیایی هر دو الزامی است.",
            )

        uploads = cleaned.get("images", [])
        existing_count = (
            self.instance.images.count()
            if self.instance and self.instance.pk
            else 0
        )

        if existing_count + len(uploads) > 8:
            self.add_error(
                "images",
                "هر آگهی حداکثر می‌تواند ۸ تصویر داشته باشد.",
            )

        return cleaned

    def save(self, commit=True):
        listing = super().save(commit=False)

        # مالک و وضعیت از فرم کاربر گرفته نمی‌شوند.
        listing.status = Listing.Status.PENDING
        listing.rejection_reason = ""
        listing.published_at = None

        if commit:
            listing.save()
            self.save_m2m()
            self.save_images(listing)

        return listing

    def save_images(self, listing):
        existing_count = listing.images.count()

        for index, uploaded_file in enumerate(
            self.cleaned_data.get("images", [])
        ):
            ListingImage.objects.create(
                listing=listing,
                image=uploaded_file,
                alt_text=listing.title[:150],
                order=existing_count + index,
            )

class ListingReportForm(forms.ModelForm):
    class Meta:
        model = ListingReport
        fields = ("reason", "description")
        labels = {
            "reason": "دلیل گزارش",
            "description": "توضیحات تکمیلی",
        }
        widgets = {
            "reason": forms.Select(),
            "description": forms.Textarea(
                attrs={
                    "rows": 5,
                    "placeholder": "در صورت نیاز، جزئیات بیشتری بنویسید...",
                }
            ),
        }

    def clean_description(self):
        description = self.cleaned_data.get("description", "").strip()

        if len(description) > 1000:
            raise ValidationError(
                "توضیحات گزارش نمی‌تواند بیشتر از ۱۰۰۰ حرف باشد."
            )

        return description