import io
import json
import tempfile
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image
from rest_framework.test import APIClient

from portal.models import Access, AuditEvent, Booking, Booth, Challenge, Company, Fair


class PortalFlowTest(TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.mail = Path(self.temp.name) / "mail"
        opts = override_settings(
            MAIL_DIR=self.mail, MEDIA_ROOT=Path(self.temp.name) / "media"
        )
        opts.enable()
        self.addCleanup(opts.disable)
        self.password = "local-testing-only-2027"
        self.admin = get_user_model().objects.create_user(
            "demo-admin", password=self.password, is_staff=True
        )
        self.fair = Fair.objects.create(
            name="Illustrative fair",
            date=date(2027, 3, 18),
            location="C/D intersection",
            published=True,
        )
        self.booth = Booth.objects.create(
            fair=self.fair, code="A01", name="North", x=200, y=220, w=90, h=60
        )
        self.a = Company.objects.create(name="Aster Example")
        self.b = Company.objects.create(name="Birch Example")

    def auth(self, username="demo-admin", password=None):
        client = APIClient(enforce_csrf_checks=True)
        client.get("/api/auth/session/")
        self.post(
            client,
            "/api/auth/login/",
            dict(username=username, password=password or self.password),
        )
        return client

    def post(self, client, url, data, method="post", format="json"):
        csrf_cookie = client.cookies.get("csrftoken")
        return getattr(client, method)(
            url,
            data,
            format=format,
            HTTP_X_CSRFTOKEN=csrf_cookie.value if csrf_cookie else "",
        )

    def invite(self, client, email="partner@aster.test", company=None):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.post(
                client,
                "/api/invitations/",
                dict(email=email, company=(company or self.a).pk),
            )
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()["id"], self.token(email)

    def token(self, email):
        entries = [json.loads(p.read_text()) for p in sorted(self.mail.glob("*.json"))]
        match = [m for m in entries if m["to"] == email][-1]
        return parse_qs(urlsplit(match["url"]).fragment)["token"][0]

    def verify(self, token):
        client = APIClient(enforce_csrf_checks=True)
        client.get("/api/auth/session/")
        return client, self.post(client, "/api/auth/verify/", {"token": token})

    def test_valid_invalid_auth_and_csrf(self):
        client = APIClient(enforce_csrf_checks=True)
        no_token = client.post(
            "/api/auth/login/",
            dict(username="demo-admin", password=self.password),
            format="json",
        )
        self.assertEqual(no_token.status_code, 403)
        self.assertEqual(client.get("/api/fairs/").status_code, 403)
        client.get("/api/auth/session/")
        self.assertEqual(
            self.post(
                client,
                "/api/auth/login/",
                dict(username="demo-admin", password="invalid-password"),
            ).status_code,
            403,
        )
        self.assertTrue(
            AuditEvent.objects.filter(action="sign_in.demo", outcome="denied").exists()
        )
        self.assertEqual(
            self.auth().get("/api/auth/session/").json()["user"]["role"], "admin"
        )
        self.assertEqual(self.auth().get("/api/audit/").status_code, 200)

    def test_invitation_verification_single_use_and_separate_company_data(self):
        admin = self.auth()
        invite, token_a = self.invite(admin)
        _, token_b = self.invite(admin, "partner@birch.test", self.b)
        a, verified = self.verify(token_a)
        self.assertEqual(verified.status_code, 200)
        self.assertEqual(verified.json()["user"]["company_id"], self.a.pk)
        self.assertEqual(self.verify(token_a)[1].status_code, 400)
        self.assertFalse(Challenge.objects.filter(digest=token_a).exists())
        self.assertTrue(
            AuditEvent.objects.filter(
                action="access.verified", resource=f"access:{invite}"
            ).exists()
        )
        b, verified = self.verify(token_b)
        self.assertEqual(verified.status_code, 200)
        made = self.post(
            a, "/api/bookings/", {"booth": self.booth.pk, "note": "Private message"}
        )
        self.assertEqual(made.status_code, 201)
        self.assertEqual(b.get("/api/bookings/").json(), [])
        self.assertEqual(b.get(f"/api/bookings/{made.json()['id']}/").status_code, 404)
        self.assertEqual(b.get("/api/audit/").status_code, 403)
        self.assertEqual(
            self.post(
                b, "/api/bookings/", {"booth": self.booth.pk, "company": self.a.pk}
            ).status_code,
            400,
        )
        self.assertEqual(
            self.post(
                b,
                f"/api/bookings/{made.json()['id']}/decision/",
                {"decision": "approve"},
            ).status_code,
            403,
        )
        record = b.get(f"/api/fairs/{self.fair.pk}/booths/").json()[0]
        self.assertEqual(record["status"], "pending")
        self.assertNotIn("Private message", json.dumps(record))
        self.assertNotIn("Aster Example", json.dumps(record))

    def test_expired_link_revocation_and_regrant_do_not_resurrect_session(self):
        admin = self.auth()
        pk, token = self.invite(admin)
        Challenge.objects.filter(access_id=pk).update(
            expires_at=timezone.now() - timedelta(minutes=1)
        )
        self.assertEqual(self.verify(token)[1].status_code, 400)
        with self.captureOnCommitCallbacks(execute=True):
            self.post(
                admin, f"/api/invitations/{pk}/", {"active": True}, method="patch"
            )
        a, verified = self.verify(self.token("partner@aster.test"))
        self.assertEqual(verified.status_code, 200)
        self.assertEqual(a.get("/api/bookings/").status_code, 200)
        self.assertEqual(
            self.post(
                admin, f"/api/invitations/{pk}/", {"active": False}, method="patch"
            ).status_code,
            200,
        )
        self.assertEqual(a.get("/api/bookings/").status_code, 403)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(
                self.post(
                    admin, f"/api/invitations/{pk}/", {"active": True}, method="patch"
                ).status_code,
                200,
            )
        self.assertEqual(a.get("/api/bookings/").status_code, 403)

    def test_uninvited_is_not_issued_link_and_rate_applies(self):
        a = APIClient(enforce_csrf_checks=True)
        a.get("/api/auth/session/")
        with self.captureOnCommitCallbacks(execute=True):
            for _ in range(5):
                self.assertEqual(
                    self.post(
                        a, "/api/auth/email/", {"email": "stranger@nope.test"}
                    ).status_code,
                    202,
                )
            self.assertEqual(
                self.post(
                    a, "/api/auth/email/", {"email": "stranger@nope.test"}
                ).status_code,
                429,
            )
        self.assertFalse(list(self.mail.glob("*.json")))

    def test_disabled_user_cannot_verify_a_previously_issued_link(self):
        admin = self.auth()
        pk, token = self.invite(admin)
        partner, verified = self.verify(token)
        self.assertEqual(verified.status_code, 200)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(
                self.post(
                    partner, "/api/auth/email/", {"email": "partner@aster.test"}
                ).status_code,
                202,
            )
        token = self.token("partner@aster.test")
        access = Access.objects.get(pk=pk)
        get_user_model().objects.filter(pk=access.user_id).update(is_active=False)
        client, response = self.verify(token)
        self.assertEqual(response.status_code, 400)
        self.assertIsNone(client.get("/api/auth/session/").json()["user"])
        self.assertEqual(client.get("/api/fairs/").status_code, 403)

    def test_partner_cannot_request_an_unpublished_fair(self):
        _, token = self.invite(self.auth())
        partner, response = self.verify(token)
        self.assertEqual(response.status_code, 200)
        Fair.objects.filter(pk=self.fair.pk).update(published=False)
        self.assertEqual(
            self.post(partner, "/api/bookings/", {"booth": self.booth.pk}).status_code,
            404,
        )
        self.assertFalse(Booking.objects.exists())

    def test_approve_resolves_competition_and_preserves_booking_history(self):
        admin = self.auth()
        first = Booking.objects.create(booth=self.booth, company=self.a)
        second = Booking.objects.create(booth=self.booth, company=self.b)
        self.assertEqual(
            self.post(
                admin, f"/api/bookings/{first.pk}/decision/", {"decision": "approve"}
            ).status_code,
            200,
        )
        first.refresh_from_db()
        second.refresh_from_db()
        self.assertEqual((first.status, second.status), ("confirmed", "declined"))
        self.assertIn("Another request", second.decision_note)
        self.assertEqual(
            self.post(
                admin, f"/api/bookings/{first.pk}/decision/", {"decision": "decline"}
            ).status_code,
            409,
        )
        self.assertEqual(
            self.post(
                admin, f"/api/booths/{self.booth.pk}/", {"x": 245}, method="patch"
            ).status_code,
            409,
        )
        self.assertEqual(
            self.post(
                admin, f"/api/booths/{self.booth.pk}/", {}, method="delete"
            ).status_code,
            409,
        )
        self.assertEqual(
            admin.get(f"/api/fairs/{self.fair.pk}/booths/").json()[0]["status"],
            "booked",
        )

    def test_explicit_decline_and_direct_reserve(self):
        admin = self.auth()
        request = Booking.objects.create(booth=self.booth, company=self.a)
        result = self.post(
            admin,
            f"/api/bookings/{request.pk}/decision/",
            {"decision": "decline", "note": "Needs different space."},
        )
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["status"], "declined")
        self.assertEqual(result.json()["decision_note"], "Needs different space.")
        reserve = self.post(
            admin,
            "/api/bookings/reserve/",
            {"booth": self.booth.pk, "company": self.b.pk},
        )
        self.assertEqual(reserve.status_code, 201)
        self.assertEqual(reserve.json()["status"], "confirmed")

    def test_floor_geometry_validation_and_photo_normalization(self):
        admin = self.auth()
        url = f"/api/fairs/{self.fair.pk}/booths/"
        clash = dict(code="A03", name="South", x=201, y=220, w=80, h=60)
        self.assertEqual(self.post(admin, url, clash).status_code, 400)
        self.assertEqual(self.post(admin, url, clash | {"x": 995}).status_code, 400)
        created = self.post(admin, url, clash | {"x": 400})
        self.assertEqual(created.status_code, 201, created.content)
        moved = self.post(
            admin,
            f"/api/booths/{created.json()['id']}/",
            {"x": 450, "w": 110},
            method="patch",
        )
        self.assertEqual(moved.status_code, 200)
        photo_url = f"/api/booths/{created.json()['id']}/photos/"
        bad = SimpleUploadedFile("unsafe.svg", b"<svg/>", content_type="image/svg+xml")
        self.assertEqual(
            self.post(admin, photo_url, {"file": bad}, format="multipart").status_code,
            400,
        )
        data = io.BytesIO()
        Image.new("RGB", (180, 120), "teal").save(data, format="PNG")
        photo = self.post(
            admin,
            photo_url,
            {
                "file": SimpleUploadedFile("../photo.png", data.getvalue()),
                "alt": "Sample",
            },
            format="multipart",
        )
        self.assertEqual(photo.status_code, 201, photo.content)
        result = admin.get(photo.json()["url"])
        self.assertEqual(result["Content-Type"], "image/webp")
        with Image.open(io.BytesIO(b"".join(result.streaming_content))) as decoded:
            self.assertEqual(decoded.format, "WEBP")
        self.assertEqual(self.client.get(photo.json()["url"]).status_code, 403)
        self.assertEqual(
            self.post(
                admin,
                f"/api/photos/{photo.json()['id']}/",
                {"alt": "Updated caption"},
                method="patch",
            ).status_code,
            200,
        )
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(
                self.post(
                    admin, f"/api/photos/{photo.json()['id']}/", {}, method="delete"
                ).status_code,
                204,
            )
        self.assertEqual(admin.get(photo.json()["url"]).status_code, 404)

    def test_inactive_company_cannot_use_a_prior_verified_session(self):
        admin = self.auth()
        _, token = self.invite(admin)
        a, _ = self.verify(token)
        self.assertEqual(a.get("/api/fairs/").status_code, 200)
        self.post(
            admin, f"/api/companies/{self.a.pk}/", {"active": False}, method="patch"
        )
        self.assertEqual(a.get("/api/fairs/").status_code, 403)
        self.post(
            admin, f"/api/companies/{self.a.pk}/", {"active": True}, method="patch"
        )
        self.assertEqual(a.get("/api/fairs/").status_code, 403)
        self.assertEqual(Access.objects.get(email="partner@aster.test").generation, 1)
