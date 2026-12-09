import os
import importlib.util
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "dev-only-kazinova-secret-change-me")
DEBUG = os.getenv("DJANGO_DEBUG", "True").lower() == "true"
ALLOWED_HOSTS = [x.strip() for x in os.getenv("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",") if x.strip()]
CSRF_TRUSTED_ORIGINS = [x.strip() for x in os.getenv("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if x.strip()]

HAS_ALLAUTH = importlib.util.find_spec("allauth") is not None
HAS_WHITENOISE = importlib.util.find_spec("whitenoise") is not None
HAS_DATABASE_URL = importlib.util.find_spec("dj_database_url") is not None
HAS_STORAGES = importlib.util.find_spec("storages") is not None

INSTALLED_APPS = [
    "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles",
    "jobs.apps.JobsConfig",
]
if HAS_ALLAUTH:
    INSTALLED_APPS += [
        "django.contrib.sites", "allauth", "allauth.account", "allauth.socialaccount",
        "allauth.socialaccount.providers.google", "allauth.socialaccount.providers.apple",
        "allauth.socialaccount.providers.facebook", "allauth.socialaccount.providers.twitter_oauth2",
    ]
if HAS_STORAGES:
    INSTALLED_APPS.append("storages")
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware", "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware", "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware", "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
if HAS_WHITENOISE:
    MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")
if HAS_ALLAUTH:
    MIDDLEWARE.insert(MIDDLEWARE.index("django.contrib.messages.middleware.MessageMiddleware"), "allauth.account.middleware.AccountMiddleware")
ROOT_URLCONF = "kazinova.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"], "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request", "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages", "jobs.context_processors.user_preferences",
    ]},
}]
WSGI_APPLICATION = "kazinova.wsgi.application"
ASGI_APPLICATION = "kazinova.asgi.application"
if HAS_DATABASE_URL:
    import dj_database_url
    DATABASES = {"default": dj_database_url.config(default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}", conn_max_age=60, conn_health_checks=True)}
else:
    if os.getenv("DATABASE_URL"):
        raise RuntimeError("Install dj-database-url before using DATABASE_URL.")
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
AUTHENTICATION_BACKENDS = ["django.contrib.auth.backends.ModelBackend"]
if HAS_ALLAUTH:
    AUTHENTICATION_BACKENDS.append("allauth.account.auth_backends.AuthenticationBackend")
SITE_ID = int(os.getenv("SITE_ID", "1"))
ACCOUNT_LOGIN_METHODS = {"username", "email"}
ACCOUNT_SIGNUP_FIELDS = ["email*", "username*", "password1*", "password2*"]
ACCOUNT_EMAIL_VERIFICATION = "optional" if DEBUG else "mandatory"
ACCOUNT_SESSION_REMEMBER = True
ACCOUNT_LOGOUT_ON_GET = False
ACCOUNT_RATE_LIMITS = {"login": "10/m/ip", "login_failed": "5/5m/ip,5/5m/key", "signup": "5/h/ip", "reset_password": "5/h/ip"}
SOCIALACCOUNT_AUTO_SIGNUP = True
SOCIALACCOUNT_LOGIN_ON_GET = False
SOCIALACCOUNT_PROVIDERS = {
    "google": {"SCOPE": ["profile", "email"], "AUTH_PARAMS": {"access_type": "online"}},
    "facebook": {"METHOD": "oauth2", "SCOPE": ["email", "public_profile"]},
    "twitter_oauth2": {"SCOPE": ["tweet.read", "users.read", "offline.access"]},
}
LANGUAGE_CODE = "en-us"
TIME_ZONE = "Africa/Nairobi"
USE_I18N = True
USE_TZ = True
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage" if HAS_WHITENOISE else "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
if os.getenv("AWS_STORAGE_BUCKET_NAME"):
    if not HAS_STORAGES:
        raise RuntimeError("Install django-storages[s3] before using shared S3 media storage.")
    STORAGES["default"] = {"BACKEND": "storages.backends.s3.S3Storage"}
    AWS_STORAGE_BUCKET_NAME = os.environ["AWS_STORAGE_BUCKET_NAME"]
    AWS_S3_REGION_NAME = os.getenv("AWS_S3_REGION_NAME", "")
    AWS_QUERYSTRING_AUTH = True
    AWS_DEFAULT_ACL = None
    AWS_S3_FILE_OVERWRITE = False
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
EMAIL_BACKEND = os.getenv("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "KaziNova <no-reply@localhost>")
EMAIL_HOST = os.getenv("EMAIL_HOST", "")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "True").lower() == "true"
REDIS_URL = os.getenv("REDIS_URL", "")
if REDIS_URL:
    CACHES = {"default": {"BACKEND": "django_redis.cache.RedisCache", "LOCATION": REDIS_URL, "OPTIONS": {"CLIENT_CLASS": "django_redis.client.DefaultClient"}}}
    SESSION_ENGINE = "django.contrib.sessions.backends.cached_db"
else:
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "kazinova"}}
LOGIN_URL = "account_login"
LOGIN_REDIRECT_URL = "dashboard"
LOGOUT_REDIRECT_URL = "landing"
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = os.getenv("DJANGO_SECURE_SSL_REDIRECT", "False").lower() == "true"
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SECURE_HSTS_SECONDS = 0 if DEBUG else 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG
SECURE_HSTS_PRELOAD = not DEBUG
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_FROM_NUMBER = os.getenv("TWILIO_FROM_NUMBER", "")

