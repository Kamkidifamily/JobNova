from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

urlpatterns = [
    path("", include("kn_ops.urls")),
    path("me/", include("knprofile.urls")),
    path("staff/", include("staffdesk.urls")),
    path("job-sites/", include("jobsites.urls")),
    path("admin/", admin.site.urls),
    path("", include("jobs.urls")),
]
if settings.HAS_ALLAUTH:
    urlpatterns.insert(1, path("accounts/", include("allauth.urls")))
else:
    from jobs import views as job_views
    urlpatterns += [
        path("accounts/login/", auth_views.LoginView.as_view(template_name="account/login_fallback.html"), name="account_login"),
        path("accounts/logout/", auth_views.LogoutView.as_view(), name="account_logout"),
        path("accounts/signup/", job_views.basic_signup, name="account_signup"),
        path("accounts/password/reset/", auth_views.PasswordResetView.as_view(template_name="account/password_reset.html"), name="account_reset_password"),
    ]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
