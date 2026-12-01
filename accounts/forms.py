from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Profile
from .validators import validate_image_extension, validate_image_size


class SignupForm(UserCreationForm):
    email = forms.EmailField(required=True, help_text="Use your institute email.")
    profile_image = forms.ImageField(
        required=False,
        validators=[validate_image_extension, validate_image_size],
        help_text="Optional. JPG, PNG or WEBP, max 2 MB.",
        widget=forms.ClearableFileInput(attrs={"accept": ".jpg,.jpeg,.png,.webp"}),
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            profile, _ = Profile.objects.get_or_create(user=user)
            image = self.cleaned_data.get("profile_image")
            if image:
                profile.image = image
                profile.save()
        return user


class ProfileImageForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["image"]
        widgets = {
            "image": forms.FileInput(attrs={"accept": ".jpg,.jpeg,.png,.webp"}),
        }
        labels = {"image": "New profile image"}
