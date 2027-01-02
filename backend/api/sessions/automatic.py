"""El rival automático ocupa el asiento libre y responde dentro de la transacción de la jugada humana."""

from __future__ import annotations

import copy
from typing import Any

from .. import engines
from ..errors import ApiError, ErrorCode
from ..games.connect4_auto import choose_column
from ..games.memory_auto import choose_memory_action
from ..models import GameRound, GameSession

# Los identificadores reales de cuenta son UUID, así que este valor reservado nunca coincide con uno.
AUTOMATIC_SUB = "automatic"
AUTOMATIC_SEAT = 1


def automatic_seat(session: GameSession) -> int | None:
    """Devuelve el asiento del rival automático, o None si la sesión es de dos jugadores."""
    for participant in session.participants.all():
        if participant.user_sub == AUTOMATIC_SUB:
            return participant.seat
    return None


def respond(
    session: GameSession, round_: GameRound, view: dict[str, Any], viewer_seat: int
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    seat = automatic_seat(session)
    if seat is None or view["step"] == "over" or view["turn"] != seat:
        return view, []
    engine = engines.get(round_.game, round_.engine_version)
    if round_.game == "memory":
        frames = []
        # Como máximo se oculta un fallo y se revela cada carta una vez.
        for _ in range(1 + len(view["board"]["cells"])):
            frames.append(view)
            public = engine.project(round_.state, round_.config, seat)
            if not public["available_actions"]:
                raise ApiError(ErrorCode.CONFLICT, "No legal automatic move.")
            action = choose_memory_action(public)
            round_.state = engine.apply(round_.state, round_.config, seat, action)
            view = engine.project(round_.state, round_.config, viewer_seat)
            if view["step"] == "over" or view["turn"] != seat:
                return view, frames
        raise ApiError(ErrorCode.CONFLICT, "Automatic turn exceeded the board limit.")

    if round_.game != "connect4":
        raise ApiError(ErrorCode.CONFLICT, "No automatic strategy for this game.")
    column = choose_column(engine, round_.state, round_.config, seat)
    round_.state = engine.apply(copy.deepcopy(round_.state), round_.config, seat, {"type": "drop", "column": column})
    return engine.project(round_.state, round_.config, viewer_seat), []
