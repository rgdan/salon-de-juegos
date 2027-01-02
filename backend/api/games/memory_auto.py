from random import choice
from typing import Any


def choose_memory_action(view: dict[str, Any]) -> dict[str, Any]:
    """El motor ya limita las acciones públicas a reveal o hide_pair según el turno."""
    actions = view["available_actions"]
    if not actions:
        raise ValueError("No hay acciones legales disponibles en Memoria.")
    return choice(actions).copy()
