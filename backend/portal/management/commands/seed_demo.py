import os

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from portal.campus_reference import (
    MAP_HEIGHT,
    MAP_WIDTH,
    REFERENCE_BOOTHS,
    REFERENCE_ZONES,
)
from portal.models import Booth, Fair


class Command(BaseCommand):
    help = "Create an empty local fair from the campus layout and initialize its administrator."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reference-copy",
            action="store_true",
            help="Add the reference layout as a separate unpublished fair; do not move existing booths.",
        )

    @transaction.atomic
    def handle(self, **options):
        if not settings.LOCAL or settings.MODE != "demo":
            raise CommandError(
                "Demo fixtures are permitted only in local demonstration mode."
            )
        password = os.environ.get("DEMO_ADMIN_PASSWORD", "")
        if len(password) < 12:
            raise CommandError("Supply DEMO_ADMIN_PASSWORD (at least 12 characters).")
        User = get_user_model()
        admin, new = User.objects.get_or_create(
            username="demo-admin",
            defaults={
                "is_staff": True,
                "email": "admin@usek-demo.test",
                "first_name": "Career Office",
            },
        )
        if new:
            admin.set_password(password)
            admin.save(update_fields=["password"])
        reference_copy = options["reference_copy"]
        name = "USEK Spring Career Fair"
        if reference_copy:
            name += " · Clean Campus Layout"
        if Fair.objects.filter(name=name).exists():
            self.stdout.write(
                "Existing fair, booth geometry and bookings left unchanged."
            )
            return
        fair = Fair.objects.create(
            name=name,
            location="Block D forecourt · Block C lawn · West square",
            published=not reference_copy,
            width=MAP_WIDTH,
            height=MAP_HEIGHT,
            zones=REFERENCE_ZONES,
        )
        Booth.objects.bulk_create(
            [
                Booth(fair=fair, code=code, name=title, x=x, y=y, w=w, h=h)
                for code, (title, x, y, w, h) in REFERENCE_BOOTHS.items()
            ]
        )
        self.stdout.write(
            self.style.SUCCESS(
                "Clean layout created. The new booths are available; existing fair data was not changed."
            )
        )
