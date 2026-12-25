from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import F, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from .audit import record
from .bookings import Conflict
from .identity import email_key, issue, throttle
from .models import Access, AuditEvent, Booking, Challenge, Company
from .permissions import AdminOnly
from .serializers import AccessSerializer, AuditSerializer, CompanySerializer


def rate_invites(request):
    return throttle("admin-invites", str(request.user.pk), 50)


def invited_email(value):
    normalized = email_key(serializers.EmailField().run_validation(value))
    from django.conf import settings

    if settings.MODE == "demo" and not normalized.endswith(".test"):
        raise serializers.ValidationError(
            {"email": "Use a fictional .test email in demonstration mode."}
        )
    return normalized


@api_view(["GET", "POST"])
@permission_classes([AdminOnly])
def companies(request):
    if request.method == "GET":
        return Response(CompanySerializer(Company.objects.all(), many=True).data)
    data = CompanySerializer(data=request.data)
    data.is_valid(raise_exception=True)
    try:
        with transaction.atomic():
            row = data.save()
            record(request.user, "company.created", f"company:{row.pk}")
    except IntegrityError as exc:
        raise Conflict("That company already exists.") from exc
    return Response(data.data, status=201)


@api_view(["PATCH"])
@permission_classes([AdminOnly])
def company_detail(request, pk):
    try:
        with transaction.atomic():
            row = get_object_or_404(Company.objects.select_for_update(), pk=pk)
            was_active = row.active
            data = CompanySerializer(row, data=request.data, partial=True)
            data.is_valid(raise_exception=True)
            row = data.save()
            if was_active and not row.active:
                Access.objects.filter(company=row).update(
                    generation=F("generation") + 1
                )
                Challenge.objects.filter(
                    access__company=row, consumed_at__isnull=True
                ).update(consumed_at=timezone.now())
            record(
                request.user, "company.updated", f"company:{row.pk}", active=row.active
            )
    except IntegrityError as exc:
        raise Conflict("That company name is already used.") from exc
    return Response(data.data)


class InviteInput(serializers.Serializer):
    company = serializers.IntegerField(min_value=1)
    email = serializers.EmailField(max_length=254)


class AccessInput(serializers.Serializer):
    active = serializers.BooleanField()


@api_view(["GET", "POST"])
@permission_classes([AdminOnly])
def invitations(request):
    if request.method == "GET":
        return Response(AccessSerializer(Access.objects.all(), many=True).data)
    if not rate_invites(request):
        return Response(
            {"detail": "Too many invitations. Try again later."}, status=429
        )
    data = InviteInput(data=request.data)
    data.is_valid(raise_exception=True)
    email = invited_email(data.validated_data["email"])
    try:
        with transaction.atomic():
            company = get_object_or_404(
                Company.objects.select_for_update(), pk=data.validated_data["company"]
            )
            if not company.active:
                raise Conflict("Reactivate the company before inviting a partner.")
            row = Access.objects.create(
                company=company,
                email=email,
                expires_at=timezone.now() + timedelta(hours=24),
            )
            issue(row, invitation=True)
            record(
                request.user, "access.invited", f"access:{row.pk}", company=company.pk
            )
    except IntegrityError as exc:
        raise Conflict(
            "This address already has an access record. Use Grant / resend on that row."
        ) from exc
    return Response(AccessSerializer(row).data, status=201)


@api_view(["PATCH"])
@permission_classes([AdminOnly])
def invitation_detail(request, pk):
    data = AccessInput(data=request.data)
    data.is_valid(raise_exception=True)
    active = data.validated_data["active"]
    if active and not rate_invites(request):
        return Response(
            {"detail": "Too many invitations. Try again later."}, status=429
        )
    with transaction.atomic():
        candidate = get_object_or_404(Access, pk=pk)
        company = Company.objects.select_for_update().get(pk=candidate.company_id)
        row = Access.objects.select_for_update().get(pk=pk)
        if active and not company.active:
            raise Conflict("Reactivate the company before granting partner access.")
        row.active = active
        row.generation += 1
        if active:
            row.expires_at = timezone.now() + timedelta(hours=24)
        row.save(update_fields=["active", "generation", "expires_at", "updated_at"])
        if active:
            issue(row, invitation=True)
        else:
            row.challenges.filter(consumed_at__isnull=True).update(
                consumed_at=timezone.now()
            )
        record(
            request.user,
            "access.granted" if active else "access.revoked",
            f"access:{row.pk}",
            company=row.company_id,
        )
    return Response(AccessSerializer(row).data)


@api_view(["GET"])
@permission_classes([AdminOnly])
def audit_events(request):
    items = AuditEvent.objects.select_related("actor")
    action = request.query_params.get("action", "")[:40]
    query = request.query_params.get("q", "")[:100].strip()
    if action:
        items = items.filter(action__icontains=action)
    if query:
        items = items.filter(
            Q(resource__icontains=query)
            | Q(action__icontains=query)
            | Q(actor__username__icontains=query)
        )
    return Response(AuditSerializer(items[:200], many=True).data)


@api_view(["GET"])
@permission_classes([AdminOnly])
def dashboard(request):
    from .map_views import booth_statuses
    from .models import Booth

    booths = booth_statuses(Booth.objects.all())
    bookings = Booking.objects.all()
    fair = request.query_params.get("fair")
    if fair:
        try:
            fair_id = int(fair)
            if not 1 <= fair_id <= 2**63 - 1:
                raise ValueError
        except ValueError:
            return Response({"detail": "Invalid fair identifier."}, status=400)
        booths = booths.filter(fair_id=fair_id)
        bookings = bookings.filter(booth__fair_id=fair_id)
    return Response(
        {
            "available": booths.filter(has_pending=False, has_confirmed=False).count(),
            "pending": bookings.filter(status=Booking.Status.PENDING).count(),
            "confirmed": bookings.filter(status=Booking.Status.CONFIRMED).count(),
            "booths": booths.count(),
        }
    )
