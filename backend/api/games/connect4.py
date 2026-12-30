"""El tablero guarda el asiento en cada celda; None identifica celdas libres y turn=None indica fin de ronda."""

from __future__ import annotations

import copy
from typing import Any

from ..errors import ApiError, ErrorCode

# El tablero clásico es 6 x 7; el anfitrión puede elegir de 3 a 20 filas y columnas.
DEFAULT_ROWS, DEFAULT_COLUMNS = 6, 7
MIN_SIZE, MAX_SIZE = 3, 20
# Las rondas anteriores conservan la regla clásica de cuatro fichas.
DEFAULT_TO_WIN = 4

# Cada asiento conserva su color y símbolo para distinguir fichas sin depender solo del color.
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

DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


def _invalid(message: str) -> ApiError:
    return ApiError(ErrorCode.INVALID_MOVE, message)


def size_error(rows: Any, columns: Any, to_win: Any = None) -> str | None:
    """Regla única del tamaño: la comparten el validador de la API y el motor."""
    for value in (rows, columns):
        if isinstance(value, bool) or not isinstance(value, int) or not MIN_SIZE <= value <= MAX_SIZE:
            return f"Rows and columns must be integers from {MIN_SIZE} to {MAX_SIZE}."
    # La cadena debe caber en al menos una dirección horizontal o vertical.
    if to_win is not None and (type(to_win) is not int or not MIN_SIZE <= to_win <= max(rows, columns)):
        return f"Winning length must be an integer from {MIN_SIZE} to {max(rows, columns)}."
    return None


def _line_length(grid: list[list[int | None]], row: int, column: int, seat: int) -> int:
    """Cuenta en ambos sentidos desde la última ficha; cualquier línea nueva pasa por ella."""
    # Las medidas salen de la cuadrícula guardada, así que las rondas anteriores conservan su tamaño.
    rows, columns = len(grid), len(grid[0])
    best = 1
    for d_row, d_col in DIRECTIONS:
        count = 1
        for sign in (1, -1):
            r, c = row + sign * d_row, column + sign * d_col
            while 0 <= r < rows and 0 <= c < columns and grid[r][c] == seat:
                count += 1
                r, c = r + sign * d_row, c + sign * d_col
        best = max(best, count)
    return best


# Implementa la gravedad, la detección de líneas y la vista autorizada de Conecta N.
class Connect4Engine:
# La ronda comienza vacía con el turno del anfitrión.
    def start(self, config: dict[str, Any]) -> dict[str, Any]:
        if config.get("tokens") not in TOKENS:
            raise _invalid("Unknown token style.")
        # Sin medidas en la configuración (rondas anteriores) se usa el tablero clásico.
        rows = config.get("rows", DEFAULT_ROWS)
        columns = config.get("columns", DEFAULT_COLUMNS)
        if message := size_error(rows, columns, config.get("to_win")):
            raise _invalid(message)
        return {
            "grid": [[None] * columns for _ in range(rows)],
            "turn": 0,
            "winner": None,
            "over": False,
        }

# La jugada se calcula sobre una copia para no alterar el estado si falla la validación.
    def apply(self, state: dict[str, Any], config: dict[str, Any], seat: int, action: dict[str, Any]) -> dict[str, Any]:
        # La fila la decide el motor, no el cliente.
        if set(action) != {"type", "column"} or action["type"] != "drop":
            raise _invalid("The only action is drop with a column.")
        rows, columns = len(state["grid"]), len(state["grid"][0])
        column = action["column"]
        if isinstance(column, bool) or not isinstance(column, int) or not 0 <= column < columns:
            raise _invalid("The column does not exist.")

        row = next((r for r in range(rows - 1, -1, -1) if state["grid"][r][column] is None), None)
        if row is None:
            raise ApiError(ErrorCode.COLUMN_FULL, "The column has no free cells.")

        new = copy.deepcopy(state)
        new["grid"][row][column] = seat
        # La última casilla libre también puede completar una línea ganadora.
        if _line_length(new["grid"], row, column, seat) >= config.get("to_win", min(DEFAULT_TO_WIN, max(rows, columns))):
            new.update(over=True, winner=seat, turn=None)
        elif all(cell is not None for cell in new["grid"][0]):
            new.update(over=True, winner=None, turn=None)
        else:
            new["turn"] = 1 - seat
        return new

# Una columna se habilita únicamente para el jugador que tiene el turno y dispone de espacio.
    def project(self, state: dict[str, Any], config: dict[str, Any], viewer_seat: int) -> dict[str, Any]:
        looks = TOKENS[config["tokens"]]
        rows, columns = len(state["grid"]), len(state["grid"][0])
        cells = []
        for row in range(rows):
            for column in range(columns):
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

        free = [c for c in range(columns) if state["grid"][0][c] is None]
        can_play = not state["over"] and state["turn"] == viewer_seat
        controls = [{"type": "drop", "column": c, "enabled": can_play and c in free} for c in range(columns)]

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
            "board": {"rows": rows, "columns": columns, "cells": cells, "controls": controls},
            "turn": state["turn"],
            "score": None,
            "available_actions": [{"type": "drop", "column": c} for c in free] if can_play else [],
            "result": result,
        }
