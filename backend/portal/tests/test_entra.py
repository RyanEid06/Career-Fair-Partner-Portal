from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.test import TestCase, override_settings

from portal.auth_views import authorized_claims, entra_client

TENANT = "bb0ba5c6-8ad3-4ab8-9a20-5808ca07e0d1"
CLIENT = "21670a22-97cd-4a8d-bd1a-dc0952688665"
OBJECT = "ed38b03f-fc48-408a-9d63-227a201323f0"


@override_settings(
    MODE="entra",
    ENTRA_TENANT_ID=TENANT,
    ENTRA_CLIENT_ID=CLIENT,
    ENTRA_CLIENT_SECRET="test-only-placeholder-not-a-real-secret",
    ENTRA_ADMIN_OBJECT_IDS=frozenset([OBJECT]),
    ENTRA_REDIRECT_URI="http://127.0.0.1:5173/api/auth/entra/callback/",
)
class EntraConfigurationTests(TestCase):
    def test_uses_real_authlib_oidc_discovery_and_pkce(self):
        client = entra_client()
        self.assertEqual(
            client._server_metadata_url,
            f"https://login.microsoftonline.com/{TENANT}/v2.0/.well-known/openid-configuration",
        )
        self.assertEqual(client.client_kwargs["code_challenge_method"], "S256")

    def test_authorization_checks_identity_separately_after_library_token_validation(
        self,
    ):
        claims = {
            "tid": TENANT,
            "iss": f"https://login.microsoftonline.com/{TENANT}/v2.0",
            "aud": CLIENT,
            "sub": "tenant-subject",
            "oid": OBJECT,
            "nonce": "flow-nonce",
        }
        self.assertTrue(authorized_claims(claims))
        for key in claims:
            with self.subTest(key=key):
                self.assertFalse(authorized_claims(claims | {key: ""}))
        self.assertFalse(
            authorized_claims(
                claims | {"oid": "unlisted", "preferred_username": "owner@usek.edu.lb"}
            )
        )

    def test_demo_login_stays_disabled_in_entra_mode(self):
        self.assertEqual(self.client.post("/api/auth/login/").status_code, 404)

    def test_real_authorization_redirect_adds_state_nonce_and_s256(self):
        start = f"https://login.microsoftonline.com/{TENANT}/oauth2/v2.0/authorize"
        discovery = {
            "authorization_endpoint": start,
            "token_endpoint": f"https://login.microsoftonline.com/{TENANT}/oauth2/v2.0/token",
        }
        with (
            patch("portal.auth_views.throttle", return_value=True),
            patch(
                "authlib.integrations.django_client.apps.DjangoOAuth2App.load_server_metadata",
                return_value=discovery,
            ),
        ):
            result = self.client.get("/api/auth/entra/")
        self.assertEqual(result.status_code, 302, result.content)
        parsed = urlsplit(result["Location"])
        self.assertEqual(parsed.netloc, "login.microsoftonline.com")
        query = parse_qs(parsed.query)
        self.assertEqual(query["client_id"], [CLIENT])
        self.assertEqual(query["code_challenge_method"], ["S256"])
        for name in ("state", "nonce", "code_challenge"):
            self.assertTrue(query[name][0])
        self.assertNotIn("client_secret", query)
