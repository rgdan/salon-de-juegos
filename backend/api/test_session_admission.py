from unittest.mock import patch
from uuid import uuid4

from django.db import IntegrityError
from rest_framework.test import APITestCase

from . import engines
from .authentication import SupabaseUser
from .models import GameRound, GameSession, SessionParticipant, SessionStatus
from .services import get_session_service
from .sessions.admission import MAX_CODE_ATTEMPTS

MEMORY = {"game": "memory", "config": {"pairs": 6}}
CONNECT4 = {"game": "connect4", "config": {"tokens": "sun_moon"}}


class SessionAdmissionTests(APITestCase):
    sessions = "/api/v1/sessions/"
    join_url = sessions + "join/"

    def setUp(self):
        self.host = SupabaseUser(str(uuid4()))
        self.guest = SupabaseUser(str(uuid4()))
        self.other = SupabaseUser(str(uuid4()))
        self.client.force_authenticate(self.host)

    def create(self, rounds=None):
        response = self.client.post(self.sessions, {"rounds": rounds or [MEMORY, CONNECT4]}, format="json")
        self.assertEqual(response.status_code, 201)
        return response.json()

    def join(self, user, code):
        self.client.force_authenticate(user)
        return self.client.post(self.join_url, {"code": code}, format="json")

    def assert_error(self, response, status, code):
        self.assertEqual(response.status_code, status)
        self.assertEqual(response.json()["code"], code)
        self.assertTrue(response.json()["detail"])

    def test_waiting_session_preserves_plan_and_host(self):
        plan = [MEMORY, CONNECT4, {"game": "memory", "config": {"pairs": 8}}]
        view = self.create(plan)
        self.assertRegex(view["code"], r"^[A-Z0-9]{6}$")
        self.assertEqual((view["status"], view["revision"], view["viewer_seat"]), ("waiting", 0, 0))
        self.assertEqual(view["progress"], {"index": 0, "total": 3})
        self.assertIsNone(view["phase"])
        self.assertIsNone(view["round"])
        session = GameSession.objects.get(pk=view["id"])
        self.assertEqual((session.plan, session.code, session.host_sub), (plan, view["code"], self.host.sub))
        self.assertEqual(list(session.participants.values_list("seat", "user_sub")), [(0, self.host.sub)])
        self.assertFalse(session.rounds.exists())
        self.assertEqual(self.join(self.host, view["code"]).json(), view)

    def test_twenty_repeated_games_are_allowed(self):
        self.assertEqual(self.create([CONNECT4] * 20)["progress"]["total"], 20)

    def test_invalid_plans_and_client_supplied_identity(self):
        for rounds in (
            [], [MEMORY], [MEMORY] * 21,
            [MEMORY, {"game": "memory", "config": {"pairs": 7}}],
            [{"game": "connect4", "config": {"tokens": "other"}}, MEMORY],
            [CONNECT4, {"game": "other", "config": {}}],
        ):
            with self.subTest(rounds=rounds):
                self.assert_error(self.client.post(self.sessions, {"rounds": rounds}, format="json"), 400, "bad_request")
        for field in ("host_sub", "seat", "code"):
            body = {"rounds": [MEMORY, CONNECT4], field: "other"}
            self.assert_error(self.client.post(self.sessions, body, format="json"), 400, "bad_request")
        self.assertFalse(GameSession.objects.exists())

    def test_authentication_required(self):
        self.client.force_authenticate(None)
        for response in (
            self.client.get(self.sessions),
            self.client.post(self.sessions, {"rounds": [MEMORY, CONNECT4]}, format="json"),
            self.client.post(self.join_url, {"code": "ABC123"}, format="json"),
            self.client.get(f"{self.sessions}{uuid4()}/"),
        ):
            self.assert_error(response, 401, "unauthenticated")

    def test_join_requires_text_and_rejects_extra_fields(self):
        for code in (123456, 1.5, True, None, [], {}, "", "   ", "A" * 33, " " * 32 + "A"):
            with self.subTest(code=code):
                self.assert_error(self.join(self.guest, code), 400, "bad_request")
        for field in ("seat", "user_sub"):
            response = self.client.post(self.join_url, {"code": "ABC123", field: 1}, format="json")
            self.assert_error(response, 400, "bad_request")
        self.assert_error(self.join(self.guest, "ABC123"), 404, "invalid_code")
        self.assert_error(self.join(self.guest, "123456"), 404, "invalid_code")

    @patch("api.sessions.admission._generate_code", return_value="K7M2Q9")
    def test_normalized_join_starts_memory_and_hides_code(self, generate):
        waiting = self.create()
        response = self.join(self.guest, "  k7M2q9  ")
        self.assertEqual(response.status_code, 200)
        active = response.json()
        self.assertEqual((active["status"], active["phase"], active["revision"]), ("active", "playing", 1))
        self.assertEqual(active["viewer_seat"], 1)
        self.assertIsNone(active["code"])
        self.assertEqual([p["seat"] for p in active["players"]], [0, 1])
        self.assertEqual(active["round"]["available_actions"], [])
        self.client.force_authenticate(self.host)
        host = self.client.get(f"{self.sessions}{waiting['id']}/").json()
        self.assertIsNone(host["code"])
        self.assertEqual(len(host["round"]["available_actions"]), 12)
        for view in (active, host):
            self.assertEqual(view["round"]["game"], "memory")
            self.assertEqual(view["round"]["turn"], 0)
            for cell in view["round"]["board"]["cells"]:
                self.assertEqual((cell["state"], cell["appearance"], cell["seat"]), ("hidden", None, None))
        game = GameRound.objects.get()
        self.assertEqual((game.index, game.engine_version, game.config), (0, "1", MEMORY["config"]))

    def test_connect4_first_with_selected_tokens(self):
        first = {"game": "connect4", "config": {"tokens": "circle_diamond"}}
        waiting = self.create([first, MEMORY])
        view = self.join(self.guest, waiting["code"]).json()["round"]
        self.assertEqual((view["game"], view["config"]), ("connect4", first["config"]))
        self.assertEqual((view["board"]["rows"], view["board"]["columns"], view["turn"]), (6, 7, 0))
        self.assertEqual(GameRound.objects.get().index, 0)

    def test_reentry_preserves_move_and_revision(self):
        waiting = self.create()
        self.join(self.guest, waiting["code"])
        service = get_session_service()
        service.move(self.host.sub, waiting["id"], 1, {"type": "reveal", "row": 0, "column": 0})
        original = GameRound.objects.get().state
        for seat, user in enumerate((self.host, self.guest)):
            view = self.join(user, waiting["code"]).json()
            self.assertEqual((view["viewer_seat"], view["revision"]), (seat, 2))
            self.assertEqual(view["round"]["board"]["cells"][0]["state"], "revealed")
        self.assertEqual(GameRound.objects.get().state, original)
        self.assertEqual(SessionParticipant.objects.count(), 2)
        self.assert_error(self.join(self.other, waiting["code"]), 409, "room_full")

    def test_list_and_detail_are_private(self):
        own = self.create()
        self.client.force_authenticate(self.other)
        other = self.create()
        self.assert_error(self.client.get(f"{self.sessions}{own['id']}/"), 403, "forbidden")
        self.join(self.guest, own["code"])
        for user, expected, status in ((self.host, own, "active"), (self.guest, own, "active"),
                                       (self.other, other, "waiting")):
            self.client.force_authenticate(user)
            items = self.client.get(self.sessions).json()["results"]
            self.assertEqual([(x["id"], x["status"]) for x in items], [(expected["id"], status)])
            self.assertNotIn("code", items[0])
        self.assert_error(self.client.get(f"{self.sessions}{own['id']}/"), 403, "forbidden")

    def test_closed_sessions_only_allow_existing_participants(self):
        waiting = self.create()
        self.join(self.guest, waiting["code"])
        for status in (SessionStatus.SUSPENDED, SessionStatus.CANCELLED, SessionStatus.FINISHED):
            with self.subTest(status=status):
                GameSession.objects.filter(pk=waiting["id"]).update(status=status, phase=None)
                self.assert_error(self.join(self.other, waiting["code"]), 409, "session_closed")
                view = self.join(self.guest, waiting["code"]).json()
                self.assertEqual((view["status"], view["revision"]), (status, 1))

    def test_cancelled_waiting_session_rejects_new_player(self):
        waiting = self.create()
        get_session_service().act(self.host.sub, waiting["id"], 0, "cancel")
        self.assert_error(self.join(self.guest, waiting["code"]), 409, "session_closed")
        self.assertFalse(GameRound.objects.exists())

    def test_engine_failure_rolls_back_admission(self):
        for first in (MEMORY, CONNECT4):
            with self.subTest(game=first["game"]):
                waiting = self.create([first, MEMORY])
                engine = engines.get(first["game"], engines.current_version(first["game"]))
                with patch.object(engine, "start", side_effect=RuntimeError("engine failure")):
                    with self.assertRaisesRegex(RuntimeError, "engine failure"):
                        get_session_service().join(self.guest.sub, waiting["code"])
                self.assertEqual(self.client.get(f"{self.sessions}{waiting['id']}/").json(), waiting)
                self.assertFalse(GameRound.objects.filter(session_id=waiting["id"]).exists())

    def test_code_collisions_are_bounded(self):
        original = self.create()
        with patch("api.sessions.admission._generate_code", return_value=original["code"]) as generate:
            response = self.client.post(self.sessions, {"rounds": [CONNECT4, MEMORY]}, format="json")
            self.assert_error(response, 409, "conflict")
            self.assertEqual(generate.call_count, MAX_CODE_ATTEMPTS)
        self.assertEqual(GameSession.objects.count(), 1)
        self.assertEqual(SessionParticipant.objects.count(), 1)

    def test_host_failure_rolls_back_session(self):
        with patch.object(SessionParticipant, "save", side_effect=IntegrityError("host failure")):
            with self.assertRaisesRegex(IntegrityError, "host failure"):
                get_session_service().create(self.host.sub, [MEMORY, CONNECT4])
        self.assertFalse(GameSession.objects.exists())
