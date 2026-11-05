
from django.shortcuts import render

from listings.models import Category, Listing


def home(request):
    categories = Category.objects.filter(is_active=True)

    latest_listings = (
        Listing.objects
        .filter(status=Listing.Status.PUBLISHED)
        .select_related("category")
        .prefetch_related("images")[:8]
    )

    return render(
        request,
        "core/home.html",
        {
            "categories": categories,
            "latest_listings": latest_listings,
        },
    )
