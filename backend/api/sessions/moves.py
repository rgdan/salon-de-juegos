"""Validar y aplicar una jugada sobre el estado autoritativo (SDJ-13).

    accion + revision -> cargar sesion/estado -> validar actor, fase, turno y revision
                         -> motor.apply(estado, asiento, accion) -> guardar -> proyectar

`play` se ejecuta dentro de `locked_session`, que ya bloqueo la sesion y comprobo que
quien juega participa (403) y que la revision que vio es la vigente (409). Aqui se
comprueba el resto y se delega la regla del juego en el motor registrado para esa partida.

El estado que recibe el motor sale SIEMPRE de la base de datos, nunca del cliente. Si algo
falla, la excepcion revierte la transaccion y el estado anterior se conserva.

Fin de partida: cuando una jugada termina la partida, el motor deja el estado terminal
(`step: "over"`, `turn: null`) y eso es lo que se guarda; la partida ya no acepta mas
jugadas. Registrar el resultado de la ronda (`GameRound.result`), los puntos, el marcador,
la fase `between_rounds`, avanzar y cerrar la sesion es de SDJ-17.
"""

from __future__ import annotations

import copy
from typing import Any

from .. import engines
from ..errors import ApiError, ErrorCode
from ..models import GameRound, RoundStatus, SessionPhase, SessionStatus
from .transactions import Access


def play(access: Access, action: dict[str, Any]) -> None:
    session = access.session
    if session.status != SessionStatus.ACTIVE:
        raise ApiError(ErrorCode.SESSION_NOT_ACTIVE, "Moves are only accepted while the session is active.")
    if session.phase != SessionPhase.PLAYING:
        raise ApiError(ErrorCode.CONFLICT, "No round is being played right now.")

    round_ = GameRound.objects.filter(
        session=session, index=session.round_index, status=RoundStatus.IN_PROGRESS
    ).first()
    if round_ is None:
        raise ApiError(ErrorCode.CONFLICT, "There is no round in progress.")

    engine = engines.get(round_.game, round_.engine_version)

    # Turno y fin de partida se comprueban igual para todos los motores, a partir de lo que
    # cada uno declara en `project`; ningun motor puede olvidarse de validarlos.
    view = engine.project(round_.state, round_.config, access.seat)
    if view["step"] == "over":
        raise ApiError(ErrorCode.INVALID_MOVE, "This round is over.")
    if view["turn"] != access.seat:
        raise ApiError(ErrorCode.NOT_YOUR_TURN, "It is not your turn.")

    # Las reglas del juego las valida el motor; puede rechazar con `ApiError`.
    round_.state = engine.apply(copy.deepcopy(round_.state), round_.config, access.seat, action)
    round_.save(update_fields=["state"])
