from django.urls import path
from . import views

urlpatterns = [
    path("", views.landing, name="landing"),
    path("app/", views.dashboard, name="dashboard"),
    path("jobs/", views.job_list, name="job_list"),
    path("jobs/<int:pk>/", views.job_detail, name="job_detail"),
    path("jobs/<int:pk>/apply/", views.apply_redirect, name="apply_redirect"),
    path("pipeline/", views.pipeline, name="pipeline"),
    path("pipeline/<int:pk>/status/", views.update_status, name="update_status"),
    path("library/", views.library, name="library"),
    path("library/links/<int:pk>/delete/", views.delete_profile_link, name="delete_profile_link"),
    path("library/referees/<int:pk>/delete/", views.delete_referee, name="delete_referee"),
    path("library/documents/<int:pk>/", views.saved_document_detail, name="saved_document_detail"),
    path("library/documents/<int:pk>/download/", views.download_saved_document, name="download_saved_document"),
    path("library/documents/<int:pk>/delete/", views.delete_saved_document, name="delete_saved_document"),
    path("preferences/theme/", views.set_theme, name="set_theme"),
    path("studio/<int:pk>/", views.document_studio, name="document_studio"),
    path("studio/<int:pk>/save/", views.save_documents, name="save_documents"),
    path("sources/", views.sources, name="sources"),
    path("accounts/recover/sms/", views.sms_recovery_request, name="sms_recovery_request"),
    path("accounts/recover/sms/confirm/", views.sms_recovery_confirm, name="sms_recovery_confirm"),
]
