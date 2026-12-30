from collections.abc import Mapping

from rest_framework import serializers

from ..connect4 import DEFAULT_COLUMNS, DEFAULT_ROWS, DEFAULT_TO_WIN, size_error
from .base import StrictSerializer


# El estilo identifica las fichas del anfitrión y del invitado mediante el mismo catálogo del motor.
# El tamaño es opcional: sin él se crea el tablero clásico y la ronda lo guarda de forma explícita.
class Connect4ConfigSerializer(StrictSerializer):
    tokens = serializers.ChoiceField(choices=("sun_moon", "circle_diamond"))
    rows = serializers.IntegerField(default=DEFAULT_ROWS)
    columns = serializers.IntegerField(default=DEFAULT_COLUMNS)
    to_win = serializers.IntegerField(required=False)

    def to_internal_value(self, data):
        # IntegerField acepta texto o decimales equivalentes; estas opciones exigen enteros JSON.
        if isinstance(data, Mapping):
            for name in ("rows", "columns", "to_win"):
                if name in data and (isinstance(data[name], bool) or type(data[name]) is not int):
                    raise serializers.ValidationError({name: ["Must be an integer."]})
        return super().to_internal_value(data)

    def validate(self, attrs):
        # El motor es la fuente de la regla; aquí solo se traduce a un error de la API.
        if message := size_error(attrs["rows"], attrs["columns"], attrs.get("to_win")):
            raise serializers.ValidationError({"non_field_errors": [message]})
        # Si no se envía el objetivo, se usa cuatro salvo en un tablero de 3 × 3.
        attrs.setdefault("to_win", min(DEFAULT_TO_WIN, max(attrs["rows"], attrs["columns"])))
        return attrs


ACTION_FIELDS = {"drop": {"column"}}
