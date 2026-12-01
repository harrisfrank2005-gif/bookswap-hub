from django.conf import settings
from django.db import models

from .validators import validate_image_extension, validate_image_size


def profile_image_path(instance, filename):
    return f"profiles/user_{instance.user_id}/{filename}"


class Profile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    image = models.ImageField(
        upload_to=profile_image_path,
        blank=True,
        null=True,
        validators=[validate_image_extension, validate_image_size],
        help_text="JPG, PNG or WEBP, max 2 MB.",
    )

    def __str__(self):
        return f"Profile of {self.user.username}"
