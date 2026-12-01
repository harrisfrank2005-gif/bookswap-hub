import re

from django.core.exceptions import ValidationError


def normalize_isbn(value):
    return re.sub(r"[\s-]", "", value or "").upper()


def validate_isbn(value):
    """Accepts ISBN-10 or ISBN-13 (hyphens/spaces allowed) and verifies the check digit."""
    isbn = normalize_isbn(value)
    if len(isbn) == 10:
        if not re.fullmatch(r"\d{9}[\dX]", isbn):
            raise ValidationError("ISBN-10 must be 9 digits followed by a digit or 'X'.")
        total = sum((10 - i) * (10 if c == "X" else int(c)) for i, c in enumerate(isbn))
        if total % 11 != 0:
            raise ValidationError("This ISBN-10 has an invalid check digit.")
    elif len(isbn) == 13:
        if not isbn.isdigit():
            raise ValidationError("ISBN-13 must contain digits only.")
        total = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(isbn))
        if total % 10 != 0:
            raise ValidationError("This ISBN-13 has an invalid check digit.")
    else:
        raise ValidationError("Enter a valid ISBN-10 or ISBN-13 (10 or 13 digits).")


def validate_not_blank(value):
    if not value or not value.strip():
        raise ValidationError("This field cannot be blank or only spaces.")
