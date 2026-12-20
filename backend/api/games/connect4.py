"""Motor de 4 en Linea (SDJ-20): cuadricula de 6 filas por 7 columnas.

Implementa el contrato `api.engines.Engine` (`start`, `apply`, `project`). Es logica
pura: no toca la base de datos ni HTTP. Antes de llamar a `apply`, el servicio de
jugadas (SDJ-13) ya comprobo acceso, revision, sesion activa, partida sin terminar y
turno; aqui solo se validan las reglas propias del juego.

Estado interno (JSON):
    grid    lista de 6 filas (la 0 es la de arriba) con 7 casillas: None o el asiento (0/1)
    turn    asiento con el turno, o None cuando la partida termino
    winner  asiento ganador, o None
    over    True cuando la partida termino (victoria o empate)
"""

from __future__ import annotations

import copy
from typing import Any

from ..errors import ApiError, ErrorCode

ROWS, COLUMNS, TO_WIN = 6, 7, 4

# Estilo de fichas -> apariencia de (asiento 0, asiento 1). Color y simbolo van juntos para
# distinguir las fichas sin depender del color. El asiento 0 (anfitrion, mueve primero) usa la
# primera ficha de cada estilo.
TOKENS: dict[str, tuple[dict[str, str], dict[str, str]]] = {
    "sun_moon": (
        {"color": "amber", "symbol": "sun"},
        {"color": "indigo", "symbol": "moon"},
    ),
    "circle_diamond": (
        {"color": "red", "symbol": "circle"},
        {"color": "purple", "symbol": "diamond"},
    ),
}

# Direcciones de una linea: horizontal, vertical y las dos diagonales.
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


def _invalid(message: str) -> ApiError:
    return ApiError(ErrorCode.INVALID_MOVE, message)


def _line_length(grid: list[list[int | None]], row: int, column: int, seat: int) -> int:
    """Mayor numero de fichas consecutivas de `seat` que pasan por (row, column)."""
    best = 1
    for d_row, d_col in DIRECTIONS:
        count = 1
        for sign in (1, -1):
            r, c = row + sign * d_row, column + sign * d_col
            while 0 <= r < ROWS and 0 <= c < COLUMNS and grid[r][c] == seat:
                count += 1
                r, c = r + sign * d_row, c + sign * d_col
        best = max(best, count)
    return best


class Connect4Engine:
    def start(self, config: dict[str, Any]) -> dict[str, Any]:
        if config.get("tokens") not in TOKENS:
            raise _invalid("Unknown token style.")
        return {
            "grid": [[None] * COLUMNS for _ in range(ROWS)],
            "turn": 0,
            "winner": None,
            "over": False,
        }

    def apply(self, state: dict[str, Any], config: dict[str, Any], seat: int, action: dict[str, Any]) -> dict[str, Any]:
        # La accion solo puede ser `drop` con una columna: nada de fijar la fila.
        if set(action) != {"type", "column"} or action["type"] != "drop":
            raise _invalid("The only action is drop with a column.")
        column = action["column"]
        if isinstance(column, bool) or not isinstance(column, int) or not 0 <= column < COLUMNS:
            raise _invalid("The column does not exist.")

        # Gravedad: la ficha cae a la casilla libre mas baja de la columna.
        row = next((r for r in range(ROWS - 1, -1, -1) if state["grid"][r][column] is None), None)
        if row is None:
            raise ApiError(ErrorCode.COLUMN_FULL, "The column has no free cells.")

        new = copy.deepcopy(state)
        new["grid"][row][column] = seat
        # La victoria se comprueba ANTES que el empate: llenar el tablero con una jugada
        # ganadora es victoria, no empate.
        if _line_length(new["grid"], row, column, seat) >= TO_WIN:
            new.update(over=True, winner=seat, turn=None)
        elif all(cell is not None for cell in new["grid"][0]):
            new.update(over=True, winner=None, turn=None)
        else:
            new["turn"] = 1 - seat
        return new

    def project(self, state: dict[str, Any], config: dict[str, Any], viewer_seat: int) -> dict[str, Any]:
        looks = TOKENS[config["tokens"]]
        cells = []
        for row in range(ROWS):
            for column in range(COLUMNS):
                owner = state["grid"][row][column]
                cells.append(
                    {
                        "row": row,
                        "column": column,
                        "state": "empty" if owner is None else "filled",
                        "appearance": None if owner is None else dict(looks[owner]),
                        "seat": owner,
                    }
                )

        free = [c for c in range(COLUMNS) if state["grid"][0][c] is None]
        can_play = not state["over"] and state["turn"] == viewer_seat
        controls = [{"type": "drop", "column": c, "enabled": can_play and c in free} for c in range(COLUMNS)]

        result = None
        if state["over"]:
            winner = state["winner"]
            points = [1, 1] if winner is None else [3 if s == winner else 0 for s in (0, 1)]
            result = {
                "outcome": "draw" if winner is None else "win",
                "winner_seat": winner,
                "points": [{"seat": s, "points": points[s]} for s in (0, 1)],
            }

        return {
            "game": "connect4",
            "config": copy.deepcopy(config),
            "step": "over" if state["over"] else "play",
            "board": {"rows": ROWS, "columns": COLUMNS, "cells": cells, "controls": controls},
            "turn": state["turn"],
            "score": None,
            "available_actions": [{"type": "drop", "column": c} for c in free] if can_play else [],
            "result": result,
        }
