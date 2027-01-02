"""La ronda y sus puntos se confirman juntos en la transacción de la última jugada."""

from typing import Any

from django.utils import timezone

from ..models import GameRound, GameSession, RoundStatus, SessionPhase, SessionStatus
from ..profiles.service import credit_points
from .automatic import AUTOMATIC_SUB


# Cierra la ronda, acredita experiencia y decide si queda otra ronda pendiente.
def finish_round(session: GameSession, round_: GameRound, result: dict[str, Any]) -> None:
    round_.status = RoundStatus.FINISHED
    round_.result = result
    round_.finished_at = timezone.now()
    round_.save(update_fields=["state", "status", "result", "finished_at"])

    points = {entry["seat"]: entry["points"] for entry in result["points"]}
    # El mismo orden de usuarios evita interbloqueos entre sesiones con asientos invertidos.
    for player in sorted(session.participants.all(), key=lambda p: p.user_sub):
        # El rival automático no tiene perfil que acreditar.
        if player.user_sub == AUTOMATIC_SUB:
            continue
        credit_points(player.user_sub, points[player.seat])

    if round_.index + 1 < len(session.plan):
        session.phase = SessionPhase.BETWEEN_ROUNDS
    else:
        session.status = SessionStatus.FINISHED
        session.phase = None
