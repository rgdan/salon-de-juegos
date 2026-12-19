"""Arma la proyeccion visible de una sesion desde lo guardado (SDJ-16).

Devuelve diccionarios con la forma de `SessionProjection` y `SessionSummary` del
contrato (docs/api/openapi.yaml). El estado interno de las partidas NO sale de
aqui: el tablero lo entrega el motor registrado, ya filtrado para quien consulta.
"""

from __future__ import annotations

import copy
from typing import Any

from .. import engines
from ..models import GameSession, RoundStatus, SessionPhase, SessionStatus
from .transactions import Access

SEATS = (0, 1)


def scores(session: GameSession) -> list[dict[str, int]]:
    """Marcador acumulado, calculado desde las partidas terminadas (no hay otro contador)."""
    totals = dict.fromkeys(SEATS, 0)
    for round_ in session.rounds.all():
        if round_.status == RoundStatus.FINISHED and round_.result:
            for entry in round_.result["points"]:
                totals[entry["seat"]] += entry["points"]
    return [{"seat": seat, "points": totals[seat]} for seat in SEATS]


def session_result(session: GameSession, totals: list[dict[str, int]]) -> dict[str, Any] | None:
    """Resultado final: gana quien tiene mas puntos; si hay igualdad, empate."""
    if session.status != SessionStatus.FINISHED:
        return None
    first, second = totals[0]["points"], totals[1]["points"]
    if first == second:
        return {"outcome": "draw", "winner_seat": None}
    return {"outcome": "win", "winner_seat": 0 if first > second else 1}


def _players(session: GameSession) -> list[dict[str, Any]]:
    # El nick vive en el perfil (SDJ-9); aun no hay forma de consultar el de otra cuenta.
    return [{"seat": p.seat, "nick": None} for p in sorted(session.participants.all(), key=lambda p: p.seat)]


def _progress(session: GameSession) -> dict[str, int]:
    return {"index": session.round_index, "total": len(session.plan)}


def _frozen(round_view: dict[str, Any]) -> dict[str, Any]:
    """Sin jugadas posibles: una sesion suspendida, cancelada o sin empezar no ofrece acciones."""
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


def project(access: Access) -> dict[str, Any]:
    session = access.session
    totals = scores(session)
    return {
        "id": str(session.id),
        # El codigo solo lo ve el anfitrion mientras espera al segundo jugador.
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
