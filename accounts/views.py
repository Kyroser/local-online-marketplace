
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from listings.models import Favorite, Listing

from .forms import LoginForm, ProfileForm, RegisterForm


def register_view(request):
    if request.user.is_authenticated:
        return redirect("core:home")

    form = RegisterForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(
            request,
            user,
            backend="accounts.backends.EmailOrPhoneBackend",
        )
        messages.success(request, "حساب کاربری شما ساخته شد.")
        return redirect("core:home")

    return render(
        request,
        "accounts/register.html",
        {"form": form},
    )


def login_view(request):
    if request.user.is_authenticated:
        return redirect("core:home")

    form = LoginForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        identifier = form.cleaned_data["identifier"].strip()
        password = form.cleaned_data["password"]

        user = authenticate(
            request,
            username=identifier,
            password=password,
        )

        if user is not None:
            login(request, user)
            next_url = request.POST.get("next", "")
            if next_url.startswith("/") and not next_url.startswith("//"):
                return redirect(next_url)
            return redirect("core:home")

        form.add_error(
            None,
            "اطلاعات ورود صحیح نیست یا حساب کاربری غیرفعال است.",
        )

    return render(
        request,
        "accounts/login.html",
        {
            "form": form,
            "next": request.POST.get("next") or request.GET.get("next", ""),
        },
    )


@login_required
@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "از حساب کاربری خارج شدید.")
    return redirect("core:home")

@login_required
def profile_view(request):
    if request.method == "POST":
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "پروفایل با موفقیت به‌روزرسانی شد.")
            return redirect("accounts:profile")
    else:
        form = ProfileForm(instance=request.user)

    listing_counts = Listing.objects.filter(owner=request.user).aggregate(
        total=Count("id"),
        published=Count(
            "id",
            filter=Q(status=Listing.Status.PUBLISHED),
        ),
        pending=Count(
            "id",
            filter=Q(status=Listing.Status.PENDING),
        ),
    )
    favorites_count = Favorite.objects.filter(
        user=request.user,
        listing__status=Listing.Status.PUBLISHED,
    ).count()

    return render(
        request,
        "accounts/profile.html",
        {
            "form": form,
            "listing_counts": listing_counts,
            "favorites_count": favorites_count,
        },
    )