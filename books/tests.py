import datetime

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Book, BorrowRequest
from .validators import validate_isbn
from django.core.exceptions import ValidationError


def book_data(**over):
    data = {
        "title": "Operating System Concepts", "author": "Silberschatz", "isbn": "978-1-118-06333-0",
        "edition": 9, "copies": 2, "subject": "Operating Systems", "category": "textbook",
        "listing_type": "both", "condition": "good", "status": "available", "description": "Clean copy.",
    }
    data.update(over)
    return data


def make_book(owner, **over):
    d = book_data(**over)
    d["isbn"] = d["isbn"].replace("-", "")
    return Book.objects.create(owner=owner, **d)


class IsbnTests(TestCase):
    def test_valid(self):
        for v in ["9780262033848", "978-0-262-03384-8", "0-306-40615-2", "080442957X"]:
            validate_isbn(v)

    def test_invalid(self):
        for v in ["", "12345", "9780262033849", "0306406153", "97802620338AB", "abcdefghij"]:
            with self.assertRaises(ValidationError, msg=v):
                validate_isbn(v)


class BookCrudTests(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("alice", "a@example.com", "pass12345!")
        self.b = User.objects.create_user("bob", "b@example.com", "pass12345!")

    def login(self, name):
        self.client.login(username=name, password="pass12345!")

    def test_create_requires_login(self):
        self.assertEqual(self.client.get(reverse("book_create")).status_code, 302)

    def test_crud_flow_and_isbn_normalised(self):
        self.login("alice")
        r = self.client.post(reverse("book_create"), book_data())
        book = Book.objects.get()
        self.assertRedirects(r, book.get_absolute_url())
        self.assertEqual(book.isbn, "9781118063330")
        self.assertEqual(book.owner, self.a)
        self.client.post(reverse("book_update", args=[book.pk]), book_data(status="borrowed", title="OS Concepts"))
        book.refresh_from_db()
        self.assertEqual((book.status, book.title), ("borrowed", "OS Concepts"))
        self.client.post(reverse("book_delete", args=[book.pk]))
        self.assertEqual(Book.objects.count(), 0)

    def test_validation_rejects_bad_input(self):
        self.login("alice")
        bad = {
            "blank title": book_data(title="   "), "blank author": book_data(author=""),
            "bad isbn": book_data(isbn="123"), "bad checksum": book_data(isbn="9780262033849"),
            "edition 0": book_data(edition=0), "edition 99": book_data(edition=99),
            "copies 0": book_data(copies=0), "copies 21": book_data(copies=21),
            "bad status": book_data(status="stolen"), "bad category": book_data(category="comics"),
        }
        for label, data in bad.items():
            r = self.client.post(reverse("book_create"), data)
            self.assertEqual(r.status_code, 200, label)
            self.assertTrue(r.context["form"].errors, label)
        self.assertEqual(Book.objects.count(), 0)

    def test_duplicate_isbn_same_owner_rejected_other_owner_ok(self):
        make_book(self.a)
        self.login("alice")
        r = self.client.post(reverse("book_create"), book_data())
        self.assertIn("isbn", r.context["form"].errors)
        self.client.logout(); self.login("bob")
        self.client.post(reverse("book_create"), book_data())
        self.assertEqual(Book.objects.count(), 2)

    def test_owner_checks(self):
        book = make_book(self.a)
        self.login("bob")
        self.assertEqual(self.client.get(reverse("book_update", args=[book.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse("book_delete", args=[book.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse("book_set_status", args=[book.pk, "borrowed"])).status_code, 403)
        self.assertEqual(Book.objects.count(), 1)
        book.refresh_from_db(); self.assertEqual(book.status, "available")

    def test_quick_status_change(self):
        book = make_book(self.a)
        self.login("alice")
        self.client.post(reverse("book_set_status", args=[book.pk, "borrowed"]))
        book.refresh_from_db(); self.assertEqual(book.status, "borrowed")
        self.client.post(reverse("book_set_status", args=[book.pk, "nonsense"]))
        book.refresh_from_db(); self.assertEqual(book.status, "borrowed")


class PaginationTests(TestCase):
    def setUp(self):
        u = User.objects.create_user("alice", "a@example.com", "pass12345!")
        for i in range(14):
            make_book(u, title=f"Book {i}", isbn=f"9780000000{i:03d}")  # ORM does not run the checksum validator

    def test_pages(self):
        r = self.client.get(reverse("book_list"))
        self.assertEqual((len(r.context["page_obj"]), r.context["paginator"].num_pages), (6, 3))
        self.assertEqual(len(self.client.get(reverse("book_list") + "?page=3").context["page_obj"]), 2)
        self.assertEqual(self.client.get(reverse("book_list") + "?page=99").context["page_obj"].number, 3)
        r = self.client.get(reverse("book_list") + "?page=abc")
        self.assertEqual((r.status_code, r.context["page_obj"].number), (200, 1))

    def test_search_and_filters(self):
        r = self.client.get(reverse("book_list") + "?q=Book 13")
        self.assertEqual(len(r.context["page_obj"]), 1)
        r = self.client.get(reverse("book_list") + "?status=borrowed")
        self.assertEqual(len(r.context["page_obj"]), 0)
        self.assertContains(r, "No books match")


class RequestTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", "o@example.com", "pass12345!")
        self.req = User.objects.create_user("req", "r@example.com", "pass12345!")
        self.book = make_book(self.owner)
        self.future = (timezone.localdate() + datetime.timedelta(days=14)).isoformat()

    def data(self, **over):
        d = {"kind": "borrow", "swap_offer": "", "needed_until": self.future, "message": "Could I borrow it for exams?"}
        d.update(over)
        return d

    def send(self, **over):
        self.client.login(username="req", password="pass12345!")
        return self.client.post(reverse("request_create", args=[self.book.pk]), self.data(**over))

    def test_valid_request_and_accept_flow(self):
        self.send()
        req = BorrowRequest.objects.get()
        self.client.logout(); self.client.login(username="owner", password="pass12345!")
        self.client.post(reverse("request_action", args=[req.pk, "accept"]))
        req.refresh_from_db(); self.book.refresh_from_db()
        self.assertEqual((req.status, self.book.status), ("accepted", "reserved"))

    def test_validation(self):
        past = (timezone.localdate() - datetime.timedelta(days=1)).isoformat()
        far = (timezone.localdate() + datetime.timedelta(days=400)).isoformat()
        for label, over in {
            "past date": {"needed_until": past}, "too far": {"needed_until": far},
            "short msg": {"message": "hi"}, "swap without offer": {"kind": "swap"},
        }.items():
            self.assertEqual(self.send(**over).status_code, 200, label)
        self.assertEqual(BorrowRequest.objects.count(), 0)

    def test_integrity_rules(self):
        self.send(); self.send()  # second is a duplicate pending request
        self.assertEqual(BorrowRequest.objects.count(), 1)
        self.client.logout(); self.client.login(username="owner", password="pass12345!")
        self.client.post(reverse("request_create", args=[self.book.pk]), self.data())  # own book
        self.assertEqual(BorrowRequest.objects.count(), 1)
        self.book.status = "borrowed"; self.book.save()
        self.client.logout(); self.client.login(username="req", password="pass12345!")
        BorrowRequest.objects.all().delete()
        self.client.post(reverse("request_create", args=[self.book.pk]), self.data())  # unavailable
        self.assertEqual(BorrowRequest.objects.count(), 0)

    def test_only_owner_can_accept_and_requester_can_cancel(self):
        self.send(); req = BorrowRequest.objects.get()
        self.assertEqual(self.client.post(reverse("request_action", args=[req.pk, "accept"])).status_code, 403)
        self.client.post(reverse("request_action", args=[req.pk, "cancel"]))
        req.refresh_from_db(); self.assertEqual(req.status, "cancelled")

    def test_pages_render(self):
        self.client.login(username="req", password="pass12345!")
        self.assertContains(self.client.get(self.book.get_absolute_url()), "Request this book")
        self.assertContains(self.client.get(reverse("dashboard")), "My shelf")
        self.client.logout(); self.client.login(username="owner", password="pass12345!")
        self.assertContains(self.client.get(self.book.get_absolute_url()), "Owner controls")
