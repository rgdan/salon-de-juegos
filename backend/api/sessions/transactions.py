"""Regla de transaccion compartida por todo lo que cambia una sesion.

Aceptar ingreso, suspender, reanudar, cancelar, avanzar y jugar usan
`locked_session`, asi que se coordinan sobre la MISMA fila:

1. abre una transaccion y bloquea la sesion (`SELECT ... FOR UPDATE`);
2. comprueba que quien llama participa (403) y que la revision que vio es la
   vigente (409 `stale_revision`);
3. deja que el llamador cambie la sesion;
4. sube la `revision` en uno y confirma todo junto, o revierte todo si algo falla.

Con dos cambios simultaneos, el segundo espera el bloqueo, ve la revision nueva y
recibe `stale_revision`: queda un unico estado coherente y el cliente refresca.
"""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass

from django.core.exceptions import ValidationError
from django.db import transaction

from ..errors import ApiError, ErrorCode
from ..models import GameSession


@dataclass
class Access:
    session: GameSession
    seat: int  # asiento de quien llama (0 anfitrion, 1 invitado)
    actor: str


def _fetch(session_id: str, *, lock: bool) -> GameSession:
    queryset = GameSession.objects.prefetch_related("participants")
    if lock:
        # `of=("self",)`: solo se bloquea la sesion, no las filas de los participantes.
        queryset = queryset.select_for_update(of=("self",))
    try:
        return queryset.get(pk=session_id)
    except (GameSession.DoesNotExist, ValidationError, ValueError):
        raise ApiError(ErrorCode.NOT_FOUND, "Session not found.") from None


def _seat_of(session: GameSession, actor: str) -> int:
    for participant in session.participants.all():
        if participant.user_sub == actor:
            return participant.seat
    raise ApiError(ErrorCode.FORBIDDEN, "You do not have access to this session.")


def read_session(session_id: str, actor: str) -> Access:
    """Lectura sin bloqueo. 404 si no existe, 403 si `actor` no participa."""
    session = _fetch(session_id, lock=False)
    return Access(session, _seat_of(session, actor), actor)


@contextmanager
def locked_session(session_id: str, actor: str, *, revision: int | None = None) -> Generator[Access, None, None]:
    """Bloquea la sesion, valida acceso y revision, y sube la revision al salir sin error."""
    with transaction.atomic():
        session = _fetch(session_id, lock=True)
        access = Access(session, _seat_of(session, actor), actor)
        if revision is not None and session.revision != revision:
            raise ApiError(ErrorCode.STALE_REVISION, "The session changed. Refresh and try again.")
        yield access
        session.revision += 1
        session.save()
