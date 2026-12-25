import json
import logging
import secrets
from uuid import UUID

from authlib.integrations.django_client import OAuth
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.db import transaction
from django.http import Http404, HttpResponse, JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import redirect
from django.utils import timezone
from django.utils.html import format_html_join
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST
from rest_framework import serializers

from .audit import record
from .identity import consume, eligible, email_key, issue, throttle
from .models import Access
from .permissions import current_access, is_admin

log = logging.getLogger("portal.auth")
User = get_user_model()


def err(message, status):
    return JsonResponse({"detail": message}, status=status)


def data(request, fields):
    if request.content_type != "application/json":
        return None
    try:
        parsed = json.loads(request.body)
    except (ValueError, UnicodeError):
        return None
    if not isinstance(parsed, dict) or not all(
        isinstance(parsed.get(key), str) and 0 < len(parsed[key]) <= max_len
        for key, max_len in fields.items()
    ):
        return None
    return parsed


def public_session(request):
    access = current_access(request)
    if is_admin(request) or access:
        user = request.user
        value = dict(
            id=user.pk,
            name=user.get_full_name() or user.username,
            email=user.email,
            company_id=access.company_id if access else None,
            role="partner" if access else "admin",
        )
    else:
        value = None
    return {"csrfToken": get_token(request), "mode": settings.MODE, "user": value}


@require_GET
@ensure_csrf_cookie
def auth_session(request):
    return JsonResponse(public_session(request))


def ip(request):
    # Do not trust arbitrary forwarded headers. Set per-client rate limits at production ingress.
    return request.META.get("REMOTE_ADDR", "unknown")


@require_POST
@csrf_protect
def demo_login(request):
    if not settings.LOCAL or settings.MODE != "demo":
        raise Http404
    payload = data(request, {"username": 150, "password": 256})
    if payload is None:
        return err("Enter an administrator username and password.", 400)
    if not throttle("admin-ip", ip(request), 20) or not throttle(
        "admin-name", payload["username"].casefold(), 10
    ):
        return err("Too many attempts. Try again later.", 429)
    user = authenticate(
        request, username=payload["username"], password=payload["password"]
    )
    if not user or not user.is_staff or not user.username.startswith("demo-"):
        record(None, "sign_in.demo", outcome="denied")
        return err("Could not sign in with those credentials.", 403)
    login(request, user)
    request.session.update({"portal_role": "admin", "portal_provider": "demo"})
    record(user, "sign_in.demo")
    return JsonResponse(public_session(request))


@require_POST
@csrf_protect
def request_email(request):
    payload = data(request, {"email": 254})
    if payload is None:
        return err("Enter your approved company email.", 400)
    try:
        email = email_key(serializers.EmailField().run_validation(payload["email"]))
    except serializers.ValidationError:
        return err("Enter a valid email address.", 400)
    if not throttle("email-ip", ip(request), 20) or not throttle(
        "email-address", email, 5
    ):
        return err("Too many attempts. Try again later.", 429)
    with transaction.atomic():
        access = (
            Access.objects.select_for_update(of=("self",))
            .select_related("company")
            .filter(email=email)
            .first()
        )
        if eligible(access, timezone.now()):
            issue(access)
            record(None, "sign_in.email_requested", f"access:{access.pk}")
        else:
            record(None, "sign_in.email_requested", outcome="denied")
    return JsonResponse(
        {
            "detail": "If this address is authorized, a sign-in link will arrive shortly."
        },
        status=202,
    )


@require_POST
@csrf_protect
def verify_email(request):
    payload = data(request, {"token": 128})
    if not throttle("verify-ip", ip(request), 40):
        return err("Too many attempts. Try again later.", 429)
    access = consume(payload["token"]) if payload else None
    if not access:
        record(None, "sign_in.email", outcome="denied")
        return err(
            "The link is invalid, expired, already used, or access was revoked.", 400
        )
    login(request, access.user, backend="django.contrib.auth.backends.ModelBackend")
    request.session.update(
        {"portal_role": "partner", "portal_access_version": access.generation}
    )
    record(access.user, "sign_in.email", f"access:{access.pk}")
    return JsonResponse(public_session(request))


@require_POST
@csrf_protect
def sign_out(request):
    if request.user.is_authenticated:
        record(request.user, "sign_out")
    logout(request)
    return JsonResponse(public_session(request))


