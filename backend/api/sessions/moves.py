"""La jugada usa estado de Postgres dentro de locked_session; cualquier rechazo revierte la transacción."""

from __future__ import annotations

import copy
from typing import Any

from .. import engines
from ..errors import ApiError, ErrorCode
from ..models import GameRound, RoundStatus, SessionPhase, SessionStatus
from .automatic import respond
from .progression import finish_round
from .transactions import Access


# Aplica una jugada a la ronda activa y acredita puntos al alcanzar el resultado terminal.
def play(access: Access, action: dict[str, Any]) -> list[dict[str, Any]]:
    session = access.session
    if session.status != SessionStatus.ACTIVE:
        raise ApiError(ErrorCode.SESSION_NOT_ACTIVE, "Moves are only accepted while the session is active.")
    if session.phase != SessionPhase.PLAYING:
        raise ApiError(ErrorCode.CONFLICT, "No round is being played right now.")

    round_ = GameRound.objects.filter(
        session=session, index=session.round_index, status=RoundStatus.IN_PROGRESS
    ).first()
    if round_ is None:
        raise ApiError(ErrorCode.CONFLICT, "There is no round in progress.")

    engine = engines.get(round_.game, round_.engine_version)

    # La proyección permite validar turno y fin de ronda igual para todos los motores.
    view = engine.project(round_.state, round_.config, access.seat)
    if view["step"] == "over":
        raise ApiError(ErrorCode.INVALID_MOVE, "This round is over.")
    if view["turn"] != access.seat:
        raise ApiError(ErrorCode.NOT_YOUR_TURN, "It is not your turn.")

    round_.state = engine.apply(copy.deepcopy(round_.state), round_.config, access.seat, action)
    updated = engine.project(round_.state, round_.config, access.seat)
    # El rival automático juega en la misma transacción, así que nunca queda un turno suyo pendiente.
    updated, frames = respond(session, round_, updated, access.seat)
    # Solo la jugada que termina la ronda acredita puntos.
    if updated["step"] == "over":
        finish_round(session, round_, updated["result"])
    else:
        round_.save(update_fields=["state"])
    return frames
