from rest_framework import serializers

from .base import StrictSerializer


class Connect4ConfigSerializer(StrictSerializer):
    tokens = serializers.ChoiceField(choices=("sun_moon", "circle_diamond"))


ACTION_FIELDS = {"drop": {"column"}}
