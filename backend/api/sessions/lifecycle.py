"""Las transiciones se aplican con la sesión bloqueada; suspender conserva fase, turno y estado de ronda."""

from __future__ import annotations

from django.utils import timezone

from ..errors import ApiError, ErrorCode
from ..models import GameRound, RoundStatus, SessionPhase, SessionStatus
from .rounds import start_round
from .transactions import Access

TERMINAL = (SessionStatus.CANCELLED, SessionStatus.FINISHED)
HOST_SEAT = 0


# Conserva el estado de la ronda y la fase para continuar después.
def suspend(access: Access) -> None:
    session = access.session
    if session.status != SessionStatus.ACTIVE:
        raise ApiError(ErrorCode.SESSION_NOT_ACTIVE, "Only an active session can be suspended.")
    session.status = SessionStatus.SUSPENDED


# Restablece una sesión suspendida sin crear una ronda nueva.
def resume(access: Access) -> None:
    session = access.session
    if session.status in TERMINAL:
        raise ApiError(ErrorCode.SESSION_NOT_ACTIVE, "This session is closed.")
    if session.status != SessionStatus.SUSPENDED:
        raise ApiError(ErrorCode.CONFLICT, "Only a suspended session can be resumed.")
    session.status = SessionStatus.ACTIVE


# El cierre es definitivo; conserva puntos previos pero descarta la ronda en curso.
def cancel(access: Access) -> None:
    session = access.session
    if session.status in TERMINAL:
        raise ApiError(ErrorCode.SESSION_NOT_ACTIVE, "This session is already closed.")
    if session.status == SessionStatus.WAITING and access.seat != HOST_SEAT:
        raise ApiError(ErrorCode.FORBIDDEN, "Only the host can cancel a session that is waiting.")
    # Una ronda cancelada no aporta puntos.
    GameRound.objects.filter(session=session, status=RoundStatus.IN_PROGRESS).update(
        status=RoundStatus.CANCELLED, finished_at=timezone.now()
    )
    session.status = SessionStatus.CANCELLED
    session.phase = None


# El anfitrión inicia la siguiente ronda cuando la actual ya terminó.
def advance(access: Access) -> None:
    session = access.session
    if access.seat != HOST_SEAT:
        raise ApiError(ErrorCode.FORBIDDEN, "Only the host can advance.")
    if session.status != SessionStatus.ACTIVE:
        raise ApiError(ErrorCode.SESSION_NOT_ACTIVE, "Only an active session can advance.")
    following = session.round_index + 1
    if session.phase != SessionPhase.BETWEEN_ROUNDS or following >= len(session.plan):
        raise ApiError(ErrorCode.CONFLICT, "No next round is pending.")
    if not session.rounds.filter(index=session.round_index, status=RoundStatus.FINISHED).exists():
        raise ApiError(ErrorCode.CONFLICT, "The current round is not finished.")

    start_round(session, following)
    session.round_index = following
    session.phase = SessionPhase.PLAYING


ACTIONS = {"suspend": suspend, "resume": resume, "cancel": cancel, "advance": advance}
