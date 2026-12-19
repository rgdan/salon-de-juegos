"""Serializers de salida: dan forma JSON a lo que devuelven los servicios.

Son una lista blanca. Solo salen los campos declarados aqui, asi que si un
servicio devolviera estado privado del motor (orden de las cartas, etc.) no
llegaria al cliente. Reflejan los esquemas de docs/api/openapi.yaml.
"""

from rest_framework import serializers

from .serializers import ActionSerializer, ROUND_CONFIG_SERIALIZERS


class ProfileSerializer(serializers.Serializer):
    nick = serializers.CharField(allow_null=True)
    language = serializers.CharField()
    points = serializers.IntegerField()
    level = serializers.CharField()


class PlayerSerializer(serializers.Serializer):
    seat = serializers.IntegerField()
    nick = serializers.CharField(allow_null=True)


class ScoreSerializer(serializers.Serializer):
    seat = serializers.IntegerField()
    points = serializers.IntegerField()


class AppearanceSerializer(serializers.Serializer):
    color = serializers.CharField()
    symbol = serializers.CharField()


class CellSerializer(serializers.Serializer):
    row = serializers.IntegerField()
    column = serializers.IntegerField()
    state = serializers.CharField()
    appearance = serializers.SerializerMethodField()
    seat = serializers.IntegerField(allow_null=True)

    def get_appearance(self, cell):
        appearance = cell.get("appearance")
        if cell["state"] in {"hidden", "empty"} or appearance is None:
            return None
        return AppearanceSerializer(appearance).data


class ControlSerializer(serializers.Serializer):
    type = serializers.CharField()
    column = serializers.IntegerField()
    enabled = serializers.BooleanField()


class BoardSerializer(serializers.Serializer):
    rows = serializers.IntegerField()
    columns = serializers.IntegerField()
    cells = CellSerializer(many=True)
    controls = ControlSerializer(many=True, allow_null=True)


class RoundResultSerializer(serializers.Serializer):
    outcome = serializers.CharField()
    winner_seat = serializers.IntegerField(allow_null=True)
    points = ScoreSerializer(many=True)


class RoundSerializer(serializers.Serializer):
    game = serializers.CharField()
    config = serializers.SerializerMethodField()
    step = serializers.CharField()
    board = BoardSerializer()
    turn = serializers.IntegerField(allow_null=True)
    score = ScoreSerializer(many=True, allow_null=True)
    available_actions = ActionSerializer(many=True)
    result = RoundResultSerializer(allow_null=True)

    def get_config(self, round_data):
        serializer = ROUND_CONFIG_SERIALIZERS[round_data["game"]]
        return serializer(round_data["config"]).data


class ProgressSerializer(serializers.Serializer):
    index = serializers.IntegerField()
    total = serializers.IntegerField()


class SessionResultSerializer(serializers.Serializer):
    outcome = serializers.CharField()
    winner_seat = serializers.IntegerField(allow_null=True)


class SessionProjectionSerializer(serializers.Serializer):
    """Forma unica de lectura y de toda mutacion exitosa."""

    id = serializers.CharField()
    code = serializers.CharField(allow_null=True)
    revision = serializers.IntegerField()
    status = serializers.CharField()
    phase = serializers.CharField(allow_null=True)
    viewer_seat = serializers.IntegerField()
    players = PlayerSerializer(many=True)
    progress = ProgressSerializer()
    scores = ScoreSerializer(many=True)
    next_game = serializers.CharField(allow_null=True)
    round = RoundSerializer(allow_null=True)
    result = SessionResultSerializer(allow_null=True)


class SessionSummarySerializer(serializers.Serializer):
    id = serializers.CharField()
    revision = serializers.IntegerField()
    status = serializers.CharField()
    players = PlayerSerializer(many=True)
    progress = ProgressSerializer()
    scores = ScoreSerializer(many=True)
    result = SessionResultSerializer(allow_null=True)
