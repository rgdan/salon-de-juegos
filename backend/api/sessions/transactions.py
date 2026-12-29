"""Todas las mutaciones bloquean la misma fila para coordinar ingreso, jugadas y cambios de ciclo de vida."""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass

from django.core.exceptions import ValidationError
from django.db import transaction

from ..errors import ApiError, ErrorCode
from ..models import GameSession


@dataclass
# La sesión y el asiento ya comprobado se pasan juntos a las reglas de aplicación.
class Access:
    session: GameSession
    seat: int  # 0 anfitrión, 1 invitado


# La consulta puede bloquear la sesión para serializar las mutaciones.
def _fetch(session_id: str, *, lock: bool) -> GameSession:
    queryset = GameSession.objects.prefetch_related("participants")
    if lock:
        # El bloqueo de la sesión basta; los participantes no requieren un bloqueo adicional.
        queryset = queryset.select_for_update(of=("self",))
    try:
        return queryset.get(pk=session_id)
    except (GameSession.DoesNotExist, ValidationError, ValueError):
        raise ApiError(ErrorCode.NOT_FOUND, "Session not found.") from None


# El asiento se resuelve a partir de los participantes registrados, nunca del cliente.
def _seat_of(session: GameSession, actor: str) -> int:
    for participant in session.participants.all():
        if participant.user_sub == actor:
            return participant.seat
    raise ApiError(ErrorCode.FORBIDDEN, "You do not have access to this session.")


# Una lectura comprueba pertenencia sin bloquear nuevas jugadas.
def read_session(session_id: str, actor: str) -> Access:
    session = _fetch(session_id, lock=False)
    return Access(session, _seat_of(session, actor))


@contextmanager
def locked_session(session_id: str, actor: str, *, revision: int) -> Generator[Access, None, None]:
    """El segundo cambio concurrente espera y, si su revisión quedó vieja, recibe un 409."""
    with transaction.atomic():
        session = _fetch(session_id, lock=True)
        access = Access(session, _seat_of(session, actor))
        if session.revision != revision:
            raise ApiError(ErrorCode.STALE_REVISION, "The session changed. Refresh and try again.")
        # La revisión cambia solo si toda la operación termina correctamente.
        yield access
        session.revision += 1
        session.save()
