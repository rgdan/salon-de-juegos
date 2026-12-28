from __future__ import annotations

import copy

from .. import engines
from ..models import GameRound, GameSession


def start_round(session: GameSession, index: int) -> GameRound:
    """Fija la versión de reglas de la ronda dentro de la transacción que activa la sesión o avanza."""
    if not 0 <= index < len(session.plan):
        raise ValueError(f"The plan has no round {index}.")
    entry = session.plan[index]
    game, config = entry["game"], entry["config"]
    version = engines.current_version(game)
    state = engines.get(game, version).start(copy.deepcopy(config))
    return GameRound.objects.create(
        session=session, index=index, game=game, config=config, engine_version=version, state=state
    )