# --- KaziNova social login fixes (Step 2) ---
SOCIALACCOUNT_LOGIN_ON_GET = True
SOCIALACCOUNT_AUTO_SIGNUP = True
SOCIALACCOUNT_EMAIL_AUTHENTICATION = True
SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = True
SOCIALACCOUNT_QUERY_EMAIL = True
SOCIALACCOUNT_PROVIDERS = globals().get("SOCIALACCOUNT_PROVIDERS", {})
_kn_google = SOCIALACCOUNT_PROVIDERS.setdefault("google", {})
_kn_google.setdefault("SCOPE", ["profile", "email"])
_kn_google.setdefault("AUTH_PARAMS", {"prompt": "select_account"})
_kn_google.setdefault("OAUTH_PKCE_ENABLED", True)
ACCOUNT_DEFAULT_HTTP_PROTOCOL = "http" if globals().get("DEBUG") else "https"
LOGIN_REDIRECT_URL = globals().get("LOGIN_REDIRECT_URL", "/")

# --- KaziNova Step 3 ---
INSTALLED_APPS = list(INSTALLED_APPS) + ["jobsites"]

# --- KaziNova Step 5: admin desk + email outbox ---
INSTALLED_APPS = list(INSTALLED_APPS) + ["staffdesk"]
_kn_eb = globals().get("EMAIL_BACKEND", "django.core.mail.backends.smtp.EmailBackend")
KN_REAL_EMAIL_BACKEND = _kn_eb if ("smtp" in _kn_eb and globals().get("EMAIL_HOST", "localhost") not in ("", "localhost", "127.0.0.1") and globals().get("EMAIL_HOST_USER")) else ""
EMAIL_BACKEND = "staffdesk.backends.OutboxBackend"

# --- KaziNova Step 7 ---
INSTALLED_APPS = list(INSTALLED_APPS) + ["knprofile"]

# --- KaziNova Step 8: control centre + site operations ---
INSTALLED_APPS = list(INSTALLED_APPS) + ["kn_ops"]
MIDDLEWARE = list(MIDDLEWARE) + ["kn_ops.middleware.OpsMiddleware"]
# Sign-in protection (django-allauth): slow down password guessing
ACCOUNT_RATE_LIMITS = {"login_failed": "5/5m/ip,5/5m/key", "signup": "20/h/ip", "reset_password": "5/h/ip,3/h/key"}
ACCOUNT_LOGIN_ATTEMPTS_LIMIT = 5
ACCOUNT_LOGIN_ATTEMPTS_TIMEOUT = 300

