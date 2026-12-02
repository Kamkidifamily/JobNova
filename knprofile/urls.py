from django.urls import path

from . import views

app_name = "knprofile"
urlpatterns = [
    path("", views.me, name="me"),
    path("password/", views.password, name="password"),
    path("export/", views.export, name="export"),
    path("delete/", views.delete, name="delete"),
    path("whoami/", views.whoami, name="whoami"),
]