from django.db.models import BooleanField, Count, Exists, F, OuterRef, Prefetch, Q, Value

from .models import Category, Favorite, Listing, ListingImage


def image_prefetch():
    return Prefetch(
        "images",
        queryset=ListingImage.objects.order_by("order", "id"),
    )


def published_listings():
    return (
        Listing.objects
        .filter(status=Listing.Status.PUBLISHED)
        .select_related("category")
        .prefetch_related(image_prefetch())
    )


def with_favorite_state(queryset, user):
    if user.is_authenticated:
        return queryset.annotate(
            is_favorited=Exists(
                Favorite.objects.filter(
                    user=user,
                    listing=OuterRef("pk"),
                )
            )
        )

    return queryset.annotate(
        is_favorited=Value(False, output_field=BooleanField())
    )


def active_categories():
    return (
        Category.objects
        .filter(is_active=True)
        .annotate(
            published_count=Count(
                "listings",
                filter=Q(listings__status=Listing.Status.PUBLISHED),
            )
        )
    )


def latest_published_listings(limit=8, user=None):
    queryset = (
        published_listings()
        .order_by(
            F("published_at").desc(nulls_last=True),
            "-created_at",
        )
    )

    if user is not None:
        queryset = with_favorite_state(queryset, user)

    return list(queryset[:limit])
