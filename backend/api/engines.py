"""Registro de motores de juego, por identificador de juego y version.

Un motor es la logica pura de UN juego (Memoria, 4 en Linea...). No toca la base
de datos ni HTTP: recibe el estado autoritativo ya cargado y devuelve datos.

Cada partida guarda el `game` y la `engine_version` con que se creo
(GameRound), y el servicio resuelve el motor aqui, asi una partida en curso se
reanuda siempre con las reglas con que empezo, aunque despues se registre una
version nueva del motor.

Para anadir un motor nuevo:
1. implementa las tres funciones de `Engine` (abajo);
2. registralo en `api/games/__init__.py` con `engines.register(game, version, engine)`.
No hay que tocar vistas, servicios ni el contrato HTTP.
"""

from __future__ import annotations

from typing import Any, Protocol

from .errors import ApiError, ErrorCode


class Engine(Protocol):
    """Contrato que implementa cada juego.

    Reglas comunes a las tres funciones:
    - `state` es un diccionario serializable a JSON y es PRIVADO: contiene lo que un
      jugador no debe ver (por ejemplo, el orden real de las cartas). Nunca sale tal
      cual por el API; solo sale lo que devuelve `project`.
    - No modifican sus argumentos: devuelven datos nuevos.
    - Rechazan lo invalido lanzando `ApiError` (`invalid_move`, `column_full`,
      `not_your_turn`...). Un rechazo no debe dejar efectos: el servicio descarta todo.
    """

    def start(self, config: dict[str, Any]) -> dict[str, Any]:
        """Estado inicial de una partida con la configuracion elegida por el anfitrion."""
        ...

    def apply(self, state: dict[str, Any], config: dict[str, Any], seat: int, action: dict[str, Any]) -> dict[str, Any]:
        """Aplica la accion de `seat` y devuelve el estado NUEVO.

        El servicio ya comprobo acceso, revision, que la sesion este activa y que sea
        el turno de `seat`. Aqui se valida la jugada segun las reglas del juego.
        """
        ...

    def project(self, state: dict[str, Any], config: dict[str, Any], viewer_seat: int) -> dict[str, Any]:
        """Devuelve la ronda visible para `viewer_seat` (esquema `Round` del contrato).

        Debe incluir `turn` (asiento con el turno, o `None`) y `step` (`over` cuando la
        partida termino). Una carta oculta de Memoria nunca lleva color ni simbolo, y
        `available_actions` solo trae lo que ese jugador puede enviar ahora.
        """
        ...


_REGISTRY: dict[tuple[str, str], Engine] = {}
_CURRENT: dict[str, str] = {}


def register(game: str, version: str, engine: Engine, *, current: bool = True) -> None:
    """Registra `engine` para (`game`, `version`).

    Con `current=True` las partidas NUEVAS de ese juego usan esta version; las que ya
    estan en curso conservan la suya.
    """
    _REGISTRY[(game, version)] = engine
    if current:
        _CURRENT[game] = version


def unregister(game: str, version: str) -> None:
    _REGISTRY.pop((game, version), None)
    if _CURRENT.get(game) == version:
        del _CURRENT[game]


def current_version(game: str) -> str:
    """Version con la que se inician las partidas nuevas de `game`."""
    try:
        return _CURRENT[game]
    except KeyError:
        raise ApiError(ErrorCode.NOT_IMPLEMENTED, f"No engine registered for {game}.") from None


def get(game: str, version: str) -> Engine:
    try:
        return _REGISTRY[(game, version)]
    except KeyError:
        raise ApiError(ErrorCode.NOT_IMPLEMENTED, f"No engine registered for {game} {version}.") from None
