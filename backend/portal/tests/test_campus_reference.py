import os
from datetime import date
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase

from portal.models import Booking, Booth, Company, Fair
from portal.serializers import FairSerializer


class CampusReferenceTest(TestCase):
    @patch.dict(os.environ, {"DEMO_ADMIN_PASSWORD": "fictional-test-password"})
    def test_fresh_seed_has_26_booths_and_a_connected_pedestrian_route(self):
        call_command("seed_demo", verbosity=0)
        call_command("seed_demo", verbosity=0)
        fair = Fair.objects.get(name="USEK Spring Career Fair")
        approved = [z for z in fair.zones if z["kind"] == "fairground"]
        excluded = [z for z in fair.zones if z["kind"] == "divider"]
        self.assertEqual(len(approved), 3)
        self.assertEqual(approved[0]["w"], approved[0]["h"])
        self.assertGreater(approved[1]["h"], approved[1]["w"])
        self.assertLess(approved[0]["y"] + approved[0]["h"], approved[1]["y"])
        self.assertEqual(len(excluded), 3)
        data = FairSerializer(fair).data
        check = FairSerializer(fair, data=data)
        self.assertTrue(check.is_valid(), check.errors)
        self.assertEqual(fair.booths.count(), 26)
        for area, expected in zip(approved, [9, 12, 5], strict=True):
            items = [
                b
                for b in fair.booths.all()
                if area["x"] <= b.x
                and area["y"] <= b.y
                and b.x + b.w <= area["x"] + area["w"]
                and b.y + b.h <= area["y"] + area["h"]
            ]
            self.assertEqual(len(items), expected)
            columns = {x: sum(b.x == x for b in items) for x in {b.x for b in items}}
            ordered = [columns[x] for x in sorted(columns)]
            self.assertEqual(ordered, {9: [4, 1, 4], 12: [6, 6], 5: [2, 3]}[expected])
        self.assertEqual(approved[0]["y"], approved[2]["y"])
        self.assertEqual(approved[0]["h"], approved[2]["h"])
        path = next(z for z in excluded if z["label"] == "Gate walkway")
        junction = next(z for z in excluded if z["label"] == "D–C intersection")
        gate = next(z for z in fair.zones if z["label"] == "Main gate")
        self.assertLessEqual(path["x"], junction["x"])
        self.assertEqual(junction["x"], path["x"] + path["w"])
        west = next(z for z in excluded if z["label"] == "West junction")
        self.assertEqual(west["x"] + west["w"], path["x"])
        self.assertTrue(
            approved[2]["y"] < west["y"] < approved[2]["y"] + approved[2]["h"]
        )
        self.assertFalse(Company.objects.exists())
        self.assertFalse(Booking.objects.exists())
        self.assertIsNone(fair.date)
        self.assertLess(path["y"], approved[2]["y"] + approved[2]["h"])
        self.assertGreaterEqual(path["y"] + path["h"], gate["y"])
        self.assertFalse({"Cafeteria", "Theater"} & {z["label"] for z in fair.zones})
        for b in fair.booths.all():
            self.assertEqual(
                sum(
                    z["x"] <= b.x
                    and z["y"] <= b.y
                    and b.x + b.w <= z["x"] + z["w"]
                    and b.y + b.h <= z["y"] + z["h"]
                    for z in approved
                ),
                1,
            )
            self.assertFalse(
                any(
                    b.x < z["x"] + z["w"]
                    and z["x"] < b.x + b.w
                    and b.y < z["y"] + z["h"]
                    and z["y"] < b.y + b.h
                    for z in excluded
                )
            )

    @patch.dict(os.environ, {"DEMO_ADMIN_PASSWORD": "fictional-test-password"})
    def test_copy_does_not_move_legacy_booths_or_migrate_bookings(self):
        old = Fair.objects.create(
            name="USEK Spring Career Fair",
            date=date(2027, 3, 18),
            location="Legacy fair",
            width=1000,
            height=640,
        )
        booth = Booth.objects.create(
            fair=old, code="A01", name="Legacy booth", x=10, y=20, w=70, h=70
        )
        business = Company.objects.create(name="Legacy Test")
        booking = Booking.objects.create(
            booth=booth, company=business, note="Keep this record."
        )
        call_command("seed_demo", reference_copy=True, verbosity=0)
        call_command("seed_demo", reference_copy=True, verbosity=0)
        booking.refresh_from_db()
        booth.refresh_from_db()
        old.refresh_from_db()
        self.assertEqual(
            (old.zones, booth.x, booth.y, booking.booth_id), ([], 10, 20, booth.id)
        )
        copy = Fair.objects.get(name="USEK Spring Career Fair · Clean Campus Layout")
        self.assertFalse(copy.published)
        self.assertEqual(copy.booths.count(), 26)
        self.assertFalse(Booking.objects.filter(booth__fair=copy).exists())

    @patch.dict(os.environ, {"DEMO_ADMIN_PASSWORD": "fictional-test-password"})
    def test_staff_cannot_place_a_booth_inside_any_keep_clear_zone(self):
        from django.contrib.auth import get_user_model
        from rest_framework.test import APIClient

        call_command("seed_demo", verbosity=0)
        staff = get_user_model().objects.get(username="demo-admin")
        api = APIClient()
        api.force_login(staff)
        session = api.session
        session.update({"portal_role": "admin", "portal_provider": "demo"})
        session.save()
        fair = Fair.objects.get(name="USEK Spring Career Fair")
        for zone in [z for z in fair.zones if z["kind"] == "divider"]:
            with self.subTest(area=zone["label"]):
                response = api.post(
                    f"/api/fairs/{fair.pk}/booths/",
                    dict(
                        code="X01",
                        name="Do not place",
                        x=zone["x"],
                        y=zone["y"],
                        w=30,
                        h=28,
                    ),
                    format="json",
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn("no-booth area", response.json()["detail"])
        b = fair.booths.get(code="A01")
        overlay = {
            "label": "Protected route",
            "kind": "no_booths",
            "x": b.x,
            "y": b.y,
            "w": b.w,
            "h": b.h,
        }
        response = api.patch(
            f"/api/fairs/{fair.pk}/", {"zones": fair.zones + [overlay]}, format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("A01", response.json()["detail"])
