"""El cliente traduce por código estable; detail es un mensaje de diagnóstico."""

from enum import Enum


# Las claves forman parte del contrato con el frontend y no deben cambiar al traducir mensajes.
class ErrorCode(str, Enum):
    BAD_REQUEST = "bad_request"
    UNAUTHENTICATED = "unauthenticated"
    FORBIDDEN = "forbidden"
    NOT_FOUND = "not_found"
    CONFLICT = "conflict"

    STALE_REVISION = "stale_revision"

    INVALID_CODE = "invalid_code"
    ROOM_FULL = "room_full"
    SESSION_CLOSED = "session_closed"

    INVALID_MOVE = "invalid_move"
    COLUMN_FULL = "column_full"
    NOT_YOUR_TURN = "not_your_turn"
    SESSION_NOT_ACTIVE = "session_not_active"

    NOT_IMPLEMENTED = "not_implemented"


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


# Las reglas del dominio lanzan este error para que HTTP decida el estado y el cuerpo.
class ApiError(Exception):

    def __init__(self, code: ErrorCode, detail: str = ""):
        super().__init__(code.value)
        self.code = code
        self.detail = detail

    @property
    def status_code(self) -> int:
        return HTTP_STATUS[self.code]
