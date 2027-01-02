from collections.abc import Mapping

from rest_framework import serializers

from ...errors import ApiError
from ..memory import dimensions
from .base import StrictSerializer


class MemoryConfigSerializer(StrictSerializer):
    pairs = serializers.IntegerField(required=False)
    rows = serializers.IntegerField(required=False)
    columns = serializers.IntegerField(required=False)

    def to_internal_value(self, data):
        # Validar antes de que DRF convierta texto o decimales a enteros.
        if isinstance(data, Mapping):
            try:
                dimensions(data)
            except ApiError as error:
                raise serializers.ValidationError({"non_field_errors": [error.detail]}) from error
        return super().to_internal_value(data)


ACTION_FIELDS = {"reveal": {"row", "column"}, "hide_pair": set()}
