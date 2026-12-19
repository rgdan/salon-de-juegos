from django.test import SimpleTestCase, override_settings

from .errors import ApiError, ErrorCode
from .services import get_profile_service, get_session_service

SESSION_CALLS = {
    "list": ("a",),
    "create": ("a", []),
    "get": ("a", "id"),
    "join": ("a", "K7M2Q9"),
    "move": ("a", "id", 1, {}),
    "act": ("a", "id", 1, "cancel"),
}


class DefaultServices(SimpleTestCase):
    def test_every_session_method_answers_not_implemented(self):
        service = get_session_service()
        for name, args in SESSION_CALLS.items():
            with self.subTest(method=name), self.assertRaises(ApiError) as ctx:
                getattr(service, name)(*args)
            self.assertEqual(ctx.exception.code, ErrorCode.NOT_IMPLEMENTED)
            self.assertEqual(ctx.exception.status_code, 501)

    def test_every_profile_method_answers_not_implemented(self):
        service = get_profile_service()
        for call in (lambda: service.get("a"), lambda: service.update("a", {"nick": "x"})):
            with self.assertRaises(ApiError) as ctx:
                call()
            self.assertEqual(ctx.exception.code, ErrorCode.NOT_IMPLEMENTED)

    @override_settings(API_SESSION_SERVICE="api.tests_services.Fake")
    def test_service_is_swapped_from_settings(self):
        self.assertEqual(get_session_service().get("a", "id"), {"fake": True})


class Fake:
    def get(self, actor, session_id):
        return {"fake": True}
