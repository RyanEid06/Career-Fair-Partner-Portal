import os
from pathlib import Path
from urllib.parse import urlsplit

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
LOCAL = os.environ.get("PORTAL_ENV", "local") == "local"
MODE = os.environ.get("PORTAL_MODE", "demo" if LOCAL else "entra")
if MODE not in {"demo", "entra"} or (not LOCAL and MODE == "demo"):
    raise ImproperlyConfigured("Demo authentication is permitted only in local mode.")
DEBUG = False
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY or (
    not LOCAL and (len(SECRET_KEY) < 50 or "demo" in SECRET_KEY.lower())
):
    raise ImproperlyConfigured(
        "Configure DJANGO_SECRET_KEY; use a strong random key outside local mode."
    )
ORIGIN = os.environ.get("PORTAL_ORIGIN", "http://127.0.0.1:5173").rstrip("/")
origin = urlsplit(ORIGIN)
if (
    origin.scheme not in {"http", "https"}
    or not origin.hostname
    or origin.path
    or origin.query
    or origin.fragment
    or origin.username
):
    raise ImproperlyConfigured(
        "PORTAL_ORIGIN must be an HTTP(S) origin without a path."
    )
if (LOCAL and MODE == "demo" and origin.hostname not in {"127.0.0.1", "localhost"}) or (
    not LOCAL and origin.scheme != "https"
):
    raise ImproperlyConfigured(
        "Use a loopback origin for demo; production requires HTTPS."
    )
ALLOWED_HOSTS = (
    ["127.0.0.1", "localhost", "backend", "testserver"] if LOCAL else [origin.hostname]
)
CSRF_TRUSTED_ORIGINS = [ORIGIN]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "rest_framework",
    "portal",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "portal.headers.ProtectResponse",
]
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("PGDATABASE", "career"),
        "USER": os.environ.get("PGUSER", "career"),
        "PASSWORD": os.environ.get("PGPASSWORD", ""),
        "HOST": os.environ.get("PGHOST", "127.0.0.1"),
        "PORT": os.environ.get("PGPORT", "55432"),
        "OPTIONS": {
            "sslmode": os.environ.get("PGSSLMODE", "prefer" if LOCAL else "verify-full")
        },
    }
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True
TIME_ZONE = "UTC"
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "no-referrer"
SECURE_CONTENT_TYPE_NOSNIFF = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = not LOCAL
SESSION_COOKIE_SAMESITE = CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 8 * 3600
SECURE_SSL_REDIRECT = not LOCAL
SECURE_HSTS_SECONDS = 0 if LOCAL else 31536000
if os.environ.get("PORTAL_TRUST_HTTPS_PROXY") == "1":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
DATA_UPLOAD_MAX_MEMORY_SIZE = 6 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 6 * 1024 * 1024
FILE_UPLOAD_TEMP_DIR = os.environ.get(
    "UPLOAD_TMP_DIR", str(BASE_DIR.parent / ".local" / "tmp")
)
MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT", BASE_DIR.parent / ".local" / "media"))
MAIL_DIR = Path(os.environ.get("MAIL_DIR", BASE_DIR.parent / ".local" / "mail"))
EMAIL_HOST = os.environ.get("EMAIL_HOST", "")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "1") == "1"
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_TIMEOUT = 8
DEFAULT_FROM_EMAIL = os.environ.get(
    "DEFAULT_FROM_EMAIL", "career-office@usek-demo.test"
)
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
ENTRA_TENANT_ID = os.environ.get("ENTRA_TENANT_ID", "").lower()
ENTRA_CLIENT_ID = os.environ.get("ENTRA_CLIENT_ID", "")
ENTRA_CLIENT_SECRET = os.environ.get("ENTRA_CLIENT_SECRET", "")
ENTRA_REDIRECT_URI = os.environ.get("ENTRA_REDIRECT_URI", "")
ENTRA_ADMIN_OBJECT_IDS = frozenset(
    x.strip().lower()
    for x in os.environ.get("ENTRA_ADMIN_OBJECT_IDS", "").split(",")
    if x.strip()
)
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication"
    ],
    "DEFAULT_PERMISSION_CLASSES": ["portal.permissions.PortalAccess"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "EXCEPTION_HANDLER": "portal.headers.handle_error",
}
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"safe": {"class": "logging.StreamHandler", "filters": ["redact"]}},
    "filters": {"redact": {"()": "portal.headers.SafeLog"}},
    "loggers": {
        "django.server": {"handlers": ["safe"], "level": "WARNING", "propagate": False},
        "django.request": {
            "handlers": ["safe"],
            "level": "WARNING",
            "propagate": False,
        },
        "django.security": {
            "handlers": ["safe"],
            "level": "WARNING",
            "propagate": False,
        },
        "portal": {"handlers": ["safe"], "level": "INFO", "propagate": False},
    },
}
