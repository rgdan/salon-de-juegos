"""Ciclo de vida de la sesion: suspender, reanudar y cancelar (SDJ-16).

Cada funcion recibe el `Access` que entrega `locked_session`, asi que la sesion
ya esta bloqueada y la revision ya fue comprobada. Aqui solo se decide la
transicion; la revision la sube el bloqueo al salir.

    waiting   --cancel (solo anfitrion)--> cancelled
    active    --suspend--> suspended --resume--> active
    active | suspended --cancel--> cancelled
    cancelled y finished son terminales.

Suspender y reanudar NO tocan `phase`, `round_index` ni el estado de la partida:
por eso, al reanudar, vuelven exactos el turno, el tablero, el marcador, el
resultado entre rondas y, en Memoria, una carta revelada o un par pendiente.
"""

from __future__ import annotations

from django.utils import timezone

from ..errors import ApiError, ErrorCode
from ..models import GameRound, RoundStatus, SessionStatus
from .transactions import Access

TERMINAL = (SessionStatus.CANCELLED, SessionStatus.FINISHED)
HOST_SEAT = 0


def suspend(access: Access) -> None:
    session = access.session
    if session.status != SessionStatus.ACTIVE:
        raise ApiError(ErrorCode.SESSION_NOT_ACTIVE, "Only an active session can be suspended.")
    session.status = SessionStatus.SUSPENDED


def resume(access: Access) -> None:
    session = access.session
    if session.status in TERMINAL:
        raise ApiError(ErrorCode.SESSION_NOT_ACTIVE, "This session is closed.")
    if session.status != SessionStatus.SUSPENDED:
        raise ApiError(ErrorCode.CONFLICT, "Only a suspended session can be resumed.")
    session.status = SessionStatus.ACTIVE


def cancel(access: Access) -> None:
    session = access.session
    if session.status in TERMINAL:
        raise ApiError(ErrorCode.SESSION_NOT_ACTIVE, "This session is already closed.")
    if session.status == SessionStatus.WAITING and access.seat != HOST_SEAT:
        raise ApiError(ErrorCode.FORBIDDEN, "Only the host can cancel a session that is waiting.")
    # La partida en curso no puntua: queda cancelada y fuera del calculo del marcador.
    GameRound.objects.filter(session=session, status=RoundStatus.IN_PROGRESS).update(
        status=RoundStatus.CANCELLED, finished_at=timezone.now()
    )
    session.status = SessionStatus.CANCELLED
    session.phase = None  # sesion terminal: sin fase


ACTIONS = {"suspend": suspend, "resume": resume, "cancel": cancel}
