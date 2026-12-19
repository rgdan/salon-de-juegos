"""Registro de motores de juego, por identificador de juego y version.

Cada partida guarda el `game` y la `engine_version` con que se jugo
(GameRound), y la sesion resuelve el motor aqui para reanudarla con las mismas
reglas. Los motores concretos los entregan SDJ-18 (Memoria) y SDJ-20 (4 en
Linea) y los registra SDJ-13.

Hoy el contrato solo exige `project`, que es lo que necesita leer o reanudar una
sesion. SDJ-13 lo amplia con `start` y `apply` (iniciar y aplicar jugadas); un
motor adicional se anade registrandolo con `register(...)`, sin tocar las vistas.
"""

from __future__ import annotations

from typing import Any, Protocol

from .errors import ApiError, ErrorCode


class Engine(Protocol):
    def project(self, state: dict[str, Any], config: dict[str, Any], viewer_seat: int) -> dict[str, Any]:
        """Devuelve la ronda visible para `viewer_seat` (esquema `Round` del contrato).

        Recibe el estado INTERNO y devuelve solo lo que ese jugador puede ver: una
        carta oculta de Memoria nunca lleva color ni simbolo.
        """
        ...


_REGISTRY: dict[tuple[str, str], Engine] = {}


def register(game: str, version: str, engine: Engine) -> None:
    _REGISTRY[(game, version)] = engine


def unregister(game: str, version: str) -> None:
    _REGISTRY.pop((game, version), None)


def get(game: str, version: str) -> Engine:
    try:
        return _REGISTRY[(game, version)]
    except KeyError:
        raise ApiError(ErrorCode.NOT_IMPLEMENTED, f"No engine registered for {game} {version}.") from None