# --- KaziNova go-live: production settings (only active when the env vars are set) ---
import os as _kn_os
if _kn_os.environ.get("RENDER") or _kn_os.environ.get("KN_PRODUCTION"):
    DEBUG = _kn_os.environ.get("DJANGO_DEBUG", "False").lower() in ("1", "true", "yes")
    SECRET_KEY = _kn_os.environ["DJANGO_SECRET_KEY"]
    _hosts = [h.strip() for h in _kn_os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",") if h.strip()]
    _rh = _kn_os.environ.get("RENDER_EXTERNAL_HOSTNAME")
    if _rh:
        _hosts.append(_rh)
    ALLOWED_HOSTS = _hosts
    CSRF_TRUSTED_ORIGINS = ["https://" + h for h in _hosts]
    # Optional comma-separated custom-domain origins, for example https://kazinova.is-a.dev
    CSRF_TRUSTED_ORIGINS += [o.strip().rstrip("/") for o in _kn_os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]
    if _kn_os.environ.get("DATABASE_URL"):
        import dj_database_url
        DATABASES = {"default": dj_database_url.config(conn_max_age=600, ssl_require=True)}
    MIDDLEWARE = list(MIDDLEWARE)
    if "whitenoise.middleware.WhiteNoiseMiddleware" not in MIDDLEWARE:
        MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")
    STATIC_ROOT = BASE_DIR / "staticfiles"
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
    }
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
    X_FRAME_OPTIONS = "DENY"
    ACCOUNT_DEFAULT_HTTP_PROTOCOL = "https"
    ADMINS = [("KaziNova Admin", "mkidimwangi@gmail.com")]
    if _kn_os.environ.get("EMAIL_HOST"):
        KN_REAL_EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
        EMAIL_HOST = _kn_os.environ["EMAIL_HOST"]
        EMAIL_PORT = int(_kn_os.environ.get("EMAIL_PORT", "587"))
        EMAIL_USE_TLS = True
        EMAIL_HOST_USER = _kn_os.environ.get("EMAIL_HOST_USER", "")
        EMAIL_HOST_PASSWORD = _kn_os.environ.get("EMAIL_HOST_PASSWORD", "")
        DEFAULT_FROM_EMAIL = _kn_os.environ.get("DEFAULT_FROM_EMAIL", EMAIL_HOST_USER)
    LOGGING = {"version": 1, "disable_existing_loggers": False,
               "handlers": {"console": {"class": "logging.StreamHandler"}},
               "root": {"handlers": ["console"], "level": "WARNING"}}

# --- KaziNova Brevo email (HTTPS; works on Render free where SMTP is blocked) ---
import os as _kn_os2
if _kn_os2.environ.get("BREVO_API_KEY"):
    KN_REAL_EMAIL_BACKEND = "kn_mail.BrevoBackend"
    DEFAULT_FROM_EMAIL = _kn_os2.environ.get("DEFAULT_FROM_EMAIL", globals().get("DEFAULT_FROM_EMAIL", "KaziNova <mkidimwangi@gmail.com>"))
    SERVER_EMAIL = DEFAULT_FROM_EMAIL
    if "staffdesk" not in [a.split(".")[0] for a in INSTALLED_APPS]:
        EMAIL_BACKEND = "kn_mail.BrevoBackend"

# --- KaziNova: confirm a new email address before first sign-in in production ---
ACCOUNT_EMAIL_VERIFICATION = "optional" if DEBUG else "mandatory"
ACCOUNT_EMAIL_REQUIRED = True
ACCOUNT_LOGIN_ON_EMAIL_CONFIRMATION = True
ACCOUNT_EMAIL_SUBJECT_PREFIX = "[KaziNova] "

# --- KaziNova: friendly handling of duplicate sign-ups (no more error 500) ---
KN_BASE_ACCOUNT_ADAPTER = globals().get("ACCOUNT_ADAPTER", "allauth.account.adapter.DefaultAccountAdapter")
ACCOUNT_ADAPTER = "kn_ops.adapters.KnAccountAdapter"

# Analytics is intentionally not injected globally. This avoids a Clarity consent pop-up
# and prevents analytics requests until a future explicit account-level opt-in is built.
