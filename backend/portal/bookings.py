from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import APIException, PermissionDenied

from .audit import record
from .models import Access, Booking, Booth, Company, Fair


class Conflict(APIException):
    status_code = 409
    default_detail = "The requested change conflicts with the current state."


def _booth(pk):
    return get_object_or_404(
        Booth.objects.select_for_update(of=("self",)).select_related("fair"), pk=pk
    )


def _available(booth):
    return not Booking.objects.filter(
        booth=booth, status=Booking.Status.CONFIRMED
    ).exists()


def open_request(actor, access, booth_id, note):
    try:
        with transaction.atomic():
            fair_id = get_object_or_404(Booth, pk=booth_id).fair_id
            # Match map edits' Fair -> Booth lock order while checking publication.
            fair = get_object_or_404(Fair.objects.select_for_update(), pk=fair_id)
            b = _booth(booth_id)
            if not fair.published:
                from rest_framework.exceptions import NotFound

                raise NotFound()
            active = (
                Access.objects.select_for_update(of=("self",))
                .filter(
                    pk=access.pk,
                    generation=access.generation,
                    active=True,
                    company__active=True,
                )
                .exists()
            )
            if not active:
                raise PermissionDenied("Company access was revoked.")
            if not _available(b):
                raise Conflict("This booth is already booked.")
            if Booking.objects.filter(
                booth=b, company_id=access.company_id, status=Booking.Status.PENDING
            ).exists():
                raise Conflict(
                    "Your company already has a pending request for this booth."
                )
            result = Booking.objects.create(
                booth=b, company_id=access.company_id, note=note
            )
            record(
                actor,
                "booking.requested",
                f"booking:{result.pk}",
                booth=b.pk,
                company=access.company_id,
            )
            return result
    except (Conflict, IntegrityError) as exc:
        record(actor, "booking.conflict", f"booth:{booth_id}", "blocked")
        if isinstance(exc, Conflict):
            raise
        raise Conflict() from exc


def _resolve(booth, actor, note, *, request_id=None, company_id=None, decline=False):
    with transaction.atomic():
        b = _booth(booth)
        now = timezone.now()
        if request_id is not None:
            target = get_object_or_404(Booking, pk=request_id, booth_id=booth)
            if target.status != Booking.Status.PENDING:
                raise Conflict("This booking has already been decided.")
            company_id = target.company_id
        else:
            target = None
        if not decline:
            company = get_object_or_404(Company, pk=company_id)
            if not company.active:
                raise Conflict("This company is inactive.")
            if not _available(b):
                raise Conflict("This booth is already booked.")
            # A direct reservation for the same company's pending request confirms that request.
            if target is None:
                target = Booking.objects.filter(
                    booth=b, company_id=company_id, status=Booking.Status.PENDING
                ).first()
        status = Booking.Status.DECLINED if decline else Booking.Status.CONFIRMED
        if target:
            target.status, target.decided_at, target.decision_note = status, now, note
            target.save(
                update_fields=["status", "decided_at", "decision_note", "updated_at"]
            )
        else:
            target = Booking.objects.create(
                booth=b,
                company_id=company_id,
                status=status,
                decided_at=now,
                decision_note=note,
            )
        action = (
            "booking.declined"
            if decline
            else "booking.approved"
            if request_id
            else "booking.reserved"
        )
        record(actor, action, f"booking:{target.pk}", booth=b.pk, company=company_id)
        if not decline:
            others = Booking.objects.filter(
                booth=b, status=Booking.Status.PENDING
            ).exclude(pk=target.pk)
            for row in others:
                row.status = Booking.Status.DECLINED
                row.decision_note = "Another request was confirmed for this booth."
                row.decided_at = now
                row.save(
                    update_fields=[
                        "status",
                        "decision_note",
                        "decided_at",
                        "updated_at",
                    ]
                )
                record(
                    actor,
                    "booking.auto_declined",
                    f"booking:{row.pk}",
                    booth=b.pk,
                    company=row.company_id,
                )
        return target


def resolve(booth, actor, note, **kwargs):
    try:
        return _resolve(booth, actor, note, **kwargs)
    except (Conflict, IntegrityError) as exc:
        record(actor, "booking.conflict", f"booth:{booth}", "blocked")
        if isinstance(exc, Conflict):
            raise
        raise Conflict("This booking conflicts with an existing reservation.") from exc
