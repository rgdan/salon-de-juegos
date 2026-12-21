"""Interfaz entre el procesador HTTP y la logica de aplicacion.

El procesador (api/views.py) solo enruta y transforma HTTP: valida el JSON,
llama a uno de estos servicios y serializa la proyeccion que devuelve. Las
decisiones de aplicacion (acceso, turno, revision, ciclo de vida) y de juego
(jugada valida) viven detras de esta interfaz:

- ProfileService  -> SDJ-9  (perfil por `sub` de Supabase)
- SessionService  -> SDJ-15/16 (sesiones, ciclo de vida) y SDJ-13 (jugadas y motores)

Contrato comun de los metodos:
- `actor` es la identidad verificada (`sub` del JWT). Nunca viene del cuerpo.
- Devuelven diccionarios con la forma de los esquemas `Profile`,
  `SessionProjection` o `SessionSummary` de docs/api/openapi.yaml.
- Fallan con `ApiError(codigo)`; el handler lo traduce al estado HTTP.
"""

from __future__ import annotations

from typing import Any, Protocol

from django.conf import settings
from django.utils.module_loading import import_string

from .errors import ApiError, ErrorCode

Projection = dict[str, Any]


class ProfileService(Protocol):
    def get(self, actor: str) -> dict[str, Any]: ...

    def update(self, actor: str, changes: dict[str, Any]) -> dict[str, Any]:
        """Aplica `nick` y/o `language` y devuelve el perfil guardado."""
        ...


class SessionService(Protocol):
    def list(self, actor: str) -> list[dict[str, Any]]:
        """Resumenes de las sesiones en las que participa `actor`."""
        ...

    def create(self, actor: str, rounds: list[dict[str, Any]]) -> Projection:
        """Crea la sesion con `actor` como anfitrion (asiento 0)."""
        ...

    def get(self, actor: str, session_id: str) -> Projection:
        """403 si `actor` no participa; 404 si no existe."""
        ...

    def join(self, actor: str, code: str) -> Projection:
        """`code` ya viene normalizado. invalid_code, room_full o session_closed."""
        ...

    def move(self, actor: str, session_id: str, revision: int, action: dict[str, Any]) -> Projection:
        """stale_revision, session_not_active, not_your_turn, invalid_move, column_full..."""
        ...

    def act(self, actor: str, session_id: str, revision: int, kind: str) -> Projection:
        """`kind`: suspend, resume, cancel o advance."""
        ...


def _unavailable():
    return ApiError(ErrorCode.NOT_IMPLEMENTED, "This service is not connected yet.")


class UnavailableProfileService:
    """Valor por defecto hasta que SDJ-9 conecte el perfil."""

    def get(self, actor):
        raise _unavailable()

    def update(self, actor, changes):
        raise _unavailable()


class UnavailableSessionService:
    """Base cuyos metodos responden 501 `not_implemented`.

    `DatabaseSessionService` (api/sessions/service.py) implementa hoy sesiones, ciclo de vida,
    jugadas y avance; esta clase queda como respuesta por defecto para lo que un servicio no cubra.
    """

    def list(self, actor):
        raise _unavailable()

    def create(self, actor, rounds):
        raise _unavailable()

    def get(self, actor, session_id):
        raise _unavailable()

    def join(self, actor, code):
        raise _unavailable()

    def move(self, actor, session_id, revision, action):
        raise _unavailable()

    def act(self, actor, session_id, revision, kind):
        raise _unavailable()


def get_profile_service() -> ProfileService:
    return import_string(settings.API_PROFILE_SERVICE)()


def get_session_service() -> SessionService:
    return import_string(settings.API_SESSION_SERVICE)()
