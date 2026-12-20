from datetime import datetime, timezone
from time import time
from unittest.mock import patch
from uuid import uuid4

import jwt
from cryptography.hazmat.primitives.asymmetric import ec
from django.test import override_settings
from rest_framework.test import APITestCase


@override_settings(
    SUPABASE_URL="https://test.invalid",
    SUPABASE_JWT_ISSUER="https://test.invalid/auth/v1",
    SUPABASE_JWT_AUDIENCE="authenticated",
)
class ProfileLoginTests(APITestCase):
    def setUp(self):
        self.now = int(time())
        instant = datetime.fromtimestamp(self.now, timezone.utc)

        class FixedClock(datetime):
            @classmethod
            def now(cls, tz=None):
                return instant

        self.enterContext(patch("jwt.api_jwt.datetime", FixedClock))
        self.enterContext(patch("api.authentication.time", return_value=self.now))
        self.key = ec.generate_private_key(ec.SECP256R1())
        client = self.enterContext(patch("api.authentication.jwks_client"))
        client.return_value.get_signing_key.return_value = self.key.public_key()
        self.subject = str(uuid4())

    def sign_in(self, **claims):
        payload = {
            "sub": self.subject,
            "iss": "https://test.invalid/auth/v1",
            "aud": "authenticated",
            "exp": self.now + 3600,
            **claims,
        }
        token = jwt.encode(payload, self.key, algorithm="ES256", headers={"kid": "test"})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_first_read_after_signing_in_again_with_clock_skew(self):
        self.sign_in(iat=self.now - 60)
        saved = self.client.patch("/api/v1/me/", {"nick": "Luna", "language": "en"}, format="json")
        self.assertEqual(saved.status_code, 200)
        self.client.credentials()
        self.assertEqual(self.client.get("/api/v1/me/").status_code, 401)

        self.sign_in(iat=self.now + 1)
        response = self.client.get("/api/v1/me/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), saved.json())

    def test_invalid_or_inactive_tokens_still_fail(self):
        now = self.now
        for claims in ({"iat": now + 60}, {"iat": "invalid"}, {"exp": now}, {"nbf": now + 1}):
            with self.subTest(claims=claims):
                self.sign_in(**claims)
                self.assertEqual(self.client.get("/api/v1/me/").status_code, 401)
