"""Estrategia básica del jugador automático de Conecta N, sin niveles de dificultad."""

from __future__ import annotations

import random
from typing import Any

from ..engines import Engine


def _wins(engine: Engine, state: dict[str, Any], config: dict[str, Any], seat: int, column: int) -> bool:
    """Simula la jugada con las reglas del motor; ``apply`` trabaja sobre una copia del estado."""
    after = engine.apply(state, config, seat, {"type": "drop", "column": column})
    return bool(after["over"]) and after["winner"] == seat


def _gives_win(engine: Engine, state: dict[str, Any], config: dict[str, Any], seat: int, column: int) -> bool:
    """Indica si, tras jugar ``column``, el rival tendría una victoria inmediata."""
    after = engine.apply(state, config, seat, {"type": "drop", "column": column})
    if after["over"]:
        return False
    rival = 1 - seat
    return any(_wins(engine, after, config, rival, c) for c in _free_columns(after))


def _free_columns(state: dict[str, Any]) -> list[int]:
    return [c for c, cell in enumerate(state["grid"][0]) if cell is None]


# Gana si puede, bloquea la victoria inmediata del rival, evita regalarla y prefiere el centro.
def choose_column(engine: Engine, state: dict[str, Any], config: dict[str, Any], seat: int) -> int:
    legal = _free_columns(state)
    if not legal:
        raise ValueError("The board has no free columns.")
    for column in legal:
        if _wins(engine, state, config, seat, column):
            return column
    rival = 1 - seat
    for column in legal:
        if _wins(engine, state, config, rival, column):
            return column
    safe = [c for c in legal if not _gives_win(engine, state, config, seat, c)] or legal
    middle = (len(state["grid"][0]) - 1) / 2
    closest = min(abs(c - middle) for c in safe)
    return random.choice([c for c in safe if abs(c - middle) == closest])
