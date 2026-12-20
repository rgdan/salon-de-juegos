"""Creacion de partidas (rondas) a partir del plan de la sesion (SDJ-13)."""

from __future__ import annotations

import copy

from .. import engines
from ..models import GameRound, GameSession


def start_round(session: GameSession, index: int) -> GameRound:
    """Crea la partida `index` del plan con el estado inicial que entrega su motor.

    Guarda el juego, la configuracion y la VERSION del motor vigente en ese momento, de
    modo que la partida siempre se reanude con las reglas con que empezo.

    Debe llamarse dentro de la transaccion que cambia la sesion (`locked_session`).
    Lo usan quien activa la primera partida (SDJ-15) y quien avanza a la siguiente (SDJ-17).
    """
    if not 0 <= index < len(session.plan):
        raise ValueError(f"The plan has no round {index}.")
    entry = session.plan[index]
    game, config = entry["game"], entry["config"]
    version = engines.current_version(game)
    state = engines.get(game, version).start(copy.deepcopy(config))
    return GameRound.objects.create(
        session=session, index=index, game=game, config=config, engine_version=version, state=state
    )
