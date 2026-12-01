from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.urls import reverse

from .validators import validate_isbn, validate_not_blank


class Book(models.Model):
    class Category(models.TextChoices):
        TEXTBOOK = "textbook", "Textbook"
        MANUAL = "manual", "Reference Manual"
        EXAM = "exam", "Exam Guide"
        NOTES = "notes", "Notes & Papers"
        OTHER = "other", "Other"

    class ListingType(models.TextChoices):
        LEND = "lend", "Lend"
        SWAP = "swap", "Swap"
        BOTH = "both", "Lend or Swap"

    class Condition(models.TextChoices):
        NEW = "new", "Like new"
        GOOD = "good", "Good"
        FAIR = "fair", "Fair"
        WORN = "worn", "Well-loved"

    class Status(models.TextChoices):
        AVAILABLE = "available", "Available"
        RESERVED = "reserved", "Reserved"
        BORROWED = "borrowed", "Borrowed"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="books")
    title = models.CharField(max_length=200, validators=[validate_not_blank])
    author = models.CharField(max_length=150, validators=[validate_not_blank])
    isbn = models.CharField(max_length=17, validators=[validate_isbn], help_text="ISBN-10 or ISBN-13, hyphens allowed.")
    edition = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(50)])
    copies = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(20)])
    subject = models.CharField(max_length=100, help_text="e.g. Operating Systems, Machine Learning")
    category = models.CharField(max_length=10, choices=Category.choices, default=Category.TEXTBOOK)
    listing_type = models.CharField(max_length=5, choices=ListingType.choices, default=ListingType.LEND)
    condition = models.CharField(max_length=5, choices=Condition.choices, default=Condition.GOOD)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.AVAILABLE)
    description = models.TextField(blank=True, max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["owner", "isbn"], name="unique_isbn_per_owner"),
        ]

    def __str__(self):
        return f"{self.title} ({self.owner})"

    def get_absolute_url(self):
        return reverse("book_detail", kwargs={"pk": self.pk})

    # ---- template helpers ------------------------------------------------
    @property
    def is_available(self):
        return self.status == self.Status.AVAILABLE

    @property
    def cover_hue(self):
        """Stable colour per title so every book gets its own 'cover'."""
        return sum(ord(c) for c in self.title) * 7 % 360

    @property
    def isbn_display(self):
        i = self.isbn
        return f"{i[:3]}-{i[3]}-{i[4:7]}-{i[7:12]}-{i[12]}" if len(i) == 13 else i

    @property
    def status_choices(self):
        return self.Status.choices

    def can_edit(self, user):
        return user.is_authenticated and (user.is_staff or user.pk == self.owner_id)


class BorrowRequest(models.Model):
    class Kind(models.TextChoices):
        BORROW = "borrow", "Borrow"
        SWAP = "swap", "Swap"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        DECLINED = "declined", "Declined"
        CANCELLED = "cancelled", "Cancelled"

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="requests")
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="book_requests")
    kind = models.CharField(max_length=6, choices=Kind.choices, default=Kind.BORROW)
    swap_offer = models.CharField(max_length=200, blank=True, help_text="The book you'd offer in exchange (swap only).")
    message = models.TextField(max_length=500)
    needed_until = models.DateField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["book", "requester"], condition=Q(status="pending"), name="one_pending_request_per_user"
            )
        ]

    def __str__(self):
        return f"{self.requester} -> {self.book} ({self.status})"
