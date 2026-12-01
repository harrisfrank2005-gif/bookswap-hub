from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import ProfileImageForm, SignupForm
from .models import Profile


def signup(request):
    if request.user.is_authenticated:
        return redirect("book_list")
    if request.method == "POST":
        form = SignupForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Welcome, {user.username}! Your account is ready.")
            return redirect("book_list")
    else:
        form = SignupForm()
    return render(request, "registration/signup.html", {"form": form})


@login_required
def profile(request):
    profile_obj, _ = Profile.objects.get_or_create(user=request.user)
    if request.method == "POST":
        old_image = profile_obj.image.name if profile_obj.image else None
        form = ProfileImageForm(request.POST, request.FILES, instance=profile_obj)
        if form.is_valid():
            new_profile = form.save()
            # Remove the replaced file from disk so old uploads don't pile up
            if old_image and old_image != new_profile.image.name:
                new_profile.image.storage.delete(old_image)
            messages.success(request, "Profile image updated.")
            return redirect("profile")
    else:
        form = ProfileImageForm(instance=profile_obj)
    return render(request, "accounts/profile.html", {
        "form": form, "profile": profile_obj,
        "my_books": request.user.books.all()[:5],
    })


@login_required
def remove_profile_image(request):
    if request.method == "POST":
        profile_obj, _ = Profile.objects.get_or_create(user=request.user)
        if profile_obj.image:
            profile_obj.image.delete(save=True)
            messages.info(request, "Profile image removed.")
    return redirect("profile")
