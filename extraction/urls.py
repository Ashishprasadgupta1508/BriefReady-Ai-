from django.urls import path

from .views import extract_view, health

urlpatterns = [
    path("health/", health, name="health"),
    path("api/extract/", extract_view, name="extract"),
]