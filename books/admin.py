from django.contrib import admin

from .models import Book, BorrowRequest


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "isbn", "status", "owner")
    list_filter = ("status", "category", "listing_type")
    search_fields = ("title", "author", "isbn")


admin.site.register(BorrowRequest)
