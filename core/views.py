from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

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


@require_GET
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError:
        return JsonResponse(
            {"status": "error", "database": "unavailable"},
            status=503,
        )

    return JsonResponse({"status": "ok", "database": "ok"})
