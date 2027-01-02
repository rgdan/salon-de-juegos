from __future__ import annotations

from typing import Any

from django.db import transaction

from ..models import GameSession
from .admission import create_session, join_session
from .lifecycle import ACTIONS
from .moves import play
from .projection import project, summarize
from .transactions import locked_session, read_session


# Agrupa las mutaciones de sesión en transacciones y devuelve únicamente proyecciones visibles.
class DatabaseSessionService:
    @transaction.atomic
    def create(self, actor: str, rounds: list[dict[str, Any]], mode: str = "two_players") -> dict[str, Any]:
        return project(create_session(actor, rounds, mode))

    @transaction.atomic
    def join(self, actor: str, code: str) -> dict[str, Any]:
        return project(join_session(actor, code))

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
        with locked_session(session_id, actor, revision=revision) as access:
            ACTIONS[kind](access)
        # La proyección debe incluir la revisión incrementada al salir de la transacción.
        return project(access)

    def move(self, actor: str, session_id: str, revision: int, action: dict[str, Any]) -> dict[str, Any]:
        with locked_session(session_id, actor, revision=revision) as access:
            frames = play(access, action)
        # La proyección se construye con la revisión confirmada.
        result = project(access)
        if frames:
            result["intermediate_rounds"] = frames
        return result
