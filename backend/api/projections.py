"""Los campos declarados son la lista blanca del contrato HTTP; el estado privado no se serializa."""

from rest_framework import serializers


# El perfil visible contiene preferencias y experiencia, sin exponer el identificador de cuenta.
class ProfileSerializer(serializers.Serializer):
    nick = serializers.CharField(allow_null=True)
    language = serializers.CharField()
    points = serializers.IntegerField()
    level = serializers.CharField()


class PlayerSerializer(serializers.Serializer):
    seat = serializers.IntegerField()
    nick = serializers.CharField(allow_null=True)
    automatic = serializers.BooleanField()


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
    appearance = AppearanceSerializer(allow_null=True)
    seat = serializers.IntegerField(allow_null=True)


class ControlSerializer(serializers.Serializer):
    type = serializers.CharField()
    column = serializers.IntegerField()
    enabled = serializers.BooleanField()


# Ambos motores producen la misma estructura de tablero; solo algunos emplean controles de columna.
class BoardSerializer(serializers.Serializer):
    rows = serializers.IntegerField()
    columns = serializers.IntegerField()
    cells = CellSerializer(many=True)
    controls = ControlSerializer(many=True, allow_null=True)


class RoundResultSerializer(serializers.Serializer):
    outcome = serializers.CharField()
    winner_seat = serializers.IntegerField(allow_null=True)
    points = ScoreSerializer(many=True)


# La ronda visible reúne configuración, turno, tablero y acciones permitidas.
class RoundSerializer(serializers.Serializer):
    game = serializers.CharField()
    config = serializers.DictField()
    step = serializers.CharField()
    board = BoardSerializer()
    turn = serializers.IntegerField(allow_null=True)
    score = ScoreSerializer(many=True, allow_null=True)
    # La estructura de la jugada se valida al recibirla, según el tipo de acción.
    available_actions = serializers.ListField(child=serializers.DictField())
    result = RoundResultSerializer(allow_null=True)


class ProgressSerializer(serializers.Serializer):
    index = serializers.IntegerField()
    total = serializers.IntegerField()


class SessionResultSerializer(serializers.Serializer):
    outcome = serializers.CharField()
    winner_seat = serializers.IntegerField(allow_null=True)


# La misma proyección se devuelve después de consultar o cambiar una sesión.
class SessionProjectionSerializer(serializers.Serializer):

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
    intermediate_rounds = RoundSerializer(many=True, required=False)
    result = SessionResultSerializer(allow_null=True)


# El listado omite el tablero para no descargar todas las rondas a la vez.
class SessionSummarySerializer(serializers.Serializer):
    id = serializers.CharField()
    revision = serializers.IntegerField()
    status = serializers.CharField()
    players = PlayerSerializer(many=True)
    progress = ProgressSerializer()
    scores = ScoreSerializer(many=True)
    result = SessionResultSerializer(allow_null=True)
