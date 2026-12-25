from django.conf import settings
from django.db import models
from django.db.models import Q


class Timestamped(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Company(Timestamped):
    name = models.CharField(max_length=140, unique=True)
    contact = models.EmailField(blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name", "pk"]


class Access(Timestamped):
    company = models.ForeignKey(
        Company, on_delete=models.PROTECT, related_name="access"
    )
    email = models.EmailField(unique=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT
    )
    active = models.BooleanField(default=True)
    generation = models.PositiveIntegerField(default=0)
    accepted_at = models.DateTimeField(null=True)
    expires_at = models.DateTimeField(null=True)

    class Meta:
        ordering = ["-created_at", "-pk"]


class Challenge(models.Model):
    access = models.ForeignKey(
        Access, on_delete=models.CASCADE, related_name="challenges"
    )
    digest = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField(db_index=True)
    consumed_at = models.DateTimeField(null=True)


class RateBucket(models.Model):
    key = models.CharField(max_length=64)
    window = models.PositiveBigIntegerField(db_index=True)
    count = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["key", "window"], name="unique_rate_window")
        ]


class Fair(Timestamped):
    name = models.CharField(max_length=160)
    date = models.DateField(null=True, blank=True)
    location = models.CharField(max_length=180)
    published = models.BooleanField(default=False, db_index=True)
    width = models.PositiveIntegerField(default=1000)
    height = models.PositiveIntegerField(default=640)
    zones = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["-date", "-pk"]
        constraints = [
            models.CheckConstraint(
                condition=Q(
                    width__gte=200, height__gte=200, width__lte=4000, height__lte=4000
                ),
                name="fair_map_bounds",
            )
        ]


class Booth(Timestamped):
    fair = models.ForeignKey(Fair, on_delete=models.PROTECT, related_name="booths")
    code = models.CharField(max_length=18)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, max_length=1600)
    x = models.PositiveIntegerField()
    y = models.PositiveIntegerField()
    w = models.PositiveIntegerField()
    h = models.PositiveIntegerField()

    class Meta:
        ordering = ["code", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["fair", "code"], name="unique_booth_code_per_fair"
            ),
            models.CheckConstraint(
                condition=Q(w__gte=24, h__gte=24), name="booth_minimum_size"
            ),
        ]


class Photo(Timestamped):
    booth = models.ForeignKey(Booth, on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField(upload_to="booths/%Y/%m/")
    alt = models.CharField(max_length=160, blank=True)

    class Meta:
        ordering = ["pk"]


class Booking(Timestamped):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        DECLINED = "declined", "Declined"

    booth = models.ForeignKey(Booth, on_delete=models.PROTECT, related_name="bookings")
    company = models.ForeignKey(
        Company, on_delete=models.PROTECT, related_name="bookings"
    )
    status = models.CharField(max_length=10, choices=Status, default=Status.PENDING)
    note = models.TextField(blank=True, max_length=1200)
    decision_note = models.TextField(blank=True, max_length=1200)
    decided_at = models.DateTimeField(null=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        indexes = [
            models.Index(
                fields=["company", "status"], name="booking_company_status_idx"
            ),
            models.Index(fields=["booth", "status"], name="booking_booth_status_idx"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["booth"],
                condition=Q(status="confirmed"),
                name="one_confirmed_per_booth",
            ),
            models.UniqueConstraint(
                fields=["booth", "company"],
                condition=Q(status="pending"),
                name="one_pending_company_booth",
            ),
            models.CheckConstraint(
                condition=Q(status="pending", decided_at__isnull=True)
                | Q(status__in=["confirmed", "declined"], decided_at__isnull=False),
                name="booking_valid_decision_state",
            ),
        ]


class AuditEvent(models.Model):
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL
    )
    action = models.CharField(max_length=40, db_index=True)
    resource = models.CharField(max_length=100)
    outcome = models.CharField(max_length=16)
    details = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
