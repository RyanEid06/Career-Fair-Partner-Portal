import io
import uuid

from django.core.files.base import ContentFile
from django.db import IntegrityError, transaction
from django.db.models import Exists, OuterRef
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from PIL import Image, ImageOps, UnidentifiedImageError
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from .audit import record
from .bookings import Conflict
from .campus_reference import placement_issue
from .models import Booking, Booth, Fair, Photo
from .permissions import AdminOnly, is_admin
from .serializers import BoothSerializer, FairSerializer, PhotoSerializer


def booth_statuses(rows):
    bookings = Booking.objects.filter(booth_id=OuterRef("pk"))
    return rows.annotate(
        has_confirmed=Exists(bookings.filter(status=Booking.Status.CONFIRMED)),
        has_pending=Exists(bookings.filter(status=Booking.Status.PENDING)),
    )


def visible_fairs(request):
    rows = Fair.objects.all()
    return rows if is_admin(request) else rows.filter(published=True)


def admin_required(request):
    if not is_admin(request):
        raise PermissionDenied("Career Office access is required.")


@api_view(["GET", "POST"])
def fairs(request):
    if request.method == "GET":
        return Response(FairSerializer(visible_fairs(request), many=True).data)
    admin_required(request)
    serializer = FairSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    with transaction.atomic():
        fair = serializer.save()
        record(request.user, "fair.created", f"fair:{fair.pk}")
    return Response(serializer.data, status=201)


