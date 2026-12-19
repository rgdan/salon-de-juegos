import copy
import json
from pathlib import Path
from types import SimpleNamespace

from django.conf import settings
from django.test import SimpleTestCase, override_settings
from rest_framework.test import APIClient

from .errors import ApiError, ErrorCode

EXAMPLES = Path(settings.BASE_DIR).parent / "docs" / "api" / "examples"
SID = "c4a9e0d7-18b2-47f3-b5de-6a3c9f2e7d02"


def load(name):
    return json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf8"))


class FakeSessions:
    """Servicio de prueba: devuelve los ejemplos y anota cada llamada."""

    calls = []
    raises = None  # ApiError a lanzar en la siguiente llamada
    extra = None  # claves privadas a colar en la respuesta

    def _do(self, name, *args, result):
        FakeSessions.calls.append((name, *args))
        if FakeSessions.raises:
            raise FakeSessions.raises
        result = copy.deepcopy(result)
        if FakeSessions.extra:
            result.update(FakeSessions.extra)
        return result

    def list(self, actor):
        return self._do("list", actor, result=load("sessions-list"))["results"]

    def create(self, actor, rounds):
        return self._do("create", actor, rounds, result=load("session-waiting"))

    def get(self, actor, session_id):
        return self._do("get", actor, session_id, result=load("session-memory"))

    def join(self, actor, code):
        return self._do("join", actor, code, result=load("session-memory"))

    def move(self, actor, session_id, revision, action):
        return self._do("move", actor, session_id, revision, action, result=load("session-connect4"))

    def act(self, actor, session_id, revision, kind):
        return self._do("act", actor, session_id, revision, kind, result=load("session-finished"))


class FakeProfile:
    calls = []

    def get(self, actor):
        FakeProfile.calls.append(("get", actor))
        return load("me")

    def update(self, actor, changes):
        FakeProfile.calls.append(("update", actor, changes))
        return {**load("me"), **changes}


FAKES = {
    "API_SESSION_SERVICE": "api.tests_views.FakeSessions",
    "API_PROFILE_SERVICE": "api.tests_views.FakeProfile",
}
ROUTES = [
    ("get", "/api/v1/me/"),
    ("patch", "/api/v1/me/"),
    ("get", "/api/v1/sessions/"),
    ("post", "/api/v1/sessions/"),
    ("post", "/api/v1/sessions/join/"),
    ("get", f"/api/v1/sessions/{SID}/"),
    ("post", f"/api/v1/sessions/{SID}/moves/"),
    ("post", f"/api/v1/sessions/{SID}/actions/"),
]
USER = SimpleNamespace(is_authenticated=True, pk="u-1", sub="sub-luna")


class ViewTestCase(SimpleTestCase):
    def setUp(self):
        FakeSessions.calls, FakeSessions.raises, FakeSessions.extra = [], None, None
        FakeProfile.calls = []
        self.client = APIClient()
        self.client.force_authenticate(user=USER)

    def send(self, method, url, body=None):
        return getattr(self.client, method)(url, body, format="json") if body is not None else getattr(self.client, method)(url)


class Identity(SimpleTestCase):
    def test_every_route_answers_401_without_a_token(self):
        client = APIClient()
        for method, url in ROUTES:
            with self.subTest(route=f"{method} {url}"):
                response = getattr(client, method)(url, {}, format="json")
                self.assertEqual(response.status_code, 401)
                self.assertEqual(response.json()["code"], "unauthenticated")

    def test_health_stays_public(self):
        self.assertEqual(APIClient().get("/api/v1/health/").json(), {"status": "ok"})

    def test_unconnected_services_answer_501(self):
        client = APIClient()
        client.force_authenticate(user=USER)
        response = client.get("/api/v1/sessions/")
        self.assertEqual(response.status_code, 501)
        self.assertEqual(response.json()["code"], "not_implemented")


@override_settings(**FAKES)
class Profile(ViewTestCase):
    def test_get_returns_the_profile_of_the_token_identity(self):
        response = self.send("get", "/api/v1/me/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), load("me"))
        self.assertEqual(FakeProfile.calls, [("get", "sub-luna")])

    def test_patch_sends_only_validated_changes(self):
        response = self.send("patch", "/api/v1/me/", {"nick": "  Nova ", "language": "en"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["nick"], "Nova")
        self.assertEqual(FakeProfile.calls, [("update", "sub-luna", {"nick": "Nova", "language": "en"})])

    def test_patch_rejects_blank_nick_and_foreign_fields(self):
        for body in ({"nick": "   "}, {"points": 500}, {"user": "someone-else"}):
            with self.subTest(body=body):
                response = self.send("patch", "/api/v1/me/", body)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["code"], "bad_request")
        self.assertEqual(FakeProfile.calls, [])


@override_settings(**FAKES)
class Sessions(ViewTestCase):
    def test_list_wraps_summaries_in_results(self):
        response = self.send("get", "/api/v1/sessions/")
        self.assertEqual(response.json(), load("sessions-list"))
        self.assertEqual(FakeSessions.calls, [("list", "sub-luna")])

    def test_create_answers_201_with_the_projection(self):
        response = self.send("post", "/api/v1/sessions/", load("create-session-request"))
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json(), load("session-waiting"))
        name, actor, rounds = FakeSessions.calls[0]
        self.assertEqual((name, actor), ("create", "sub-luna"))
        self.assertEqual(rounds, load("create-session-request")["rounds"])

    def test_create_with_one_round_is_400_and_never_reaches_the_service(self):
        body = {"rounds": [{"game": "memory", "config": {"pairs": 6}}]}
        response = self.send("post", "/api/v1/sessions/", body)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(FakeSessions.calls, [])

    def test_detail_returns_the_projection(self):
        response = self.send("get", f"/api/v1/sessions/{SID}/")
        self.assertEqual(response.json(), load("session-memory"))
        self.assertEqual(FakeSessions.calls, [("get", "sub-luna", SID)])

    def test_detail_errors_become_403_and_404(self):
        for code, status in ((ErrorCode.FORBIDDEN, 403), (ErrorCode.NOT_FOUND, 404)):
            with self.subTest(code=code):
                FakeSessions.raises = ApiError(code)
                response = self.send("get", f"/api/v1/sessions/{SID}/")
                self.assertEqual(response.status_code, status)
                self.assertEqual(response.json()["code"], code.value)

    def test_private_engine_state_never_leaves_the_processor(self):
        FakeSessions.extra = {"engine_state": {"deck": [1, 2, 3]}}
        body = self.send("get", f"/api/v1/sessions/{SID}/").json()
        self.assertNotIn("engine_state", body)


