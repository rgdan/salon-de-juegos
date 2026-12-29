from collections.abc import Mapping

from rest_framework import serializers

from .base import StrictSerializer


class MemoryConfigSerializer(StrictSerializer):
    pairs = serializers.ChoiceField(choices=(6, 8))

    def to_internal_value(self, data):
        # ChoiceField puede aceptar texto equivalente a un número; pairs exige un entero JSON.
        if isinstance(data, Mapping) and isinstance(data.get("pairs"), (str, bool)):
            raise serializers.ValidationError({"pairs": ["Must be an integer."]})
        return super().to_internal_value(data)


ACTION_FIELDS = {"reveal": {"row", "column"}, "hide_pair": set()}
