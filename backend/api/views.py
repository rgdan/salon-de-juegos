"""Las vistas conectan el contrato HTTP con los servicios de perfil y sesión."""

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from . import projections as out
from . import serializers as inp
from .profiles.service import DatabaseProfileService
from .sessions.service import DatabaseSessionService


def actor_id(request) -> str:
    """La identidad sale de la autenticación verificada, nunca del cuerpo ni de la URL."""
    return str(getattr(request.user, "sub", None) or request.user.pk)


# Rechaza cuerpos inválidos antes de ejecutar operaciones que puedan modificar datos.
def _body(serializer_class, request) -> dict:
    serializer = serializer_class(data=request.data)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


def _projection(data, code=status.HTTP_200_OK) -> Response:
    return Response(out.SessionProjectionSerializer(data).data, status=code)


@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
# El perfil siempre se consulta a partir de la identidad autenticada.
def me(request):
    service = DatabaseProfileService()
    if request.method == "PATCH":
        profile = service.update(actor_id(request), dict(_body(inp.ProfileUpdateSerializer, request)))
    else:
        profile = service.get(actor_id(request))
    return Response(out.ProfileSerializer(profile).data)


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
# La creación y el listado comparten la cuenta autenticada como propietario o participante.
def sessions(request):
    service = DatabaseSessionService()
    if request.method == "POST":
        body = _body(inp.CreateSessionSerializer, request)
        return _projection(service.create(actor_id(request), [dict(r) for r in body["rounds"]], body["mode"]), status.HTTP_201_CREATED)
    items = service.list(actor_id(request))
    return Response({"results": out.SessionSummarySerializer(items, many=True).data})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
# El código se usa para localizar la sesión; el servicio comprueba si queda un asiento.
def join_session(request):
    body = _body(inp.JoinSerializer, request)
    return _projection(DatabaseSessionService().join(actor_id(request), body["code"]))


@api_view(["GET"])
@permission_classes([IsAuthenticated])
# Solo un participante puede obtener la proyección de su asiento.
def session_detail(request, session_id):
    return _projection(DatabaseSessionService().get(actor_id(request), session_id))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
# La jugada y su revisión se envían juntas al servicio autoritativo.
def session_moves(request, session_id):
    body = _body(inp.MoveSerializer, request)
    result = DatabaseSessionService().move(actor_id(request), session_id, body["revision"], dict(body["action"]))
    return _projection(result)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
# Las transiciones de ciclo de vida se validan en el servicio, según estado y asiento.
def session_actions(request, session_id):
    body = _body(inp.SessionActionSerializer, request)
    result = DatabaseSessionService().act(actor_id(request), session_id, body["revision"], body["type"])
    return _projection(result)
