"""Valida la estructura de las peticiones; acceso, turno y reglas se comprueban en los servicios y motores."""

from rest_framework import serializers

from .games.validation import ACTION_FIELDS, CONFIG_SERIALIZERS
from .games.validation.base import StrictSerializer

LANGUAGES = ("es", "en")
SESSION_ACTIONS = ("suspend", "resume", "cancel", "advance")


# Impide que DRF convierta números u otros tipos JSON en texto antes de validar.
class StrictTextField(serializers.CharField):
    def to_internal_value(self, data):
        if not isinstance(data, str):
            self.fail("invalid")
        # El máximo se aplica antes de que DRF recorte los espacios.
        if self.max_length is not None and len(data) > self.max_length:
            self.fail("max_length", max_length=self.max_length)
        return super().to_internal_value(data)


# Permite cambios parciales de preferencias, sin aceptar puntos ni nivel desde el cliente.
class ProfileUpdateSerializer(StrictSerializer):
    nick = StrictTextField(max_length=30, required=False)
    language = serializers.ChoiceField(choices=LANGUAGES, required=False)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("Send at least one of: nick, language.")
        return attrs


# Selecciona las reglas de configuración a partir del identificador del juego.
class RoundConfigSerializer(StrictSerializer):
    game = serializers.ChoiceField(choices=tuple(CONFIG_SERIALIZERS))
    config = serializers.DictField()

    def validate(self, attrs):
        config = CONFIG_SERIALIZERS[attrs["game"]](data=attrs["config"])
        if not config.is_valid():
            raise serializers.ValidationError({"config": config.errors})
        attrs["config"] = config.validated_data
        return attrs


# El plan debe tener entre dos y veinte rondas válidas antes de generar un código.
class CreateSessionSerializer(StrictSerializer):
    rounds = RoundConfigSerializer(many=True, allow_empty=False, min_length=2, max_length=20)
    # Sin el campo, la sesión espera a un segundo jugador como antes.
    mode = serializers.ChoiceField(choices=("two_players", "solo"), required=False, default="two_players")

    def validate(self, attrs):
        # Solo Conecta N tiene rival automático.
        if attrs["mode"] == "solo" and any(r["game"] != "connect4" for r in attrs["rounds"]):
            raise serializers.ValidationError({"rounds": ["Solo mode only supports connect4 rounds."]})
        return attrs


# Normaliza los códigos a mayúsculas para que coincidan con los generados por el servidor.
class JoinSerializer(StrictSerializer):
    code = StrictTextField(max_length=32)

    def validate_code(self, value):
        return value.upper()


# Cada tipo de jugada tiene su propio conjunto exacto de campos.
class ActionSerializer(StrictSerializer):

    type = serializers.ChoiceField(choices=tuple(ACTION_FIELDS))
    row = serializers.IntegerField(min_value=0, required=False)
    column = serializers.IntegerField(min_value=0, required=False)

    REQUIRED = ACTION_FIELDS

    def validate(self, attrs):
        required = self.REQUIRED[attrs["type"]]
        given = set(attrs) - {"type"}
        errors = {name: ["This field is required."] for name in sorted(required - given)}
        errors.update({name: [f"Not allowed for '{attrs['type']}'."] for name in sorted(given - required)})
        if errors:
            raise serializers.ValidationError(errors)
        return attrs


# La revisión indica qué estado del tablero estaba viendo el cliente al jugar.
class MoveSerializer(StrictSerializer):
    revision = serializers.IntegerField(min_value=0)
    action = ActionSerializer()


# Las acciones de ciclo de vida tienen revisión propia por el mismo control de concurrencia.
class SessionActionSerializer(StrictSerializer):
    revision = serializers.IntegerField(min_value=0)
    type = serializers.ChoiceField(choices=SESSION_ACTIONS)
