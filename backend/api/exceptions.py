"""Procesador de errores: toda falla sale como `{"code": ..., "detail": ...}`."""

from django.http import Http404
from rest_framework import exceptions as drf
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from .errors import HTTP_STATUS, ApiError, ErrorCode


def _body(code: ErrorCode, detail: str = "", **extra) -> dict:
    body = {"code": code.value, "detail": detail}
    body.update(extra)
    return body


def api_exception_handler(exc, context):
    if isinstance(exc, ApiError):
        return Response(_body(exc.code, exc.detail), status=exc.status_code)

    # Se decide por tipo de excepcion: DRF degrada 401 a 403 si el autenticador
    # no define cabecera WWW-Authenticate.
    if isinstance(exc, (drf.NotAuthenticated, drf.AuthenticationFailed)):
        code = ErrorCode.UNAUTHENTICATED
    elif isinstance(exc, drf.PermissionDenied):
        code = ErrorCode.FORBIDDEN
    elif isinstance(exc, (Http404, drf.NotFound)):
        code = ErrorCode.NOT_FOUND
    elif isinstance(exc, drf.ValidationError):
        return Response(
            _body(ErrorCode.BAD_REQUEST, "Invalid request.", errors=exc.detail),
            status=HTTP_STATUS[ErrorCode.BAD_REQUEST],
        )
    elif isinstance(exc, (drf.ParseError, drf.MethodNotAllowed, drf.UnsupportedMediaType, drf.NotAcceptable)):
        code = ErrorCode.BAD_REQUEST
    else:
        # Errores no previstos: se deja a DRF (500 sin tocar si no es APIException).
        return drf_exception_handler(exc, context)

    response = drf_exception_handler(exc, context)
    detail = str(exc.detail) if hasattr(exc, "detail") else ""
    headers = dict(response.headers) if response is not None else {}
    status = HTTP_STATUS[code] if code is not ErrorCode.BAD_REQUEST else (response.status_code if response else 400)
    resp = Response(_body(code, detail), status=status)
    for key in ("WWW-Authenticate", "Allow"):
        if key in headers:
            resp[key] = headers[key]
    return resp
