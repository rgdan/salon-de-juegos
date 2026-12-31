"""El rival automático ocupa el asiento libre y responde dentro de la transacción de la jugada humana."""

from __future__ import annotations

import copy
from typing import Any

from .. import engines
from ..games.connect4_auto import choose_column
from ..models import GameRound, GameSession

# Los identificadores reales de cuenta son UUID, así que este valor reservado nunca coincide con uno.
AUTOMATIC_SUB = "automatic"
AUTOMATIC_SEAT = 1
# Solo hay estrategia para Conecta N; Memoria no se ofrece contra el rival automático.
STRATEGIES = {"connect4": choose_column}


def automatic_seat(session: GameSession) -> int | None:
    """Devuelve el asiento del rival automático, o None si la sesión es de dos jugadores."""
    for participant in session.participants.all():
        if participant.user_sub == AUTOMATIC_SUB:
            return participant.seat
    return None


# Aplica la respuesta del rival si el turno pasó a su asiento; devuelve la proyección vigente.
def respond(session: GameSession, round_: GameRound, view: dict[str, Any]) -> dict[str, Any]:
    seat = automatic_seat(session)
    if seat is None or view["step"] == "over" or view["turn"] != seat:
        return view
    engine = engines.get(round_.game, round_.engine_version)
    column = STRATEGIES[round_.game](engine, round_.state, round_.config, seat)
    round_.state = engine.apply(copy.deepcopy(round_.state), round_.config, seat, {"type": "drop", "column": column})
    return engine.project(round_.state, round_.config, seat)
