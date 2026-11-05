from .validators import validate_image
from django import forms
from django.core.exceptions import ValidationError

from .models import Category, Listing, ListingImage, ListingReport


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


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
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 6}),
            "price": forms.NumberInput(attrs={"min": 0}),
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
        for uploaded_file in self.cleaned_data.get("images", []):
            ListingImage.objects.create(
                listing=listing,
                image=uploaded_file,
                alt_text=listing.title[:150],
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
                    "rows": 4,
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