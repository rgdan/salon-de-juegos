"""Servicio de sesiones respaldado por Postgres. El avance de ronda queda para SDJ-17."""

from __future__ import annotations

from typing import Any

from django.db import transaction

from ..models import GameSession
from ..services import UnavailableSessionService
from .admission import create_session, join_session
from .lifecycle import ACTIONS
from .moves import play
from .projection import project, summarize
from .transactions import locked_session, read_session


class DatabaseSessionService(UnavailableSessionService):
    @transaction.atomic
    def create(self, actor: str, rounds: list[dict[str, Any]]) -> dict[str, Any]:
        return project(create_session(actor, rounds))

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
