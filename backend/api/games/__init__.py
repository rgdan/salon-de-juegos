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

Hoy no hay motores concretos: los entregan SDJ-18 (Memoria) y SDJ-20 (4 en Linea).
"""


def register_engines() -> None:
    """Registra cada motor disponible. Vacio hasta que SDJ-18 y SDJ-20 aporten los suyos."""
