from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from . import views

app_name = "staffdesk"
urlpatterns = [
    path("", views.overview, name="overview"),
    path("users/", views.users, name="users"),
    path("users/export.csv", views.export_csv, name="export"),
    path("users/<int:pk>/reset-link/", views.reset_link, name="reset_link"),
    path("users/<int:pk>/temp-password/", views.temp_password, name="temp_password"),
    path("users/<int:pk>/toggle/", views.toggle_active, name="toggle"),
    path("outbox/", views.outbox, name="outbox"),
    path("outbox/<int:pk>/", views.outbox_detail, name="outbox_detail"),
    path("reset/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(
        template_name="staffdesk/reset_confirm.html", success_url=reverse_lazy("staffdesk:reset_done")), name="reset_confirm"),
    path("reset/done/", auth_views.PasswordResetCompleteView.as_view(
        template_name="staffdesk/reset_done.html"), name="reset_done"),
]