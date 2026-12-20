"""Servicio de sesiones respaldado por Postgres (SDJ-16).

Implementa lo que entregan SDJ-16 (listar, leer y los cambios de ciclo de vida:
suspender, reanudar y cancelar) y SDJ-13 (jugadas). El resto sigue respondiendo 501
hasta que cada historia lo conecte:

- `create` y `join`  -> SDJ-15 (alojar y unirse con codigo)
- `act("advance")`   -> SDJ-17 (avanzar a la siguiente partida)

Quien implemente esos metodos puede extender esta clase y reutilizar
`locked_session` para coordinarse sobre la misma sesion.
"""

from __future__ import annotations

from typing import Any

from .lifecycle import ACTIONS
from ..models import GameSession
from ..services import UnavailableSessionService
from .moves import play
from .projection import project, summarize
from .transactions import locked_session, read_session


class DatabaseSessionService(UnavailableSessionService):
    def list(self, actor: str) -> list[dict[str, Any]]:
        sessions = (
            GameSession.objects.filter(participants__user_sub=actor)
            .prefetch_related("participants", "rounds")
            .order_by("-updated_at")
        )
        return [summarize(session) for session in sessions]

    def get(self, actor: str, session_id: str) -> dict[str, Any]:
        return project(read_session(session_id, actor))

    def act(self, actor: str, session_id: str, revision: int, kind: str) -> dict[str, Any]:
        transition = ACTIONS.get(kind)
        if transition is None:
            return super().act(actor, session_id, revision, kind)
        with locked_session(session_id, actor, revision=revision) as access:
            transition(access)
        # Fuera del bloqueo: la sesion ya trae la revision nueva y los datos confirmados.
        return project(access)

    def move(self, actor: str, session_id: str, revision: int, action: dict[str, Any]) -> dict[str, Any]:
        with locked_session(session_id, actor, revision=revision) as access:
            play(access, action)
        # Fuera del bloqueo: devuelve la proyeccion visible para quien jugo, ya con la revision nueva.
        return project(access)
