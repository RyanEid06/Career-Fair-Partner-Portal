from django.test import SimpleTestCase


class SessionContractTest(SimpleTestCase):
    def test_anonymous_session_supplies_csrf_without_identity(self):
        response = self.client.get("/api/auth/session/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["mode"], "demo")
        self.assertIsNone(response.json()["user"])
        self.assertIn("csrfToken", response.json())
