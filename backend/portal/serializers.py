from rest_framework import serializers

from .models import Access, AuditEvent, Booking, Booth, Company, Fair, Photo


class FairSerializer(serializers.ModelSerializer):
    class Meta:
        model = Fair
        fields = [
            "id",
            "name",
            "date",
            "location",
            "published",
            "width",
            "height",
            "zones",
        ]

    def validate(self, attrs):
        def item(key, default):
            return attrs.get(key, getattr(self.instance, key, default))

        width = item("width", 1000)
        height = item("height", 640)
        if not (200 <= width <= 4000 and 200 <= height <= 4000):
            raise serializers.ValidationError(
                "Map dimensions must be between 200 and 4,000 units."
            )
        zones = item("zones", [])
        if not isinstance(zones, list) or len(zones) > 40:
            raise serializers.ValidationError(
                {"zones": "Use a list with at most 40 features."}
            )
        kinds = {
            "building",
            "path",
            "landmark",
            "green",
            "walkway",
            "cafeteria",
            "entrance",
            "garden",
            "fairground",
            "no_booths",
            "divider",
        }
        for z in zones:
            if not isinstance(z, dict) or set(z) != {
                "label",
                "kind",
                "x",
                "y",
                "w",
                "h",
            }:
                raise serializers.ValidationError(
                    {"zones": "Each feature needs label, kind, x, y, w and h."}
                )
            if (
                not isinstance(z["kind"], str)
                or z["kind"] not in kinds
                or not isinstance(z["label"], str)
                or not 0 < len(z["label"].strip()) <= 65
                or not all(type(z[k]) is int for k in ("x", "y", "w", "h"))
                or min(z["x"], z["y"]) < 0
                or min(z["w"], z["h"]) < 1
                or z["x"] + z["w"] > width
                or z["y"] + z["h"] > height
            ):
                raise serializers.ValidationError(
                    {
                        "zones": "Feature labels, types and geometry must be valid and inside the map."
                    }
                )
        return attrs


class PhotoSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    def get_url(self, obj):
        return f"/api/photos/{obj.pk}/image/"

    class Meta:
        model = Photo
        fields = ["id", "url", "alt"]


class BoothSerializer(serializers.ModelSerializer):
    x = serializers.IntegerField(min_value=0, max_value=4000)
    y = serializers.IntegerField(min_value=0, max_value=4000)
    w = serializers.IntegerField(min_value=24, max_value=4000)
    h = serializers.IntegerField(min_value=24, max_value=4000)
    status = serializers.SerializerMethodField()
    photos = PhotoSerializer(many=True, read_only=True)

    def validate_code(self, value):
        return serializers.RegexField(r"^[A-Z0-9][A-Z0-9-]{0,17}$").run_validation(
            value.upper()
        )

    def get_status(self, obj):
        if hasattr(obj, "has_confirmed"):
            return (
                "booked"
                if obj.has_confirmed
                else "pending"
                if obj.has_pending
                else "available"
            )
        statuses = set(obj.bookings.values_list("status", flat=True))
        return (
            "booked"
            if "confirmed" in statuses
            else "pending"
            if "pending" in statuses
            else "available"
        )

    class Meta:
        model = Booth
        fields = [
            "id",
            "fair",
            "code",
            "name",
            "description",
            "x",
            "y",
            "w",
            "h",
            "status",
            "photos",
        ]
        read_only_fields = ["fair"]


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ["id", "name", "contact", "active"]


class AccessSerializer(serializers.ModelSerializer):
    class Meta:
        model = Access
        fields = ["id", "company", "email", "active", "accepted_at", "expires_at"]
        read_only_fields = ["id", "accepted_at", "expires_at"]


class BookingSerializer(serializers.ModelSerializer):
    booth_code = serializers.CharField(source="booth.code")
    fair = serializers.IntegerField(source="booth.fair_id")
    company_name = serializers.CharField(source="company.name")

    class Meta:
        model = Booking
        fields = [
            "id",
            "booth",
            "booth_code",
            "fair",
            "company",
            "company_name",
            "status",
            "note",
            "decision_note",
            "created_at",
            "decided_at",
        ]


class AuditSerializer(serializers.ModelSerializer):
    actor = serializers.SerializerMethodField()

    def get_actor(self, obj):
        if obj.actor_id:
            return obj.actor.get_full_name() or obj.actor.username
        return "Unauthenticated"

    class Meta:
        model = AuditEvent
        fields = [
            "id",
            "actor",
            "action",
            "resource",
            "outcome",
            "details",
            "created_at",
        ]
