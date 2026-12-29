from dataclasses import dataclass
from functools import lru_cache
from math import isfinite
from time import time
from uuid import UUID

import jwt
from django.conf import settings
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

ISSUED_AT_SKEW_SECONDS = 2


@dataclass(frozen=True)
# Identidad mínima que DRF necesita para aceptar una cuenta de Supabase.
class SupabaseUser:
    sub: str
    is_authenticated = True


@lru_cache(maxsize=1)
def jwks_client(url: str) -> jwt.PyJWKClient:
    # Reutilizar el cliente conserva la caché JWKS entre solicitudes.
    return jwt.PyJWKClient(url, timeout=5)


# Valida firma, emisor, audiencia y vigencia antes de confiar en el identificador de usuario.
def verify_token(token: bytes) -> SupabaseUser:
    header = jwt.get_unverified_header(token)
    kid = header.get("kid")
    if not isinstance(kid, str) or not kid or header.get("alg") not in settings.SUPABASE_JWT_ALGORITHMS:
        raise jwt.InvalidTokenError()

    key = jwks_client(settings.SUPABASE_JWKS_URL).get_signing_key(kid)
    claims = jwt.decode(
        token,
        key,
        algorithms=settings.SUPABASE_JWT_ALGORITHMS,
        issuer=settings.SUPABASE_JWT_ISSUER,
        audience=settings.SUPABASE_JWT_AUDIENCE,
        options={"require": ["exp", "iss", "aud", "sub"], "verify_iat": False},
    )
    # Solo iat admite dos segundos de desfase; exp y nbf conservan la validación estricta.
    if "iat" in claims:
        issued_at = claims["iat"]
        if type(issued_at) not in (int, float) or not isfinite(issued_at):
            raise jwt.exceptions.InvalidIssuedAtError()
        if issued_at > time() + ISSUED_AT_SKEW_SECONDS:
            raise jwt.exceptions.ImmatureSignatureError()
    sub = claims["sub"]
    if str(UUID(sub)) != sub:
        raise jwt.exceptions.InvalidSubjectError()
    return SupabaseUser(sub)


# Adapta el token Bearer de Supabase al mecanismo de autenticación de DRF.
class SupabaseAuthentication(BaseAuthentication):
    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if not parts or parts[0].lower() != b"bearer":
            return None
        if len(parts) != 2 or not settings.SUPABASE_URL:
            raise AuthenticationFailed("Invalid or expired access token.")
        try:
            user = verify_token(parts[1])
        except (jwt.PyJWTError, ValueError, TypeError, OverflowError) as exc:
            raise AuthenticationFailed("Invalid or expired access token.") from exc
        return user, None

    def authenticate_header(self, request):
        return "Bearer"
