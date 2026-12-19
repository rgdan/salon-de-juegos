"""Catalogo de codigos de error del contrato HTTP v1.

Cada codigo es estable: la interfaz lo traduce por clave y usa un mensaje
generico localizado cuando recibe uno desconocido. El texto de `detail` es
solo informativo y no forma parte del contrato.
"""

from enum import Enum


class ErrorCode(str, Enum):
    # Genericos por familia HTTP
    BAD_REQUEST = "bad_request"  # 400 formato del cuerpo o parametros
    UNAUTHENTICATED = "unauthenticated"  # 401 identidad ausente o invalida
    FORBIDDEN = "forbidden"  # 403 sin acceso a la sesion
    NOT_FOUND = "not_found"  # 404 recurso inexistente
    CONFLICT = "conflict"  # 409 conflicto no especifico

    # Concurrencia
    STALE_REVISION = "stale_revision"  # 409 la revision enviada ya no es la vigente

    # Ingreso por codigo
    INVALID_CODE = "invalid_code"  # 404 el codigo no corresponde a una sesion
    ROOM_FULL = "room_full"  # 409 la sesion ya tiene dos jugadores
    SESSION_CLOSED = "session_closed"  # 409 la sesion ya no acepta ingresos

    # Jugadas
    INVALID_MOVE = "invalid_move"  # 422 jugada rechazada por el motor
    COLUMN_FULL = "column_full"  # 422 4 en Linea: la columna no tiene espacio
    NOT_YOUR_TURN = "not_your_turn"  # 422 actor distinto al del turno
    SESSION_NOT_ACTIVE = "session_not_active"  # 409 sesion suspendida, terminada o cancelada

    # Transitorio: el servicio aun no esta conectado (ver api/services.py)
    NOT_IMPLEMENTED = "not_implemented"  # 501


# Estado HTTP asociado a cada codigo.
HTTP_STATUS = {
    ErrorCode.BAD_REQUEST: 400,
    ErrorCode.UNAUTHENTICATED: 401,
    ErrorCode.FORBIDDEN: 403,
    ErrorCode.NOT_FOUND: 404,
    ErrorCode.CONFLICT: 409,
    ErrorCode.STALE_REVISION: 409,
    ErrorCode.INVALID_CODE: 404,
    ErrorCode.ROOM_FULL: 409,
    ErrorCode.SESSION_CLOSED: 409,
    ErrorCode.INVALID_MOVE: 422,
    ErrorCode.COLUMN_FULL: 422,
    ErrorCode.NOT_YOUR_TURN: 422,
    ErrorCode.SESSION_NOT_ACTIVE: 409,
    ErrorCode.NOT_IMPLEMENTED: 501,
}


class ApiError(Exception):
    """Error de aplicacion que el procesador traduce a `{"code": ...}`."""

    def __init__(self, code: ErrorCode, detail: str = ""):
        super().__init__(code.value)
        self.code = code
        self.detail = detail

    @property
    def status_code(self) -> int:
        return HTTP_STATUS[self.code]
