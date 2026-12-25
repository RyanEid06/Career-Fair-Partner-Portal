from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier, Event
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import (
    IntegrityError,
    OperationalError,
    close_old_connections,
    connection,
    connections,
    transaction,
)
from django.test import TransactionTestCase
from django.utils import timezone
from rest_framework.test import APIClient

from portal import bookings
from portal.models import Access, AuditEvent, Booking, Booth, Company, Fair


class ReservationRaceTest(TransactionTestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_user("demo-admin", is_staff=True)
        fair = Fair.objects.create(
            name="Pilot", date=date(2027, 2, 4), location="Sample", published=True
        )
        self.booth = Booth.objects.create(
            fair=fair, code="B-01", name="Bay", x=20, y=20, w=80, h=60
        )
        self.first = Company.objects.create(name="Fictional A")
        self.second = Company.objects.create(name="Fictional B")

    def request(self, url, payload, gate):
        close_old_connections()
        try:
            client = APIClient()
            client.force_login(self.admin)
            session = client.session
            session.update({"portal_role": "admin", "portal_provider": "demo"})
            session.save()
            gate.wait(timeout=8)
            return client.post(url, payload, format="json").status_code
        finally:
            connections.close_all()

    def test_database_rejects_second_confirmation_without_service(self):
        self.assertEqual(connection.vendor, "postgresql")
        Booking.objects.create(
            booth=self.booth,
            company=self.first,
            status="confirmed",
            decided_at=timezone.now(),
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            Booking.objects.create(
                booth=self.booth,
                company=self.second,
                status="confirmed",
                decided_at=timezone.now(),
            )
        self.assertEqual(Booking.objects.filter(status="confirmed").count(), 1)

    def test_pending_request_serializes_with_fair_publication_changes(self):
        self.assertEqual(connection.vendor, "postgresql")
        partner = get_user_model().objects.create_user("partner")
        access = Access.objects.create(
            company=self.first,
            email="partner@fictional.test",
            user=partner,
            accepted_at=timezone.now(),
        )
        checked_publication, finish_request = Event(), Event()
        available = bookings._available

        def wait_at_availability(booth):
            checked_publication.set()
            if not finish_request.wait(timeout=8):
                raise AssertionError("The publication lock check did not finish.")
            return available(booth)

        def open_request():
            close_old_connections()
            try:
                with patch(
                    "portal.bookings._available", side_effect=wait_at_availability
                ):
                    return bookings.open_request(partner, access, self.booth.pk, "").pk
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=1) as pool:
            pending = pool.submit(open_request)
            try:
                self.assertTrue(checked_publication.wait(timeout=8))
                # Fair PATCH needs this row lock, so it must wait for the request's commit.
                with self.assertRaises(OperationalError), transaction.atomic():
                    Fair.objects.select_for_update(nowait=True).get(
                        pk=self.booth.fair_id
                    )
            finally:
                finish_request.set()
            self.assertTrue(
                Booking.objects.filter(pk=pending.result(timeout=15)).exists()
            )

    def test_simultaneous_approvals_confirm_only_one(self):
        a = Booking.objects.create(booth=self.booth, company=self.first)
        b = Booking.objects.create(booth=self.booth, company=self.second)
        gate = Barrier(2)
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [
                pool.submit(
                    self.request,
                    f"/api/bookings/{row.pk}/decision/",
                    {"decision": "approve"},
                    gate,
                )
                for row in [a, b]
            ]
            self.assertEqual(sorted(job.result(timeout=15) for job in jobs), [200, 409])
        self.assertEqual(Booking.objects.filter(status="confirmed").count(), 1)
        self.assertEqual(Booking.objects.filter(status="declined").count(), 1)
        self.assertTrue(
            AuditEvent.objects.filter(
                action="booking.conflict", outcome="blocked"
            ).exists()
        )

    def test_simultaneous_direct_reservations_confirm_only_one(self):
        gate = Barrier(2)
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [
                pool.submit(
                    self.request,
                    "/api/bookings/reserve/",
                    {"booth": self.booth.pk, "company": c.pk},
                    gate,
                )
                for c in [self.first, self.second]
            ]
            self.assertEqual(sorted(job.result(timeout=15) for job in jobs), [201, 409])
        self.assertEqual(Booking.objects.filter(status="confirmed").count(), 1)
