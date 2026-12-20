"""Punto unico donde se registran los motores de juego.

`register_engines()` se ejecuta al arrancar Django (ver `ApiConfig.ready`). Para
anadir un motor, crea su modulo en esta carpeta, implementa las funciones de
`api.engines.Engine` (`start`, `apply`, `project`) y registralo aqui:

    from .. import engines
    from .memory import MemoryEngine

    def register_engines() -> None:
        engines.register("memory", "1", MemoryEngine())

El identificador del juego (`"memory"`, `"connect4"`) debe coincidir con el `game` del
contrato HTTP. Para publicar una version nueva de las reglas, registra otra version
(`"2"`): las partidas nuevas la usan y las que estan en curso siguen con la suya.

Motores registrados: 4 en Linea (SDJ-20) y Memoria (SDJ-18).
"""

from .. import engines
from .connect4 import Connect4Engine
from .memory import MemoryEngine


def register_engines() -> None:
    """Registra cada motor disponible."""
    engines.register("connect4", "1", Connect4Engine())
    engines.register("memory", "1", MemoryEngine())
