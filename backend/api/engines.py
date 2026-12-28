"""Los motores son independientes de HTTP y Postgres. Cada ronda conserva la versión de sus reglas."""

from __future__ import annotations

from typing import Any, Protocol

from .errors import ApiError, ErrorCode


class Engine(Protocol):
    """El estado JSON es privado; los motores devuelven datos nuevos y rechazan jugadas con ApiError."""

    def start(self, config: dict[str, Any]) -> dict[str, Any]:
        ...

    def apply(self, state: dict[str, Any], config: dict[str, Any], seat: int, action: dict[str, Any]) -> dict[str, Any]:
        """El servicio valida acceso, revisión y turno; el motor valida las reglas del juego."""
        ...

    def project(self, state: dict[str, Any], config: dict[str, Any], viewer_seat: int) -> dict[str, Any]:
        """Expone el turno, la fase y las acciones permitidas; las cartas ocultas no revelan apariencia."""
        ...


_REGISTRY: dict[tuple[str, str], Engine] = {}
_CURRENT: dict[str, str] = {}


def register(game: str, version: str, engine: Engine, *, current: bool = True) -> None:
    """La versión vigente solo cambia para las rondas que se creen después del registro."""
    _REGISTRY[(game, version)] = engine
    if current:
        _CURRENT[game] = version


def current_version(game: str) -> str:
    try:
        return _CURRENT[game]
    except KeyError:
        raise ApiError(ErrorCode.NOT_IMPLEMENTED, f"No engine registered for {game}.") from None


def get(game: str, version: str) -> Engine:
    try:
        return _REGISTRY[(game, version)]
    except KeyError:
        raise ApiError(ErrorCode.NOT_IMPLEMENTED, f"No engine registered for {game} {version}.") from None
