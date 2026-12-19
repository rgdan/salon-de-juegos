"""Serializers de peticion: validan el FORMATO del JSON y nada mas.

Las decisiones de aplicacion (turno, revision, acceso) y de juego (jugada
valida) las toman el servicio de sesion y el motor, no estas clases.
"""

from collections.abc import Mapping

from rest_framework import serializers

LANGUAGES = ("es", "en")
GAMES = ("memory", "connect4")
MEMORY_PAIRS = (6, 8)
TOKEN_STYLES = ("sun_moon", "circle_diamond")
SESSION_ACTIONS = ("suspend", "resume", "cancel", "advance")


class StrictSerializer(serializers.Serializer):
    """Rechaza campos desconocidos: el contrato no acepta cuerpos con extras."""

    def to_internal_value(self, data):
        if isinstance(data, Mapping):
            unknown = sorted(set(data) - set(self.fields))
            if unknown:
                raise serializers.ValidationError({key: ["Unknown field."] for key in unknown})
        return super().to_internal_value(data)


class JsonIntegerField(serializers.IntegerField):
    def to_internal_value(self, data):
        if isinstance(data, float) and data.is_integer():
            data = int(data)
        if type(data) is not int:
            self.fail("invalid")
        return super().to_internal_value(data)


class ProfileUpdateSerializer(StrictSerializer):
    nick = serializers.CharField(max_length=30, required=False)  # vacio o solo espacios -> error
    language = serializers.ChoiceField(choices=LANGUAGES, required=False)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("Send at least one of: nick, language.")
        return attrs


class MemoryConfigSerializer(StrictSerializer):
    pairs = serializers.ChoiceField(choices=MEMORY_PAIRS)

    def to_internal_value(self, data):
        # ChoiceField compara por tipo: se acepta solo el entero, no "6".
        if isinstance(data, Mapping) and isinstance(data.get("pairs"), (str, bool)):
            raise serializers.ValidationError({"pairs": ["Must be an integer."]})
        return super().to_internal_value(data)


class Connect4ConfigSerializer(StrictSerializer):
    tokens = serializers.ChoiceField(choices=TOKEN_STYLES)


ROUND_CONFIG_SERIALIZERS = {"memory": MemoryConfigSerializer, "connect4": Connect4ConfigSerializer}


class RoundConfigSerializer(StrictSerializer):
    game = serializers.ChoiceField(choices=GAMES)
    config = serializers.DictField()

    def validate(self, attrs):
        config = ROUND_CONFIG_SERIALIZERS[attrs["game"]](data=attrs["config"])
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

    type = serializers.ChoiceField(choices=("reveal", "hide_pair", "drop"))
    row = JsonIntegerField(min_value=0, required=False)
    column = JsonIntegerField(min_value=0, required=False)

    REQUIRED = {"reveal": {"row", "column"}, "hide_pair": set(), "drop": {"column"}}

    def to_representation(self, instance):
        data = super().to_representation(instance)
        allowed = self.REQUIRED[data["type"]] | {"type"}
        return {key: value for key, value in data.items() if key in allowed}

    def validate(self, attrs):
        required = self.REQUIRED[attrs["type"]]
        given = set(attrs) - {"type"}
        errors = {name: ["This field is required."] for name in sorted(required - given)}
        errors.update({name: [f"Not allowed for '{attrs['type']}'."] for name in sorted(given - required)})
        if errors:
            raise serializers.ValidationError(errors)
        return attrs


class MoveSerializer(StrictSerializer):
    revision = JsonIntegerField(min_value=0)
    action = ActionSerializer()


class SessionActionSerializer(StrictSerializer):
    revision = JsonIntegerField(min_value=0)
    type = serializers.ChoiceField(choices=SESSION_ACTIONS)
