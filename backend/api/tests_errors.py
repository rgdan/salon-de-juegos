from django.test import SimpleTestCase
from rest_framework import exceptions as drf
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory

from .errors import HTTP_STATUS, ApiError, ErrorCode


def _view_raising(exc):
    @api_view(["GET"])
    def view(request):
        raise exc

    return view


def _call(exc):
    return _view_raising(exc)(APIRequestFactory().get("/x/"))


class ErrorCatalogTests(SimpleTestCase):
    def test_every_code_has_an_http_status(self):
        self.assertEqual(set(HTTP_STATUS), set(ErrorCode))

    def test_codes_are_unique_snake_case(self):
        values = [c.value for c in ErrorCode]
        self.assertEqual(len(values), len(set(values)))
        for value in values:
            self.assertRegex(value, r"^[a-z]+(_[a-z]+)*$")


class ExceptionHandlerTests(SimpleTestCase):
    def test_api_error_uses_its_code_and_status(self):
        cases = [
            (ErrorCode.STALE_REVISION, 409),
            (ErrorCode.COLUMN_FULL, 422),
            (ErrorCode.INVALID_CODE, 404),
            (ErrorCode.ROOM_FULL, 409),
            (ErrorCode.SESSION_CLOSED, 409),
        ]
        for code, status in cases:
            with self.subTest(code=code):
                response = _call(ApiError(code))
                self.assertEqual(response.status_code, status)
                self.assertEqual(response.data["code"], code.value)

    def test_not_authenticated_is_401(self):
        response = _call(drf.NotAuthenticated())
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data["code"], "unauthenticated")

    def test_authentication_failed_is_401(self):
        response = _call(drf.AuthenticationFailed())
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data["code"], "unauthenticated")

    def test_permission_denied_is_403(self):
        response = _call(drf.PermissionDenied())
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.data["code"], "forbidden")

    def test_not_found_is_404(self):
        response = _call(drf.NotFound())
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data["code"], "not_found")

    def test_validation_error_is_400_with_field_errors(self):
        response = _call(drf.ValidationError({"revision": ["This field is required."]}))
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["code"], "bad_request")
        self.assertIn("revision", response.data["errors"])

    def test_malformed_json_is_400(self):
        @api_view(["POST"])
        def view(request):
            return Response(request.data)

        request = APIRequestFactory().post("/x/", "{no", content_type="application/json")
        response = view(request)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["code"], "bad_request")
