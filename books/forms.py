import datetime

from django import forms
from django.utils import timezone

from .models import Book, BorrowRequest
from .validators import normalize_isbn


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = [
            "title", "author", "isbn", "edition", "copies", "subject", "category",
            "listing_type", "condition", "status", "description",
        ]
        widgets = {
            "isbn": forms.TextInput(attrs={"placeholder": "978-0-262-03384-8", "maxlength": 17}),
            "edition": forms.NumberInput(attrs={"min": 1, "max": 50}),
            "copies": forms.NumberInput(attrs={"min": 1, "max": 20}),
            "description": forms.Textarea(attrs={"rows": 4, "maxlength": 1000}),
        }

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.owner = owner or getattr(self.instance, "owner", None)

    def clean_title(self):
        return " ".join(self.cleaned_data["title"].split())

    def clean_author(self):
        return " ".join(self.cleaned_data["author"].split())

    def clean_isbn(self):
        isbn = normalize_isbn(self.cleaned_data["isbn"])
        dupes = Book.objects.filter(owner=self.owner, isbn=isbn).exclude(pk=self.instance.pk)
        if self.owner and dupes.exists():
            raise forms.ValidationError("You have already listed a book with this ISBN. Increase its copies instead.")
        return isbn


class BorrowRequestForm(forms.ModelForm):
    class Meta:
        model = BorrowRequest
        fields = ["kind", "swap_offer", "needed_until", "message"]
        labels = {"kind": "I want to", "needed_until": "I need it until", "swap_offer": "Book I can offer"}
        widgets = {
            "needed_until": forms.DateInput(attrs={"type": "date"}),
            "message": forms.Textarea(attrs={"rows": 3, "minlength": 10, "maxlength": 500}),
        }

    def __init__(self, *args, book=None, requester=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.book = book
        self.requester = requester
        today = timezone.localdate()
        self.fields["needed_until"].widget.attrs["min"] = (today + datetime.timedelta(days=1)).isoformat()
        self.fields["needed_until"].widget.attrs["max"] = (today + datetime.timedelta(days=180)).isoformat()
        # Only offer the request types this listing actually allows
        if book and book.listing_type == Book.ListingType.LEND:
            self.fields["kind"].choices = [(BorrowRequest.Kind.BORROW, "Borrow")]
        elif book and book.listing_type == Book.ListingType.SWAP:
            self.fields["kind"].choices = [(BorrowRequest.Kind.SWAP, "Swap")]

    def clean_needed_until(self):
        date = self.cleaned_data["needed_until"]
        today = timezone.localdate()
        if date <= today:
            raise forms.ValidationError("Choose a date in the future.")
        if date > today + datetime.timedelta(days=180):
            raise forms.ValidationError("Requests can be at most 180 days ahead.")
        return date

    def clean_message(self):
        message = self.cleaned_data["message"].strip()
        if len(message) < 10:
            raise forms.ValidationError("Please write at least 10 characters.")
        return message

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("kind") == BorrowRequest.Kind.SWAP and not (cleaned.get("swap_offer") or "").strip():
            self.add_error("swap_offer", "Tell the owner which book you would swap.")
        if self.book:
            if self.book.owner_id == getattr(self.requester, "pk", None):
                raise forms.ValidationError("You cannot request your own book.")
            if not self.book.is_available:
                raise forms.ValidationError("This book is not available right now.")
            if BorrowRequest.objects.filter(
                book=self.book, requester=self.requester, status=BorrowRequest.Status.PENDING
            ).exists():
                raise forms.ValidationError("You already have a pending request for this book.")
        return cleaned
