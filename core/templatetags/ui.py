from django import template
from django.templatetags.static import static

register = template.Library()


@register.inclusion_tag("partials/icon.html")
def ui_icon(name, css_class="icon", label=""):
    return {
        "name": name,
        "css_class": css_class,
        "label": label,
        "sprite_url": static("icons/sprite.svg"),
    }
