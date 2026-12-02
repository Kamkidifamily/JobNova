from django.urls import path

from . import views

app_name = "jobsites"
urlpatterns = [
    path("", views.index, name="index"),
    path("links/add/", views.link_add, name="link_add"),
    path("links/<int:pk>/edit/", views.link_edit, name="link_edit"),
    path("links/<int:pk>/delete/", views.link_delete, name="link_delete"),
    path("links/<int:pk>/move/", views.link_move, name="link_move"),
    path("links/<int:pk>/open/", views.link_go, name="link_go"),
    path("categories/add/", views.cat_add, name="cat_add"),
    path("categories/<int:pk>/delete/", views.cat_delete, name="cat_delete"),
    path("add/", views.add, name="add"),
    path("<int:pk>/move/", views.site_move, name="site_move"),
    path("<int:pk>/scan/", views.scan, name="scan"),
    path("<int:pk>/delete/", views.delete, name="delete"),
    path("go/<int:pk>/", views.go, name="go"),
]