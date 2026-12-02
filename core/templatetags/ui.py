from datetime import timedelta

from django import template
from django.templatetags.static import static
from django.utils import timezone

register = template.Library()

PERSIAN_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")

CATEGORY_ICONS = {
    "real-estate": "home",
    "vehicles": "car",
    "cars": "car",
    "digital": "device",
    "tech": "device",
    "home-appliances": "sofa",
    "services": "services",
}


@register.inclusion_tag("partials/icon.html")
def ui_icon(name, css_class="icon", label=""):
    return {
        "name": name,
        "css_class": css_class,
        "label": label,
        "sprite_url": static("icons/sprite.svg"),
    }


@register.filter
def fa_digits(value):
    if value is None:
        return ""
    return str(value).translate(PERSIAN_DIGITS)


@register.filter
def fa_price(value):
    if value is None:
        return ""
    return fa_digits(str(value).replace(",", "٬"))


@register.filter
def category_icon(category):
    slug = getattr(category, "slug", category)
    return CATEGORY_ICONS.get(slug, "tag")


@register.filter
def relative_time(value):
    if value is None:
        return ""

    now = timezone.now()
    if value > now:
        return "همین حالا"

    seconds = (now - value).total_seconds()

    if seconds < 60:
        return "همین حالا"
    if seconds < 3600:
        return f"{fa_digits(int(seconds // 60))} دقیقه پیش"
    if seconds < 86400:
        return f"{fa_digits(int(seconds // 3600))} ساعت پیش"

    days = (now - value).days

    if days == 1:
        return "دیروز"
    if days < 30:
        return f"{fa_digits(days)} روز پیش"
    if days < 365:
        return f"{fa_digits(days // 30)} ماه پیش"
    return f"{fa_digits(days // 365)} سال پیش"


@register.filter
def is_new_listing(listing, days=7):
    value = getattr(listing, "published_at", None) or getattr(
        listing,
        "created_at",
        None,
    )

    if value is None:
        return False

    return value >= timezone.now() - timedelta(days=int(days))
