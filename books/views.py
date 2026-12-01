from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db.models import Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render

from .forms import BookForm, BorrowRequestForm
from .models import Book, BorrowRequest


def book_list(request):
    """READ (catalog): search + filters + pagination."""
    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    status = request.GET.get("status", "")
    ltype = request.GET.get("type", "")

    books = Book.objects.select_related("owner")
    if q:
        books = books.filter(
            Q(title__icontains=q) | Q(author__icontains=q) | Q(subject__icontains=q) | Q(isbn__icontains=q.replace("-", ""))
        )
    if category in Book.Category.values:
        books = books.filter(category=category)
    if status in Book.Status.values:
        books = books.filter(status=status)
    if ltype in Book.ListingType.values:
        books = books.filter(listing_type=ltype)

    paginator = Paginator(books, settings.BOOKS_PER_PAGE)
    page_number = request.GET.get("page", 1)
    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
        messages.warning(request, "That page number isn't valid — showing page 1.")
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)
        messages.warning(request, f"Page {page_number} doesn't exist — showing the last page.")

    params = request.GET.copy()
    params.pop("page", None)
    chip_params = request.GET.copy()
    chip_params.pop("page", None)
    chip_params.pop("category", None)

    return render(request, "books/book_list.html", {
        "page_obj": page_obj, "paginator": paginator, "querystring": params.urlencode(),
        "chip_qs": chip_params.urlencode(),
        "q": q, "category": category, "status": status, "ltype": ltype,
        "categories": Book.Category.choices, "statuses": Book.Status.choices, "types": Book.ListingType.choices,
        "stats": {
            "total": Book.objects.count(),
            "available": Book.objects.filter(status=Book.Status.AVAILABLE).count(),
            "lenders": get_user_model().objects.filter(books__isnull=False).distinct().count(),
        },
    })


def book_detail(request, pk, request_form=None):
    """READ (single book) + borrow/swap request form + owner's incoming requests."""
    book = get_object_or_404(Book.objects.select_related("owner"), pk=pk)
    ctx = {"book": book}
    if request.user.is_authenticated and request.user != book.owner:
        ctx["request_form"] = request_form or BorrowRequestForm(book=book, requester=request.user)
        ctx["my_pending"] = book.requests.filter(requester=request.user, status="pending").first()
    if book.can_edit(request.user):
        ctx["incoming"] = book.requests.select_related("requester")
    return render(request, "books/book_detail.html", ctx)


@login_required
def book_create(request):
    """CREATE"""
    if request.method == "POST":
        form = BookForm(request.POST, owner=request.user)
        if form.is_valid():
            book = form.save(commit=False)
            book.owner = request.user
            book.save()
            messages.success(request, "Your book is now on the shelf!")
            return redirect(book)
    else:
        form = BookForm(owner=request.user)
    return render(request, "books/book_form.html", {"form": form, "action": "Add"})


@login_required
def book_update(request, pk):
    """UPDATE (owner or staff) — includes availability status."""
    book = get_object_or_404(Book, pk=pk)
    if not book.can_edit(request.user):
        return HttpResponseForbidden("You can only edit your own listings.")
    if request.method == "POST":
        form = BookForm(request.POST, instance=book)
        if form.is_valid():
            form.save()
            messages.success(request, "Listing updated.")
            return redirect(book)
    else:
        form = BookForm(instance=book)
    return render(request, "books/book_form.html", {"form": form, "action": "Update", "book": book})


@login_required
def book_delete(request, pk):
    """DELETE (owner or staff), confirmed with POST."""
    book = get_object_or_404(Book, pk=pk)
    if not book.can_edit(request.user):
        return HttpResponseForbidden("You can only delete your own listings.")
    if request.method == "POST":
        book.delete()
        messages.success(request, "Listing deleted.")
        return redirect("book_list")
    return render(request, "books/book_confirm_delete.html", {"book": book})


@login_required
def book_set_status(request, pk, new_status):
    """Owner quick action: mark Available / Reserved / Borrowed."""
    book = get_object_or_404(Book, pk=pk)
    if not book.can_edit(request.user):
        return HttpResponseForbidden("Only the owner can change availability.")
    if request.method == "POST" and new_status in Book.Status.values:
        book.status = new_status
        book.save(update_fields=["status", "updated_at"])
        messages.success(request, f"“{book.title}” is now {book.get_status_display().lower()}.")
    return redirect(request.POST.get("next") or book)


@login_required
def request_create(request, pk):
    """Borrow / swap inquiry form."""
    book = get_object_or_404(Book, pk=pk)
    if request.method != "POST":
        return redirect(book)
    form = BorrowRequestForm(request.POST, book=book, requester=request.user)
    if form.is_valid():
        req = form.save(commit=False)
        req.book, req.requester = book, request.user
        req.save()
        messages.success(request, f"Request sent to {book.owner.username}.")
        return redirect(book)
    return book_detail(request, pk, request_form=form)


@login_required
def request_action(request, pk, action):
    """Owner accepts/declines; requester cancels."""
    req = get_object_or_404(BorrowRequest.objects.select_related("book"), pk=pk)
    book = req.book
    if request.method == "POST" and req.status == BorrowRequest.Status.PENDING:
        if action in ("accept", "decline") and book.can_edit(request.user):
            if action == "accept":
                if not book.is_available:
                    messages.error(request, "This book is no longer available, so it can't be accepted.")
                    return redirect("dashboard")
                req.status = BorrowRequest.Status.ACCEPTED
                book.status = Book.Status.RESERVED
                book.save(update_fields=["status", "updated_at"])
                messages.success(request, "Request accepted — the book is now reserved.")
            else:
                req.status = BorrowRequest.Status.DECLINED
                messages.info(request, "Request declined.")
            req.save(update_fields=["status"])
        elif action == "cancel" and req.requester_id == request.user.id:
            req.status = BorrowRequest.Status.CANCELLED
            req.save(update_fields=["status"])
            messages.info(request, "Request cancelled.")
        else:
            return HttpResponseForbidden("You can't do that.")
    return redirect("dashboard")


@login_required
def dashboard(request):
    """My shelf, requests I received, requests I sent."""
    return render(request, "books/dashboard.html", {
        "my_books": request.user.books.all(),
        "incoming": BorrowRequest.objects.filter(book__owner=request.user).select_related("book", "requester"),
        "outgoing": request.user.book_requests.select_related("book", "book__owner"),
    })
