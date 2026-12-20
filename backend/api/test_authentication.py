from time import time
from unittest.mock import patch
from uuid import uuid4

import jwt
from cryptography.hazmat.primitives.asymmetric import ec
from django.test import SimpleTestCase, override_settings
from rest_framework.test import APIClient

from .authentication import jwks_client


PROJECT = "https://test.supabase.co"
ISSUER = PROJECT + "/auth/v1"


@override_settings(
    SUPABASE_URL=PROJECT,
    SUPABASE_JWT_ISSUER=ISSUER,
    SUPABASE_JWKS_URL=ISSUER + "/.well-known/jwks.json",
    SUPABASE_JWT_AUDIENCE="authenticated",
)
class SupabaseAuthenticationTests(SimpleTestCase):
    def setUp(self):
        self.addCleanup(jwks_client.cache_clear)
        self.client = APIClient()
        self.key = ec.generate_private_key(ec.SECP256R1())
        public = jwt.algorithms.ECAlgorithm.to_jwk(self.key.public_key(), as_dict=True)
        public.update(kid="test", alg="ES256", use="sig")
        self.enterContext(patch.object(jwt.PyJWKClient, "fetch_data", return_value={"keys": [public]}))
        self.service = self.enterContext(patch("api.views.get_session_service")).return_value
        self.service.list.return_value = []
        self.claims = {
            "sub": str(uuid4()),
            "exp": int(time()) + 300,
            "iss": ISSUER,
            "aud": "authenticated",
        }

    def bearer(self, key=None, kid="test"):
        token = jwt.encode(self.claims, key or self.key, algorithm="ES256", headers={"kid": kid})
        return f"Bearer {token}"

    def assert_unauthorized(self, header=None):
        headers = {"HTTP_AUTHORIZATION": header} if header else {}
        response = self.client.get("/api/v1/sessions/", **headers)
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response["WWW-Authenticate"], "Bearer")
        self.assertEqual(response.json()["code"], "unauthenticated")
        self.assertTrue(response.json()["detail"])
        self.service.list.assert_not_called()

    def test_verified_subject_reaches_service(self):
        response = self.client.get("/api/v1/sessions/", HTTP_AUTHORIZATION=self.bearer())
        self.assertEqual(response.status_code, 200)
        self.service.list.assert_called_once_with(self.claims["sub"])

    def test_missing_token(self):
        self.assert_unauthorized()

    def test_malformed_token(self):
        for header in ("Bearer", "Bearer invalid", "Bearer a b", "Basic invalid"):
            with self.subTest(header=header):
                self.assert_unauthorized(header)

    def test_expired(self):
        self.claims["exp"] = int(time()) - 60
        self.assert_unauthorized(self.bearer())

    def test_wrong_signature(self):
        self.assert_unauthorized(self.bearer(key=ec.generate_private_key(ec.SECP256R1())))

    def test_unknown_key(self):
        self.assert_unauthorized(self.bearer(kid="unknown"))

    def test_disallowed_algorithm(self):
        key = ec.generate_private_key(ec.SECP384R1())
        token = jwt.encode(self.claims, key, algorithm="ES384", headers={"kid": "test"})
        self.assert_unauthorized(f"Bearer {token}")

    def test_wrong_issuer(self):
        self.claims["iss"] = "https://other.supabase.co/auth/v1"
        self.assert_unauthorized(self.bearer())

    def test_wrong_audience(self):
        self.claims["aud"] = "other"
        self.assert_unauthorized(self.bearer())

    def test_invalid_subject(self):
        self.claims["sub"] = "invalid"
        self.assert_unauthorized(self.bearer())

    def test_required_claims(self):
        for name in tuple(self.claims):
            with self.subTest(name=name):
                value = self.claims.pop(name)
                self.assert_unauthorized(self.bearer())
                self.claims[name] = value

    def test_health_is_public(self):
        response = self.client.get("/api/v1/health/", HTTP_AUTHORIZATION="Bearer invalid")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})
