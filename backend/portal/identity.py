import hashlib
import json
import logging
import secrets
import time
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from .audit import record
from .models import Access, Challenge, RateBucket

log = logging.getLogger("portal.auth")
User = get_user_model()


def email_key(email):
    return email.strip().casefold()


def hashed(value):
    return hashlib.sha256(value.encode()).hexdigest()


@transaction.atomic
def throttle(scope, identity, limit, seconds=900):
    key = hashed(f"{scope}:{seconds}:{identity}")
    item, _ = RateBucket.objects.select_for_update().get_or_create(
        key=key, window=int(time.time()) // seconds
    )
    if item.count >= limit:
        return False
    item.count += 1
    item.save(update_fields=["count"])
    return True


def issue(access, *, invitation=False):
    token = secrets.token_urlsafe(32)
    now = timezone.now()
    Challenge.objects.filter(access=access, consumed_at__isnull=True).update(
        consumed_at=now
    )
    Challenge.objects.create(
        access=access,
        digest=hashed(token),
        expires_at=now
        + timedelta(hours=24 if invitation else 0, minutes=0 if invitation else 15),
    )
    email = access.email
    transaction.on_commit(lambda: dispatch(email, token, invitation))


def dispatch(email, token, invitation):
    url = f"{settings.ORIGIN}/verify#token={token}"
    subject = (
        "Use your Career Fair invitation"
        if invitation
        else "Sign in to the Career Fair Portal"
    )
    try:
        if settings.LOCAL and settings.MODE == "demo" and not settings.EMAIL_HOST:
            settings.MAIL_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
            path = settings.MAIL_DIR / f"{time.time_ns()}-{secrets.token_hex(6)}.json"
            with path.open("x", encoding="utf-8") as f:
                json.dump(
                    {
                        "to": email,
                        "subject": subject,
                        "url": url,
                        "sent": timezone.now().isoformat(),
                    },
                    f,
                )
        elif settings.EMAIL_HOST:
            send_mail(
                subject,
                f"Open this single-use link to continue: {url}",
                settings.DEFAULT_FROM_EMAIL,
                [email],
            )
        else:
            raise ValueError("Mail transport unavailable")
    except Exception:
        log.error("Could not deliver portal email")
        record(None, "email.delivery", outcome="failed")


def eligible(access, now):
    return (
        access
        and access.active
        and access.company.active
        and (not access.user_id or access.user.is_active)
        and (access.accepted_at or (access.expires_at and access.expires_at > now))
    )


@transaction.atomic
def consume(token):
    now = timezone.now()
    digest = hashed(token)
    candidate = (
        Challenge.objects.filter(digest=digest)
        .values_list("access_id", flat=True)
        .first()
    )
    if candidate is None:
        return None
    access = (
        Access.objects.select_for_update(of=("self",))
        .select_related("company")
        .get(pk=candidate)
    )
    item = Challenge.objects.filter(
        digest=digest, consumed_at__isnull=True, expires_at__gt=now
    ).first()
    if not eligible(access, now) or not item:
        return None
    item.consumed_at = now
    item.save(update_fields=["consumed_at"])
    new_user = access.user_id is None
    if new_user:
        user = User.objects.create_user(
            username=f"partner-{secrets.token_hex(16)}",
            password=None,
            email=access.email,
            first_name=access.company.name[:150],
        )
        access.user = user
    first_verification = not access.accepted_at or new_user
    if first_verification:
        access.accepted_at = now
        access.save(update_fields=["user", "accepted_at", "updated_at"])
        record(access.user, "access.verified", f"access:{access.pk}")
    return access
