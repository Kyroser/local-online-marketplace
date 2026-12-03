
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Count, F, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .forms import ListingForm, ListingReportForm
from .models import Category, Listing, Favorite, ListingReport
from .selectors import published_listings, with_favorite_state


def listing_list(request):
    listings = with_favorite_state(
        published_listings(),
        request.user,
    )

    # جست‌وجوی عنوان، توضیحات و محل آگهی
    query = request.GET.get("q", "").strip()
    if query:
        listings = listings.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(city__icontains=query)
            | Q(neighborhood__icontains=query)
        )

    # فیلتر شهر
    city = request.GET.get("city", "").strip()
    if city:
        listings = listings.filter(city__icontains=city)

    # فیلتر دسته‌بندی
    category_slug = request.GET.get("category", "").strip()
    if category_slug:
        listings = listings.filter(category__slug=category_slug)

    # فیلتر قیمت
    min_price = request.GET.get("min_price", "").strip()
    max_price = request.GET.get("max_price", "").strip()

    if min_price:
        try:
            min_value = int(min_price)
            if min_value >= 0:
                listings = listings.filter(price__gte=min_value)
        except (ValueError, TypeError):
            min_price = ""

    if max_price:
        try:
            max_value = int(max_price)
            if max_value >= 0:
                listings = listings.filter(price__lte=max_value)
        except (ValueError, TypeError):
            max_price = ""

    # مرتب‌سازی
    sort = request.GET.get("sort", "newest")

    if sort == "price_asc":
        listings = listings.order_by(
            F("price").asc(nulls_last=True),
            "-created_at",
        )
    elif sort == "price_desc":
        listings = listings.order_by(
            F("price").desc(nulls_last=True),
            "-created_at",
        )
    else:
        sort = "newest"
        listings = listings.order_by("-created_at")

    categories = Category.objects.filter(is_active=True)

    paginator = Paginator(listings, 12)
    page_obj = paginator.get_page(request.GET.get("page"))

    map_listings = [
        {
            "id": listing.pk,
            "title": listing.title,
            "url": reverse(
                "listings:detail",
                args=[listing.pk, listing.slug],
            ),
            "lat": float(listing.latitude),
            "lng": float(listing.longitude),
            "price": listing.display_price,
        }
        for listing in page_obj.object_list
        if listing.latitude is not None and listing.longitude is not None
    ]

    return render(
        request,
        "listings/list.html",
        {
            "page_obj": page_obj,
            "listings": page_obj.object_list,
            "categories": categories,
            "query": query,
            "city": city,
            "category_slug": category_slug,
            "min_price": min_price,
            "max_price": max_price,
            "sort": sort,
            "map_listings": map_listings,
        },
    )


def listing_detail(request, pk, slug):
    listing = get_object_or_404(
        Listing.objects.select_related("category", "owner").prefetch_related(
            "images"
        ),
        pk=pk,
        slug=slug,
    )

    if listing.status != Listing.Status.PUBLISHED:
        if not (
            request.user.is_authenticated
            and (
                request.user.pk == listing.owner_id
                or request.user.is_staff
            )
        ):
            raise Http404("آگهی پیدا نشد.")

    similar_listings = with_favorite_state(
        published_listings()
        .filter(
            category=listing.category,
            city=listing.city,
        )
        .exclude(pk=listing.pk),
        request.user,
    ).order_by("-created_at")[:4]

    is_favorited = False
    if request.user.is_authenticated:
        is_favorited = Favorite.objects.filter(
            user=request.user,
            listing=listing,
        ).exists()

    seller_published_count = Listing.objects.filter(
        owner=listing.owner,
        status=Listing.Status.PUBLISHED,
    ).count()

    return render(
        request,
        "listings/detail.html",
        {
            "listing": listing,
            "similar_listings": similar_listings,
            "is_favorited": is_favorited,
            "seller_published_count": seller_published_count,
            "has_images": bool(listing.images.all()),
        },
    )

@login_required
def listing_report(request, pk):
    listing = get_object_or_404(
        Listing.objects.prefetch_related("images"),
        pk=pk,
        status=Listing.Status.PUBLISHED,
    )

    if listing.owner_id == request.user.pk:
        messages.info(request, "امکان گزارش آگهی خودتان وجود ندارد.")
        return redirect(
            "listings:detail",
            pk=listing.pk,
            slug=listing.slug,
        )

    # جلوگیری از گزارش مجدد توسط همان کاربر
    already_reported = ListingReport.objects.filter(
        user=request.user,
        listing=listing,
    ).exists()

    if already_reported:
        messages.info(
            request,
            "شما قبلاً این آگهی را گزارش کرده‌اید.",
        )
        return redirect(
            "listings:detail",
            pk=listing.pk,
            slug=listing.slug,
        )

    form = ListingReportForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        report = form.save(commit=False)
        report.user = request.user
        report.listing = listing
        report.status = ListingReport.Status.PENDING

        try:
            with transaction.atomic():
                report.save()
        except IntegrityError:
            messages.info(
                request,
                "شما قبلاً این آگهی را گزارش کرده‌اید.",
            )
        else:
            messages.success(
                request,
                "گزارش شما با موفقیت ثبت شد و پس از بررسی مدیر رسیدگی خواهد شد.",
            )

        return redirect(
            "listings:detail",
            pk=listing.pk,
            slug=listing.slug,
        )

    return render(
        request,
        "listings/report_form.html",
        {
            "form": form,
            "listing": listing,
            "page_title": "گزارش تخلف آگهی",
        },
    )

