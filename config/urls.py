"""Enrutamiento raiz de ENTRE TABLAS | by Wood & Sweet."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("", include("app.urls")),
]

handler404 = "app.views.error_404_view"
handler500 = "app.views.error_500_view"
