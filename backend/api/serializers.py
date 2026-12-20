"""Serializers de peticion: validan el FORMATO del JSON y nada mas.

Las decisiones de aplicacion (turno, revision, acceso) y de juego (jugada
valida) las toman el servicio de sesion y el motor, no estas clases.
"""

from rest_framework import serializers

from .games.validation import ACTION_FIELDS, CONFIG_SERIALIZERS
from .games.validation.base import StrictSerializer

LANGUAGES = ("es", "en")
SESSION_ACTIONS = ("suspend", "resume", "cancel", "advance")


class ProfileUpdateSerializer(StrictSerializer):
    nick = serializers.CharField(max_length=30, required=False)  # vacio o solo espacios -> error
    language = serializers.ChoiceField(choices=LANGUAGES, required=False)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("Send at least one of: nick, language.")
        return attrs


class RoundConfigSerializer(StrictSerializer):
    game = serializers.ChoiceField(choices=tuple(CONFIG_SERIALIZERS))
    config = serializers.DictField()

    def validate(self, attrs):
        config = CONFIG_SERIALIZERS[attrs["game"]](data=attrs["config"])
        if not config.is_valid():
            raise serializers.ValidationError({"config": config.errors})
        attrs["config"] = config.validated_data
        return attrs


class CreateSessionSerializer(StrictSerializer):
    rounds = RoundConfigSerializer(many=True, allow_empty=False, min_length=2, max_length=20)


class JoinSerializer(StrictSerializer):
    code = serializers.CharField(max_length=32)  # se recortan espacios; vacio -> error

    def validate_code(self, value):
        return value.upper()


class ActionSerializer(StrictSerializer):
    """Jugada: `reveal` (fila y columna), `hide_pair` (nada) o `drop` (columna)."""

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


class MoveSerializer(StrictSerializer):
    revision = serializers.IntegerField(min_value=0)
    action = ActionSerializer()


class SessionActionSerializer(StrictSerializer):
    revision = serializers.IntegerField(min_value=0)
    type = serializers.ChoiceField(choices=SESSION_ACTIONS)