@login_required
def listing_create(request):
    form = ListingForm(
        request.POST or None,
        request.FILES or None,
    )

    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            listing = form.save(commit=False)
            listing.owner = request.user
            listing.save()
            form.save_images(listing)

        messages.success(
            request,
            "آگهی ثبت شد و پس از بررسی مدیر منتشر خواهد شد.",
        )
        return redirect("listings:my_listings")

    return render(
        request,
        "listings/form.html",
        {"form": form, "page_title": "ثبت آگهی جدید"},
    )


@login_required
def listing_edit(request, pk):
    listing = get_object_or_404(
        Listing,
        pk=pk,
        owner=request.user,
    )

    form = ListingForm(
        request.POST or None,
        request.FILES or None,
        instance=listing,
    )

    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            updated_listing = form.save(commit=False)
            updated_listing.owner = request.user
            updated_listing.save()
            form.save_images(updated_listing)

        messages.success(
            request,
            "تغییرات ذخیره شد و برای تأیید دوباره ارسال شد.",
        )
        return redirect("listings:my_listings")

    return render(
        request,
        "listings/form.html",
        {
            "form": form,
            "listing": listing,
            "page_title": "ویرایش آگهی",
        },
    )


@login_required
@require_POST
def listing_delete(request, pk):
    listing = get_object_or_404(
        Listing,
        pk=pk,
        owner=request.user,
    )

    listing.delete()
    messages.success(request, "آگهی حذف شد.")
    return redirect("listings:my_listings")


@login_required
def my_listings(request):
    base_listings = Listing.objects.filter(owner=request.user)
    counts = base_listings.aggregate(
        total=Count("id"),
        published=Count(
            "id",
            filter=Q(status=Listing.Status.PUBLISHED),
        ),
        pending=Count(
            "id",
            filter=Q(status=Listing.Status.PENDING),
        ),
        rejected=Count(
            "id",
            filter=Q(status=Listing.Status.REJECTED),
        ),
        draft=Count(
            "id",
            filter=Q(status=Listing.Status.DRAFT),
        ),
    )

    status_filter = request.GET.get("status", "")
    valid_statuses = {value for value, _label in Listing.Status.choices}
    if status_filter not in valid_statuses:
        status_filter = ""

    listings = (
        base_listings
        .select_related("category")
        .prefetch_related("images")
    )
    if status_filter:
        listings = listings.filter(status=status_filter)

    listings = with_favorite_state(listings, request.user)

    paginator = Paginator(listings, 12)
    page_obj = paginator.get_page(request.GET.get("page"))

    favorites_count = Favorite.objects.filter(
        user=request.user,
        listing__status=Listing.Status.PUBLISHED,
    ).count()

    return render(
        request,
        "listings/my_listings.html",
        {
            "page_obj": page_obj,
            "counts": counts,
            "favorites_count": favorites_count,
            "status_filter": status_filter,
            "status_choices": Listing.Status.choices,
        },
    )


@login_required
@require_POST
def toggle_favorite(request, pk):
    listing = get_object_or_404(
        Listing,
        pk=pk,
        status=Listing.Status.PUBLISHED,
    )

    favorite = Favorite.objects.filter(
        user=request.user,
        listing=listing,
    )

    if favorite.exists():
        favorite.delete()
        messages.success(request, "آگهی از علاقه‌مندی‌ها حذف شد.")
    else:
        Favorite.objects.create(
            user=request.user,
            listing=listing,
        )
        messages.success(request, "آگهی به علاقه‌مندی‌ها اضافه شد.")

    next_url = request.POST.get("next", "")
    if next_url.startswith("/") and not next_url.startswith("//"):
        return redirect(next_url)

    return redirect("listings:detail", pk=listing.pk, slug=listing.slug)


@login_required
def my_favorites(request):
    favorites = (
        Favorite.objects
        .filter(user=request.user, listing__status=Listing.Status.PUBLISHED)
        .select_related("listing", "listing__category", "listing__owner")
        .prefetch_related("listing__images")
    )

    paginator = Paginator(favorites, 12)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "listings/favorites.html",
        {
            "page_obj": page_obj,
            "favorites": page_obj.object_list,
        },
    )
