"""El servicio llama estas operaciones dentro de una transacción."""

import secrets
import string
from typing import Any

from ..errors import ApiError, ErrorCode
from ..models import GameSession, SessionPhase, SessionStatus
from .automatic import AUTOMATIC_SEAT, AUTOMATIC_SUB
from .lifecycle import HOST_SEAT
from .rounds import start_round
from .transactions import Access

CODE_ALPHABET = string.ascii_uppercase + string.digits
MAX_CODE_ATTEMPTS = 5
GUEST_SEAT = 1
TWO_PLAYERS, SOLO = "two_players", "solo"


def _generate_code() -> str:
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(6))


# El anfitrión ocupa el asiento cero; en modo individual el rival automático toma el otro y la partida empieza ya.
def create_session(actor: str, rounds: list[dict[str, Any]], mode: str = TWO_PLAYERS) -> Access:
    for _ in range(MAX_CODE_ATTEMPTS):
        # La restricción única permite reintentar incluso una colisión concurrente.
        session, created = GameSession.objects.get_or_create(
            code=_generate_code(), defaults={"host_sub": actor, "plan": rounds}
        )
        if created:
            session.participants.create(user_sub=actor, seat=HOST_SEAT)
            if mode == SOLO:
                session.participants.create(user_sub=AUTOMATIC_SUB, seat=AUTOMATIC_SEAT)
                session.status = SessionStatus.ACTIVE
                session.phase = SessionPhase.PLAYING
                start_round(session, 0)
                session.revision += 1
                session.save(update_fields=["status", "phase", "revision", "updated_at"])
            return Access(session, HOST_SEAT)
    raise ApiError(ErrorCode.CONFLICT, "Could not allocate a session code. Try again.")


# El ingreso usa el mismo bloqueo que las mutaciones para coordinar el inicio de la partida.
def join_session(actor: str, code: str) -> Access:
    try:
        session = GameSession.objects.select_for_update().get(code=code)
    except GameSession.DoesNotExist:
        raise ApiError(ErrorCode.INVALID_CODE, "No session matches that code.") from None

    # El bloqueo de sesión impide que dos invitados tomen el último asiento.
    seats = dict(session.participants.values_list("user_sub", "seat"))
    # Repetir un ingreso devuelve la sesión sin crear otro participante.
    if actor in seats:
        return Access(session, seats[actor])
    if session.status in (SessionStatus.WAITING, SessionStatus.ACTIVE) and len(seats) >= 2:
        raise ApiError(ErrorCode.ROOM_FULL, "The session already has two players.")
    if session.status != SessionStatus.WAITING:
        raise ApiError(ErrorCode.SESSION_CLOSED, "The session no longer accepts players.")

    session.participants.create(user_sub=actor, seat=GUEST_SEAT)
    session.status = SessionStatus.ACTIVE
    session.phase = SessionPhase.PLAYING
    start_round(session, 0)
    session.revision += 1
    session.save(update_fields=["status", "phase", "revision", "updated_at"])
    return Access(session, GUEST_SEAT)
