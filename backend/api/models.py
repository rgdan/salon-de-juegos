"""La identidad es el sub de Supabase; el marcador de la sesión se calcula desde los resultados terminados."""

import uuid

from django.db import models
from django.db.models import Q


class Language(models.TextChoices):
    ES = "es"
    EN = "en"


# Las preferencias y la experiencia pertenecen a una cuenta de Supabase, no a una sesión de juego.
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

# El nivel se deriva de los puntos para evitar guardar dos valores que puedan desincronizarse.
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


# Representa el plan completo y el estado de una sesión compartida por dos jugadores.
class GameSession(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # El código permite ingresar; las solicitudes posteriores usan el UUID.
    code = models.CharField(max_length=6, unique=True)
    host_sub = models.CharField(max_length=64)
    status = models.CharField(max_length=12, choices=SessionStatus.choices, default=SessionStatus.WAITING)
    # La fase se conserva al suspender para retomar el mismo punto.
    phase = models.CharField(max_length=14, choices=SessionPhase.choices, null=True, blank=True)
    # La revisión permite rechazar acciones basadas en un estado anterior.
    revision = models.PositiveIntegerField(default=0)
    # Orden y configuración de todas las rondas, incluso las que aún no existen.
    plan = models.JSONField(default=list)
    # Entre rondas apunta a la última partida terminada.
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


# Cada participante tiene un asiento estable dentro de la sesión, incluso al reanudarla.
class SessionParticipant(models.Model):
    session = models.ForeignKey(GameSession, on_delete=models.CASCADE, related_name="participants")
    user_sub = models.CharField(max_length=64, db_index=True)
    seat = models.PositiveSmallIntegerField()
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            # La base impide ocupar el mismo asiento incluso con ingresos simultáneos.
            models.UniqueConstraint(fields=["session", "seat"], name="participant_unique_seat"),
            models.UniqueConstraint(fields=["session", "user_sub"], name="participant_unique_user"),
            models.CheckConstraint(condition=Q(seat__in=[0, 1]), name="participant_seat_is_0_or_1"),
        ]

    def __str__(self):
        return f"{self.session_id}:{self.seat}"


# Almacena una ronda concreta del plan con las reglas y el estado que necesita para reanudarse.
class GameRound(models.Model):
    session = models.ForeignKey(GameSession, on_delete=models.CASCADE, related_name="rounds")
    index = models.PositiveSmallIntegerField()
    game = models.CharField(max_length=12, choices=Game.choices)
    config = models.JSONField(default=dict)
    # La versión queda fija para reanudar con las mismas reglas.
    engine_version = models.CharField(max_length=16)
    # Estado privado; solo se expone la proyección del motor.
    state = models.JSONField(default=dict)
    status = models.CharField(max_length=12, choices=RoundStatus.choices, default=RoundStatus.IN_PROGRESS)
    result = models.JSONField(null=True, blank=True)
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["session", "index"], name="round_unique_index"),
            # Los puntos solo se calculan a partir de rondas terminadas.
            models.CheckConstraint(
                condition=Q(status=RoundStatus.FINISHED, result__isnull=False)
                | ~Q(status=RoundStatus.FINISHED),
                name="round_finished_has_result",
            ),
        ]

    def __str__(self):
        return f"{self.session_id}#{self.index} {self.game}"
