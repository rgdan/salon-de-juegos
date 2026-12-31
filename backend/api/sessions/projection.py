"""El motor filtra el tablero por jugador antes de serializarlo para el cliente."""

from __future__ import annotations

import copy
from typing import Any

from .. import engines
from ..models import GameSession, RoundStatus, SessionPhase, SessionStatus
from .automatic import AUTOMATIC_SUB
from .transactions import Access

SEATS = (0, 1)


def scores(session: GameSession) -> list[dict[str, int]]:
    """Deriva los puntos de las rondas terminadas para evitar un contador duplicado."""
    totals = dict.fromkeys(SEATS, 0)
    for round_ in session.rounds.all():
        if round_.status == RoundStatus.FINISHED and round_.result:
            for entry in round_.result["points"]:
                totals[entry["seat"]] += entry["points"]
    return [{"seat": seat, "points": totals[seat]} for seat in SEATS]


def session_result(session: GameSession, totals: list[dict[str, int]]) -> dict[str, Any] | None:
    if session.status != SessionStatus.FINISHED:
        return None
    first, second = totals[0]["points"], totals[1]["points"]
    if first == second:
        return {"outcome": "draw", "winner_seat": None}
    return {"outcome": "win", "winner_seat": 0 if first > second else 1}


def _players(session: GameSession) -> list[dict[str, Any]]:
    # El API aún no consulta perfiles de otros jugadores.
    players = sorted(session.participants.all(), key=lambda p: p.seat)
    return [{"seat": p.seat, "nick": None, "automatic": p.user_sub == AUTOMATIC_SUB} for p in players]


def _progress(session: GameSession) -> dict[str, int]:
    return {"index": session.round_index, "total": len(session.plan)}


def _frozen(round_view: dict[str, Any]) -> dict[str, Any]:
    """Conserva el tablero visible, pero retira las acciones durante la suspensión o el cierre."""
    round_view = copy.deepcopy(round_view)
    round_view["available_actions"] = []
    for control in round_view["board"].get("controls") or []:
        control["enabled"] = False
    return round_view


def _round(session: GameSession, seat: int) -> dict[str, Any] | None:
    current = next((r for r in session.rounds.all() if r.index == session.round_index), None)
    if current is None:
        return None
    view = engines.get(current.game, current.engine_version).project(current.state, current.config, seat)
    return view if session.status == SessionStatus.ACTIVE else _frozen(view)


def _next_game(session: GameSession) -> str | None:
    following = session.round_index + 1
    if session.phase == SessionPhase.BETWEEN_ROUNDS and following < len(session.plan):
        return session.plan[following]["game"]
    return None


# Construye la vista completa desde el asiento del participante autenticado.
def project(access: Access) -> dict[str, Any]:
    session = access.session
    totals = scores(session)
    return {
        "id": str(session.id),
        # El código de ingreso se muestra únicamente al anfitrión durante la espera.
        "code": session.code if session.status == SessionStatus.WAITING and access.seat == 0 else None,
        "revision": session.revision,
        "status": session.status,
        "phase": session.phase,
        "viewer_seat": access.seat,
        "players": _players(session),
        "progress": _progress(session),
        "scores": totals,
        "next_game": _next_game(session),
        "round": _round(session, access.seat),
        "result": session_result(session, totals),
    }


# Devuelve la información necesaria para el listado sin proyectar el tablero privado.
def summarize(session: GameSession) -> dict[str, Any]:
    totals = scores(session)
    return {
        "id": str(session.id),
        "revision": session.revision,
        "status": session.status,
        "players": _players(session),
        "progress": _progress(session),
        "scores": totals,
        "result": session_result(session, totals),
    }
