"""Modelos de perfil, sesion y partida.

- PlayerProfile: preferencias y puntos de cada jugador.
- GameSession: la sesion de dos jugadores y su ciclo de vida.
- SessionParticipant: quien ocupa cada asiento (0 anfitrion, 1 invitado).
- GameRound: cada partida del plan, con su estado interno PRIVADO.

La identidad es el `sub` del JWT de Supabase (texto); no hay usuarios de Django.
El marcador no se guarda: se calcula desde los resultados de las partidas
terminadas, para no tener un segundo contador.
"""

import uuid

from django.db import models
from django.db.models import Q


class Language(models.TextChoices):
    ES = "es"
    EN = "en"


class PlayerProfile(models.Model):
    user_sub = models.CharField(max_length=64, primary_key=True, editable=False)
    nick = models.CharField(max_length=30, null=True, blank=True)
    language = models.CharField(max_length=2, choices=Language.choices, default=Language.ES)
    points = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(nick__isnull=True) | Q(nick__regex=r"\S"),
                name="profile_nick_not_blank",
            ),
            models.CheckConstraint(
                condition=Q(language__in=Language.values),
                name="profile_language_valid",
            ),
        ]

    @property
    def level(self) -> str:
        if self.points >= 25:
            return "advanced"
        if self.points >= 10:
            return "intermediate"
        return "beginner"


class SessionStatus(models.TextChoices):
    WAITING = "waiting"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    CANCELLED = "cancelled"
    FINISHED = "finished"


class SessionPhase(models.TextChoices):
    PLAYING = "playing"
    BETWEEN_ROUNDS = "between_rounds"


class RoundStatus(models.TextChoices):
    IN_PROGRESS = "in_progress"
    FINISHED = "finished"
    CANCELLED = "cancelled"


class Game(models.TextChoices):
    MEMORY = "memory"
    CONNECT4 = "connect4"


class GameSession(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # Solo sirve para ingresar; las peticiones posteriores usan `id`.
    code = models.CharField(max_length=6, unique=True)
    host_sub = models.CharField(max_length=64)
    status = models.CharField(max_length=12, choices=SessionStatus.choices, default=SessionStatus.WAITING)
    # `playing` o `between_rounds` mientras la sesion esta activa o suspendida; si no, nulo.
    phase = models.CharField(max_length=14, choices=SessionPhase.choices, null=True, blank=True)
    # Monotonica: sube en cada cambio aceptado (ingreso, jugada, ciclo de vida, avance).
    revision = models.PositiveIntegerField(default=0)
    # Lista ordenada de partidas: [{"game": "memory", "config": {"pairs": 6}}, ...]
    plan = models.JSONField(default=list)
    # Partida actual (desde cero). Entre partidas apunta a la que acaba de terminar.
    round_index = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(phase__isnull=True)
                | Q(status__in=[SessionStatus.ACTIVE, SessionStatus.SUSPENDED]),
                name="session_phase_only_while_active_or_suspended",
            ),
        ]
        indexes = [models.Index(fields=["-updated_at"], name="session_updated_idx")]

    def __str__(self):
        return f"{self.code} ({self.status})"


class SessionParticipant(models.Model):
    session = models.ForeignKey(GameSession, on_delete=models.CASCADE, related_name="participants")
    user_sub = models.CharField(max_length=64, db_index=True)
    seat = models.PositiveSmallIntegerField()
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            # Dos lugares y nada mas, incluso si dos personas intentan tomar el segundo a la vez.
            models.UniqueConstraint(fields=["session", "seat"], name="participant_unique_seat"),
            models.UniqueConstraint(fields=["session", "user_sub"], name="participant_unique_user"),
            models.CheckConstraint(condition=Q(seat__in=[0, 1]), name="participant_seat_is_0_or_1"),
        ]

    def __str__(self):
        return f"{self.session_id}:{self.seat}"


class GameRound(models.Model):
    session = models.ForeignKey(GameSession, on_delete=models.CASCADE, related_name="rounds")
    index = models.PositiveSmallIntegerField()
    game = models.CharField(max_length=12, choices=Game.choices)
    config = models.JSONField(default=dict)
    # Version del motor con la que se jugo, para poder reanudar con las mismas reglas.
    engine_version = models.CharField(max_length=16)
    # Estado interno del motor. PRIVADO: nunca sale tal cual por el API.
    state = models.JSONField(default=dict)
    status = models.CharField(max_length=12, choices=RoundStatus.choices, default=RoundStatus.IN_PROGRESS)
    # {"outcome": "win"|"draw", "winner_seat": 0|1|null, "points": [{"seat":0,"points":3}, ...]}
    result = models.JSONField(null=True, blank=True)
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["session", "index"], name="round_unique_index"),
            # Una partida terminada guarda su resultado; una cancelada o en curso no puntua.
            models.CheckConstraint(
                condition=Q(status=RoundStatus.FINISHED, result__isnull=False)
                | ~Q(status=RoundStatus.FINISHED),
                name="round_finished_has_result",
            ),
        ]

    def __str__(self):
        return f"{self.session_id}#{self.index} {self.game}"
