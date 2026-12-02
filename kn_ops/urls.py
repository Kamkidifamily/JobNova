from django.urls import path

from . import views

app_name = "kn_ops"
urlpatterns = [
    path("staff/", views.hub, name="hub"),
    path("staff/ops/maintenance/", views.maintenance, name="maintenance"),
    path("staff/ops/announce/", views.announce, name="announce"),
    path("staff/ops/clear-errors/", views.clear_errors, name="clear_errors"),
    path("status/", views.status, name="status"),
    path("healthz", views.healthz, name="healthz"),
]