@api_view(["GET", "PATCH"])
def fair_detail(request, pk):
    if request.method == "GET":
        return Response(
            FairSerializer(get_object_or_404(visible_fairs(request), pk=pk)).data
        )
    admin_required(request)
    with transaction.atomic():
        fair = get_object_or_404(Fair.objects.select_for_update(), pk=pk)
        serializer = FairSerializer(fair, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        w = serializer.validated_data.get("width", fair.width)
        h = serializer.validated_data.get("height", fair.height)
        if any(b.x + b.w > w or b.y + b.h > h for b in fair.booths.all()):
            raise serializers.ValidationError(
                {"detail": "The new map size leaves existing booths out of bounds."}
            )
        new_zones = serializer.validated_data.get("zones", fair.zones)
        for booth in fair.booths.all():
            issue = placement_issue(new_zones, booth.x, booth.y, booth.w, booth.h)
            if issue:
                raise serializers.ValidationError({"detail": f"{booth.code}: {issue}"})
        serializer.save()
        record(request.user, "fair.updated", f"fair:{pk}")
    return Response(serializer.data)


def _validate_geometry(fair, data, instance=None):
    def value(key):
        return data[key] if key in data else getattr(instance, key)

    x, y, w, h = (value(key) for key in ("x", "y", "w", "h"))
    if x + w > fair.width or y + h > fair.height:
        raise serializers.ValidationError(
            {"detail": "The booth must fit inside the floor plan."}
        )
    issue = placement_issue(fair.zones, x, y, w, h)
    if issue:
        raise serializers.ValidationError({"detail": issue})
    others = fair.booths.exclude(pk=instance.pk) if instance else fair.booths.all()
    if any(
        x < b.x + b.w and b.x < x + w and y < b.y + b.h and b.y < y + h for b in others
    ):
        raise serializers.ValidationError(
            {"detail": "The booth overlaps another booth."}
        )
    if others.filter(code=value("code")).exists():
        raise Conflict("That booth code already exists for this fair.")


@api_view(["GET", "POST"])
def booths(request, pk):
    if request.method == "GET":
        fair = get_object_or_404(visible_fairs(request), pk=pk)
        rows = booth_statuses(fair.booths.all()).prefetch_related("photos")
        return Response(BoothSerializer(rows, many=True).data)
    admin_required(request)
    try:
        with transaction.atomic():
            fair = get_object_or_404(Fair.objects.select_for_update(), pk=pk)
            serializer = BoothSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            _validate_geometry(fair, serializer.validated_data)
            booth = serializer.save(fair=fair)
            record(request.user, "booth.created", f"booth:{booth.pk}", fair=pk)
    except IntegrityError as exc:
        raise Conflict("That booth code already exists for this fair.") from exc
    return Response(serializer.data, status=201)


@api_view(["PATCH", "DELETE"])
@permission_classes([AdminOnly])
def booth_detail(request, pk):
    try:
        with transaction.atomic():
            booth_fair = get_object_or_404(Booth, pk=pk).fair_id
            fair = get_object_or_404(Fair.objects.select_for_update(), pk=booth_fair)
            booth = get_object_or_404(Booth.objects.select_for_update(), pk=pk)
            if request.method == "DELETE":
                if booth.bookings.exists():
                    raise Conflict(
                        "This booth has booking history and cannot be removed."
                    )
                for photo in booth.photos.all():
                    delete_file_after_commit(photo.image)
                booth.delete()
                record(request.user, "booth.removed", f"booth:{pk}", fair=fair.pk)
                return Response(status=204)
            serializer = BoothSerializer(booth, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            data = serializer.validated_data
            geometry_changed = any(
                key in data and data[key] != getattr(booth, key)
                for key in ("code", "x", "y", "w", "h")
            )
            if (
                geometry_changed
                and booth.bookings.filter(status=Booking.Status.CONFIRMED).exists()
            ):
                raise Conflict(
                    "A confirmed reservation protects this booth's code and geometry."
                )
            _validate_geometry(fair, data, booth)
            serializer.save()
            record(request.user, "booth.updated", f"booth:{pk}", fair=fair.pk)
    except IntegrityError as exc:
        raise Conflict("This booth change conflicts with existing records.") from exc
    return Response(serializer.data)


def delete_file_after_commit(field):
    storage, name = field.storage, field.name
    if name:
        transaction.on_commit(lambda: storage.delete(name), robust=True)


def clean_upload(file):
    if not file or not 0 < file.size <= 4 * 1024 * 1024:
        raise serializers.ValidationError(
            {"file": "Upload a JPEG, PNG or WebP under 4 MiB."}
        )
    try:
        with Image.open(file, formats=["JPEG", "PNG", "WEBP"]) as source:
            if (
                source.format not in {"JPEG", "PNG", "WEBP"}
                or source.width > 3000
                or source.height > 3000
                or source.width * source.height > 6_000_000
                or getattr(source, "is_animated", False)
            ):
                raise ValueError("unsupported image")
            source.load()
            normalized = ImageOps.exif_transpose(source).convert("RGB")
            normalized.thumbnail((1600, 1600))
            out = io.BytesIO()
            normalized.save(out, format="WEBP", quality=84, exif=b"", icc_profile=b"")
    except (
        UnidentifiedImageError,
        Image.DecompressionBombError,
        OSError,
        ValueError,
    ) as exc:
        raise serializers.ValidationError(
            {
                "file": "The file is not a supported still JPEG, PNG or WebP within size limits."
            }
        ) from exc
    return ContentFile(out.getvalue(), name=f"{uuid.uuid4().hex}.webp")


def photo_alt(data, default=""):
    return serializers.CharField(max_length=160, allow_blank=True).run_validation(
        data.get("alt", default)
    )


@api_view(["POST"])
@permission_classes([AdminOnly])
def photo_collection(request, pk):
    image = clean_upload(request.FILES.get("file"))
    alt = photo_alt(request.data)
    with transaction.atomic():
        booth = get_object_or_404(Booth.objects.select_for_update(), pk=pk)
        if booth.photos.count() >= 6:
            raise Conflict("A booth can have up to six photographs.")
        row = Photo.objects.create(booth=booth, image=image, alt=alt)
        record(request.user, "photo.created", f"photo:{row.pk}", booth=pk)
    return Response(PhotoSerializer(row).data, status=201)


@api_view(["PATCH", "DELETE"])
@permission_classes([AdminOnly])
def photo_detail(request, pk):
    replacement = (
        clean_upload(request.FILES["file"]) if "file" in request.FILES else None
    )
    with transaction.atomic():
        candidate = get_object_or_404(Photo, pk=pk)
        get_object_or_404(Booth.objects.select_for_update(), pk=candidate.booth_id)
        row = get_object_or_404(Photo.objects.select_for_update(), pk=pk)
        if request.method == "DELETE":
            delete_file_after_commit(row.image)
            row.delete()
            record(request.user, "photo.removed", f"photo:{pk}")
            return Response(status=204)
        row.alt = photo_alt(request.data, row.alt)
        if replacement:
            delete_file_after_commit(row.image)
            row.image = replacement
        row.save()
        record(request.user, "photo.updated", f"photo:{pk}")
    return Response(PhotoSerializer(row).data)


@api_view(["GET"])
def photo_image(request, pk):
    rows = Photo.objects.all()
    if not is_admin(request):
        rows = rows.filter(booth__fair__published=True)
    photo = get_object_or_404(rows, pk=pk)
    try:
        file = photo.image.open("rb")
    except FileNotFoundError as exc:
        raise Http404 from exc
    return FileResponse(file, content_type="image/webp", filename="booth.webp")


@api_view(["GET"])
@permission_classes([])
def health(request):
    from django.db import connection

    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        cursor.fetchone()
    return Response({"status": "ok"})
