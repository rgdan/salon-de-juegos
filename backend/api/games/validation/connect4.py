from rest_framework import serializers

from .base import StrictSerializer


# El estilo identifica las fichas del anfitrión y del invitado mediante el mismo catálogo del motor.
class Connect4ConfigSerializer(StrictSerializer):
    tokens = serializers.ChoiceField(choices=("sun_moon", "circle_diamond"))


ACTION_FIELDS = {"drop": {"column"}}
