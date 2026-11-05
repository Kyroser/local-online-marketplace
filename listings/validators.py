
from pathlib import Path

from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError


MAX_IMAGE_SIZE = 5 * 1024 * 1024
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}


def validate_image(image_file):
    if image_file.size > MAX_IMAGE_SIZE:
        raise ValidationError("حجم هر تصویر نباید بیشتر از ۵ مگابایت باشد.")

    extension = Path(image_file.name).suffix.lower()
    if extension not in {".jpg", ".jpeg", ".png", ".webp"}:
        raise ValidationError("فرمت تصویر باید JPG، PNG یا WebP باشد.")

    try:
        image_file.seek(0)

        with Image.open(image_file) as image:
            if image.format not in ALLOWED_FORMATS:
                raise ValidationError("فرمت واقعی تصویر معتبر نیست.")

            if image.width > 8000 or image.height > 8000:
                raise ValidationError("ابعاد تصویر بیش از حد مجاز است.")

            image.verify()

        image_file.seek(0)

    except (UnidentifiedImageError, OSError, ValueError):
        raise ValidationError("فایل انتخاب‌شده یک تصویر معتبر نیست.")
    finally:
        image_file.seek(0)
