"""Procesador de peticiones: enruta y transforma HTTP, nada mas.

Cada vista valida el JSON con un serializer, pide la decision al servicio y
serializa la proyeccion visible. No decide reglas de aplicacion ni de juego.

    DRF recibe y valida el JSON -> servicio -> proyeccion visible -> JSON
"""

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from . import projections as out
from . import serializers as inp
from .profiles.service import DatabaseProfileService
from .sessions.service import DatabaseSessionService


def actor_id(request) -> str:
    """Identidad verificada de quien llama. Nunca se toma del cuerpo ni de la URL.

    SDJ-8 la entrega como `sub` del JWT de Supabase en `request.user`.
    """
    return str(getattr(request.user, "sub", None) or request.user.pk)


def _body(serializer_class, request) -> dict:
    serializer = serializer_class(data=request.data)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


def _projection(data, code=status.HTTP_200_OK) -> Response:
    return Response(out.SessionProjectionSerializer(data).data, status=code)


@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def me(request):
    service = DatabaseProfileService()
    if request.method == "PATCH":
        profile = service.update(actor_id(request), dict(_body(inp.ProfileUpdateSerializer, request)))
    else:
        profile = service.get(actor_id(request))
    return Response(out.ProfileSerializer(profile).data)


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def sessions(request):
    service = DatabaseSessionService()
    if request.method == "POST":
        body = _body(inp.CreateSessionSerializer, request)
        return _projection(service.create(actor_id(request), [dict(r) for r in body["rounds"]]), status.HTTP_201_CREATED)
    items = service.list(actor_id(request))
    return Response({"results": out.SessionSummarySerializer(items, many=True).data})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def join_session(request):
    body = _body(inp.JoinSerializer, request)
    return _projection(DatabaseSessionService().join(actor_id(request), body["code"]))


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def session_detail(request, session_id):
    return _projection(DatabaseSessionService().get(actor_id(request), session_id))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def session_moves(request, session_id):
    body = _body(inp.MoveSerializer, request)
    result = DatabaseSessionService().move(actor_id(request), session_id, body["revision"], dict(body["action"]))
    return _projection(result)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def session_actions(request, session_id):
    body = _body(inp.SessionActionSerializer, request)
    result = DatabaseSessionService().act(actor_id(request), session_id, body["revision"], body["type"])
    return _projection(result)