@override_settings(**FAKES)
class Join(ViewTestCase):
    def test_code_is_normalized_before_reaching_the_service(self):
        response = self.send("post", "/api/v1/sessions/join/", {"code": " k7m2q9 "})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), load("session-memory"))
        self.assertEqual(FakeSessions.calls, [("join", "sub-luna", "K7M2Q9")])

    def test_invalid_code_full_room_and_closed_session_have_their_own_codes(self):
        cases = [
            (ErrorCode.INVALID_CODE, 404, "error-invalid-code"),
            (ErrorCode.ROOM_FULL, 409, "error-room-full"),
            (ErrorCode.SESSION_CLOSED, 409, "error-session-closed"),
        ]
        for code, status, example in cases:
            with self.subTest(code=code):
                FakeSessions.raises = ApiError(code, load(example)["detail"])
                response = self.send("post", "/api/v1/sessions/join/", {"code": "K7M2Q9"})
                self.assertEqual(response.status_code, status)
                self.assertEqual(response.json(), load(example))

    def test_join_is_not_mistaken_for_a_session_id(self):
        self.send("post", "/api/v1/sessions/join/", {"code": "K7M2Q9"})
        self.assertEqual(FakeSessions.calls[0][0], "join")

    def test_missing_code_is_400(self):
        self.assertEqual(self.send("post", "/api/v1/sessions/join/", {}).status_code, 400)


@override_settings(**FAKES)
class Moves(ViewTestCase):
    URL = f"/api/v1/sessions/{SID}/moves/"

    def test_successful_move_returns_the_next_revision(self):
        response = self.send("post", self.URL, load("move-request-connect4-drop"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["revision"], 8)
        self.assertEqual(response.json(), load("session-connect4"))
        self.assertEqual(FakeSessions.calls, [("move", "sub-luna", SID, 7, {"type": "drop", "column": 2})])

    def test_stale_revision_is_409(self):
        FakeSessions.raises = ApiError(ErrorCode.STALE_REVISION, load("error-stale-revision")["detail"])
        response = self.send("post", self.URL, load("move-request-connect4-drop"))
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json(), load("error-stale-revision"))

    def test_invalid_move_is_422(self):
        FakeSessions.raises = ApiError(ErrorCode.COLUMN_FULL, load("error-column-full")["detail"])
        response = self.send("post", self.URL, load("move-request-connect4-drop"))
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json(), load("error-column-full"))

    def test_malformed_bodies_are_400_and_skip_the_service(self):
        bodies = [
            {"action": {"type": "drop", "column": 2}},
            {"revision": 7, "action": {"type": "drop", "column": 2, "row": 0}},
            {"revision": 7, "action": {"type": "drop"}},
            {"revision": 7, "action": {"type": "drop", "column": 2}, "actor": "sub-alex"},
        ]
        for body in bodies:
            with self.subTest(body=body):
                self.assertEqual(self.send("post", self.URL, body).status_code, 400)
        self.assertEqual(FakeSessions.calls, [])

    def test_malformed_json_is_400(self):
        response = self.client.post(self.URL, "{no", content_type="application/json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["code"], "bad_request")

    def test_identity_comes_from_the_token_not_the_body(self):
        self.send("post", self.URL, load("move-request-connect4-drop"))
        self.assertEqual(FakeSessions.calls[0][1], "sub-luna")


@override_settings(**FAKES)
class Actions(ViewTestCase):
    URL = f"/api/v1/sessions/{SID}/actions/"

    def test_lifecycle_action_returns_the_projection(self):
        response = self.send("post", self.URL, load("session-action-request"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), load("session-finished"))
        self.assertEqual(FakeSessions.calls, [("act", "sub-luna", SID, 21, "advance")])

    def test_unknown_action_is_400(self):
        self.assertEqual(self.send("post", self.URL, {"revision": 1, "type": "pause"}).status_code, 400)
        self.assertEqual(FakeSessions.calls, [])

    def test_conflicts_are_409(self):
        for code in (ErrorCode.STALE_REVISION, ErrorCode.SESSION_NOT_ACTIVE):
            with self.subTest(code=code):
                FakeSessions.raises = ApiError(code)
                response = self.send("post", self.URL, {"revision": 1, "type": "suspend"})
                self.assertEqual(response.status_code, 409)
                self.assertEqual(response.json()["code"], code.value)