def entra_settings():
    try:
        tenant = str(UUID(settings.ENTRA_TENANT_ID))
        client = str(UUID(settings.ENTRA_CLIENT_ID))
        allowed = {str(UUID(item)) for item in settings.ENTRA_ADMIN_OBJECT_IDS}
    except ValueError:
        return None
    if (
        not settings.ENTRA_CLIENT_SECRET
        or not allowed
        or settings.ENTRA_REDIRECT_URI != f"{settings.ORIGIN}/api/auth/entra/callback/"
    ):
        return None
    return tenant, client, allowed


def entra_client():
    conf = entra_settings()
    if conf is None:
        return None
    tenant, client, _ = conf
    registry = OAuth()
    issuer = f"https://login.microsoftonline.com/{tenant}/v2.0"
    return registry.register(
        name="entra",
        client_id=client,
        client_secret=settings.ENTRA_CLIENT_SECRET,
        server_metadata_url=f"{issuer}/.well-known/openid-configuration",
        client_kwargs={
            "scope": "openid profile",
            "code_challenge_method": "S256",
            "timeout": 8,
        },
    )


def authorized_claims(info):
    conf = entra_settings()
    if conf is None:
        return False
    tenant, client, allowed = conf
    audience = info.get("aud")
    return (
        info.get("iss") == f"https://login.microsoftonline.com/{tenant}/v2.0"
        and (audience == client or audience == [client])
        and info.get("tid") == tenant
        and isinstance(info.get("oid"), str)
        and info["oid"].lower() in allowed
        and bool(info.get("sub"))
        and bool(info.get("nonce"))
    )


@require_GET
def entra_start(request):
    if settings.MODE != "entra":
        raise Http404
    if not throttle("entra-start", ip(request), 30):
        return err("Too many attempts. Try again later.", 429)
    client = entra_client()
    if client is None:
        return err(
            "Microsoft sign-in is not configured. Contact the Career Office.", 503
        )
    try:
        return client.authorize_redirect(
            request, settings.ENTRA_REDIRECT_URI, nonce=secrets.token_urlsafe(32)
        )
    except Exception:
        log.error("Could not start Entra sign-in")
        return err("Microsoft sign-in is temporarily unavailable.", 503)


@require_GET
def entra_callback(request):
    if settings.MODE != "entra":
        raise Http404
    if not throttle("entra-callback", ip(request), 30):
        return err("Too many attempts. Try again later.", 429)
    try:
        client = entra_client()
        token = client.authorize_access_token(request) if client else {}
        info = token.get("userinfo") or {}
        if not authorized_claims(info):
            raise ValueError("OIDC identity not allowlisted")
        oid = info["oid"].lower()
        user, _ = User.objects.get_or_create(
            username=f"entra-{info['tid']}-{oid}",
            defaults={"is_staff": True, "first_name": "Career Office"},
        )
        if not user.is_staff or not user.is_active:
            raise ValueError("Local role disabled")
        if user.has_usable_password():
            user.set_unusable_password()
            user.save(update_fields=["password"])
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        request.session.update(
            {
                "portal_role": "admin",
                "portal_provider": "entra",
                "portal_tid": info["tid"],
                "portal_oid": oid,
            }
        )
        record(user, "sign_in.entra")
        return redirect(settings.ORIGIN + "/")
    except Exception:
        record(None, "sign_in.entra", outcome="denied")
        return redirect(settings.ORIGIN + "/?auth_error=entra")


@require_GET
def demo_mail(request):
    if (
        not settings.LOCAL
        or settings.MODE != "demo"
        or settings.EMAIL_HOST
        or request.get_host().split(":")[0] not in {"127.0.0.1", "localhost", "backend"}
    ):
        raise Http404
    items = []
    for path in sorted(settings.MAIL_DIR.glob("*.json"), reverse=True)[:40]:
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
            if value["url"].startswith(f"{settings.ORIGIN}/verify#token="):
                items.append(value)
        except (OSError, ValueError, KeyError, TypeError):
            continue
    rows = format_html_join(
        "",
        '<li><strong>{}</strong><br>{} · {}<br><a href="{}">Open verification link</a></li>',
        ((v["subject"], v["to"], v["sent"], v["url"]) for v in items),
    )
    return HttpResponse(
        f"<!doctype html><html lang=en><meta charset=utf-8><title>Local test mailbox</title>"
        f"<h1>Local test mailbox</h1><p>Demonstration only. No real email was sent.</p>"
        f"<ul>{rows}</ul><p>Refresh this page after an invitation or a sign-in request.</p></html>"
    )
