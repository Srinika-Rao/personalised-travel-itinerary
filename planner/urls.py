from django.contrib import admin
from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="planner"),
    path("admin/", admin.site.urls),
]
