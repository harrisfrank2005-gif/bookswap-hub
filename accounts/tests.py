import io

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image


def make_image(name="pic.png", fmt="PNG", size=(20, 20)):
    buf = io.BytesIO()
    Image.new("RGB", size, "red").save(buf, fmt)
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


@override_settings(MEDIA_ROOT="/tmp/bx_test_media")
class AccountTests(TestCase):
    def signup(self, **over):
        data = {"username": "carol", "email": "c@example.com",
                "password1": "Str0ng-pass-99", "password2": "Str0ng-pass-99"}
        data.update(over)
        return self.client.post(reverse("signup"), data)

    def test_signup_with_image(self):
        r = self.signup(profile_image=make_image())
        self.assertRedirects(r, reverse("book_list"))
        user = User.objects.get(username="carol")
        self.assertTrue(user.profile.image)

    def test_signup_without_image(self):
        self.signup()
        self.assertTrue(User.objects.filter(username="carol").exists())

    def test_duplicate_email_rejected(self):
        self.signup()
        self.client.logout()
        r = self.signup(username="dave")
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.filter(username="dave").exists())

    def test_bad_extension_rejected(self):
        bad = SimpleUploadedFile("evil.gif", b"GIF89a", content_type="image/gif")
        r = self.signup(profile_image=bad)
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.filter(username="carol").exists())

    def test_oversize_rejected(self):
        big = SimpleUploadedFile("big.png", b"0" * (3 * 1024 * 1024), content_type="image/png")
        r = self.signup(profile_image=big)
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.filter(username="carol").exists())

    def test_replace_and_remove_image(self):
        self.signup(profile_image=make_image("one.png"))
        user = User.objects.get(username="carol")
        old = user.profile.image.name
        self.client.post(reverse("profile"), {"image": make_image("two.png")})
        user.profile.refresh_from_db()
        self.assertNotEqual(user.profile.image.name, old)
        self.assertFalse(user.profile.image.storage.exists(old))
        self.client.post(reverse("remove_profile_image"))
        user.profile.refresh_from_db()
        self.assertFalse(user.profile.image)

    def test_login_logout(self):
        User.objects.create_user("erin", "e@example.com", "pass12345!")
        r = self.client.post(reverse("login"), {"username": "erin", "password": "pass12345!"})
        self.assertEqual(r.status_code, 302)
        r = self.client.post(reverse("logout"))
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.client.get(reverse("profile")).status_code, 302)
