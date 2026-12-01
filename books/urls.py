from django.urls import path

from . import views

urlpatterns = [
    path("", views.book_list, name="book_list"),
    path("books/new/", views.book_create, name="book_create"),
    path("books/<int:pk>/", views.book_detail, name="book_detail"),
    path("books/<int:pk>/edit/", views.book_update, name="book_update"),
    path("books/<int:pk>/delete/", views.book_delete, name="book_delete"),
    path("books/<int:pk>/status/<str:new_status>/", views.book_set_status, name="book_set_status"),
    path("books/<int:pk>/request/", views.request_create, name="request_create"),
    path("requests/<int:pk>/<str:action>/", views.request_action, name="request_action"),
    path("dashboard/", views.dashboard, name="dashboard"),
]
