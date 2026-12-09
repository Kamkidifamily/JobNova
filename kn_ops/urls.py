from django.urls import path

from . import views

app_name = "kn_ops"
urlpatterns = [
    path("kn/job/lookup/", views.job_lookup, name="job_lookup"),
    path("kn/job/delete/", views.job_delete, name="job_delete"),
    path("kn/cv-parse/", views.cv_parse, name="cv_parse"),
    path("staff/", views.hub, name="hub"),
    path("staff/ops/maintenance/", views.maintenance, name="maintenance"),
    path("staff/ops/announce/", views.announce, name="announce"),
    path("staff/ops/clear-errors/", views.clear_errors, name="clear_errors"),
    path("status/", views.status, name="status"),
    path("health", views.healthz, name="health"),
    path("health/", views.healthz, name="health_slash"),
    path("healthz", views.healthz, name="healthz"),
]
