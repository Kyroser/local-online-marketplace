from django.shortcuts import render

from listings.selectors import active_categories, latest_published_listings


def home(request):
    categories = active_categories()
    latest_listings = latest_published_listings(user=request.user)
    hero_listings = latest_listings[:2]

    return render(
        request,
        "core/home.html",
        {
            "categories": categories,
            "latest_listings": latest_listings,
            "hero_listings": hero_listings,
        },
    )
