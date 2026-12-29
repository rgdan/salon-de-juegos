"""Django registra los motores al iniciar; las versiones anteriores deben seguir disponibles para reanudar rondas."""

from .. import engines
from .connect4 import Connect4Engine
from .memory import MemoryEngine


def register_engines() -> None:
    engines.register("connect4", "1", Connect4Engine())
    engines.register("memory", "1", MemoryEngine())
