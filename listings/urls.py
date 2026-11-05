
from django.urls import path
from . import views

app_name = "listings"

urlpatterns = [
    path("", views.listing_list, name="list"),
    path("my/", views.my_listings, name="my_listings"),
    path("create/", views.listing_create, name="create"),

    # مسیرهای ویرایش و حذف باید قبل از مسیر جزئیات باشند
    path("<int:pk>/edit/", views.listing_edit, name="edit"),
    path("<int:pk>/delete/", views.listing_delete, name="delete"),

    path("my/favorites/", views.my_favorites, name="my_favorites"),
    path("<int:pk>/favorite/", views.toggle_favorite, name="toggle_favorite"),
    path("<int:pk>/report/", views.listing_report, name="report"),

    # مسیر جزئیات آگهی در انتها
    path("<int:pk>/<str:slug>/", views.listing_detail, name="detail"),
]
