"""Las cartas se guardan por filas; el orden real solo existe en el estado privado del motor."""

from __future__ import annotations

import copy
from secrets import SystemRandom
from typing import Any

from ..errors import ApiError, ErrorCode

COLUMNS = 4
PAIRS = (
    {"color": "red", "symbol": "circle"},
    {"color": "blue", "symbol": "triangle"},
    {"color": "green", "symbol": "square"},
    {"color": "amber", "symbol": "star"},
    {"color": "purple", "symbol": "diamond"},
    {"color": "teal", "symbol": "cross"},
    {"color": "orange", "symbol": "heart"},
    {"color": "pink", "symbol": "hexagon"},
)


def _invalid(message: str) -> ApiError:
    return ApiError(ErrorCode.INVALID_MOVE, message)


def _position(action: dict[str, Any], rows: int) -> int:
    if set(action) != {"type", "row", "column"} or action["type"] != "reveal":
        raise _invalid("Expected reveal with a row and column.")
    row, column = action["row"], action["column"]
    if type(row) is not int or type(column) is not int or not (0 <= row < rows and 0 <= column < COLUMNS):
        raise _invalid("The card position does not exist.")
    return row * COLUMNS + column


def _result(scores: list[int]) -> dict[str, Any]:
    winner = None if scores[0] == scores[1] else scores.index(max(scores))
    points = [1, 1] if winner is None else [3 if s == winner else 0 for s in (0, 1)]
    return {
        "outcome": "draw" if winner is None else "win",
        "winner_seat": winner,
        "points": [{"seat": s, "points": points[s]} for s in (0, 1)],
    }


# Implementa la búsqueda de pares y decide cuándo cambiar de turno o mantenerlo.
class MemoryEngine:
# La cantidad de cartas depende de los pares elegidos, con un orden privado por ronda.
    def start(self, config: dict[str, Any]) -> dict[str, Any]:
        pairs = config.get("pairs")
        if set(config) != {"pairs"} or type(pairs) is not int or pairs not in (6, 8):
            raise _invalid("Memory requires 6 or 8 pairs.")
        cards = list(range(pairs)) * 2
        # El orden no debe ser predecible para ninguno de los jugadores.
        SystemRandom().shuffle(cards)
        return {
            "cards": cards,
            "matched": [None] * len(cards),
            "revealed": [],
            "turn": 0,
        }

# Si hay un par fallido pendiente, primero debe ocultarse; ningún otro movimiento es válido.
    def apply(self, state: dict[str, Any], config: dict[str, Any], seat: int, action: dict[str, Any]) -> dict[str, Any]:
        if state["turn"] is None:
            raise _invalid("This round is over.")
        if type(seat) is not int or seat != state["turn"]:
            raise ApiError(ErrorCode.NOT_YOUR_TURN, "It is not your turn.")

        new = copy.deepcopy(state)
        revealed = new["revealed"]
        if len(revealed) == 2:
            if action != {"type": "hide_pair"}:
                raise _invalid("Hide the previous pair first.")
            revealed.clear()
            return new

        index = _position(action, len(new["cards"]) // COLUMNS)
        if index in revealed or new["matched"][index] is not None:
            raise _invalid("Only hidden cards can be revealed.")
        revealed.append(index)
        if len(revealed) == 1:
            return new

        first, second = revealed
        if new["cards"][first] != new["cards"][second]:
            # El rival puede ver el par fallido antes de ocultarlo y hacer su jugada.
            new["turn"] = 1 - seat
            return new

        new["matched"][first] = new["matched"][second] = seat
        revealed.clear()
        if None not in new["matched"]:
            new["turn"] = None
        return new

# La proyección oculta las identidades de cartas tapadas y las acciones de otros asientos.
    def project(self, state: dict[str, Any], config: dict[str, Any], viewer_seat: int) -> dict[str, Any]:
        turn = state["turn"]
        step = "over" if turn is None else "hide_pending" if len(state["revealed"]) == 2 else "play"
        can_play = turn is not None and turn == viewer_seat
        actions = [{"type": "hide_pair"}] if can_play and step == "hide_pending" else []
        cells = []
        for index, owner in enumerate(state["matched"]):
            row, column = divmod(index, COLUMNS)
            if owner is not None:
                status = "matched"
            elif index in state["revealed"]:
                status = "revealed"
            else:
                status = "hidden"
                if can_play and step == "play":
                    actions.append({"type": "reveal", "row": row, "column": column})

            cells.append({
                "row": row,
                "column": column,
                "state": status,
                "appearance": None if status == "hidden" else dict(PAIRS[state["cards"][index]]),
                "seat": owner,
            })

        # Cada par tiene dos cartas registradas con el mismo asiento.
        scores = [state["matched"].count(s) // 2 for s in (0, 1)]
        return {
            "game": "memory",
            "config": {"pairs": config["pairs"]},
            "step": step,
            "board": {"rows": len(cells) // COLUMNS, "columns": COLUMNS, "cells": cells, "controls": None},
            "turn": turn,
            "score": [{"seat": s, "points": scores[s]} for s in (0, 1)],
            "available_actions": actions,
            "result": _result(scores) if step == "over" else None,
        }
