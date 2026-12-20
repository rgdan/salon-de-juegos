from unittest.mock import patch

from django.test import TestCase

from .errors import ApiError, ErrorCode
from .models import GameSession, SessionParticipant, SessionPhase, SessionStatus
from .projections import SessionProjectionSerializer
from .services import get_session_service
from .sessions.rounds import start_round


def reveal(row, column):
    return {"type": "reveal", "row": row, "column": column}


HIDE = {"type": "hide_pair"}


class MemorySessionTests(TestCase):
    def setUp(self):
        self.service = get_session_service()
        random = self.enterContext(patch("api.games.memory.SystemRandom"))
        self.shuffle = random.return_value.shuffle
        self.shuffle.side_effect = list.sort
        self.session = GameSession.objects.create(
            code="MEM018", host_sub="host", status=SessionStatus.ACTIVE, phase=SessionPhase.PLAYING,
            plan=[
                {"game": "memory", "config": {"pairs": 6}},
                {"game": "connect4", "config": {"tokens": "sun_moon"}},
            ],
        )
        for seat, actor in enumerate(("host", "guest")):
            SessionParticipant.objects.create(session=self.session, seat=seat, user_sub=actor)
        self.session_id = str(self.session.pk)
        self.round = start_round(self.session, 0)

    def test_moves_persist_and_both_players_receive_public_cells(self):
        self.assertEqual(self.round.engine_version, "1")
        first = self.service.move("host", self.session_id, 0, reveal(0, 0))
        self.assertEqual(first["revision"], 1)
        self.assertEqual(self.service.get("host", self.session_id), first)
        guest = self.service.get("guest", self.session_id)
        self.assertEqual(guest["round"]["available_actions"], [])
        for view in (first, guest):
            public = SessionProjectionSerializer(view).data["round"]
            self.assertEqual(public, view["round"])
            cells = public["board"]["cells"]
            self.assertEqual(cells[0]["appearance"], {"color": "red", "symbol": "circle"})
            self.assertTrue(all(c["appearance"] is None and c["seat"] is None for c in cells[1:]))
        self.service.move("host", self.session_id, 1, reveal(0, 1))
        self.round.refresh_from_db()
        self.assertEqual(self.round.state["matched"][:2], [0, 0])
        saved = self.service.get("guest", self.session_id)
        self.assertEqual(saved["revision"], 2)
        self.assertEqual(saved["round"]["score"][0]["points"], 1)

    def test_rejected_moves_preserve_state_and_revision(self):
        first = self.service.move("host", self.session_id, 0, reveal(0, 0))
        for actor, revision, action, code, status in (
            ("host", 0, reveal(0, 1), ErrorCode.STALE_REVISION, 409),
            ("guest", 1, reveal(0, 1), ErrorCode.NOT_YOUR_TURN, 422),
            ("host", 1, reveal(0, 0), ErrorCode.INVALID_MOVE, 422),
            ("other", 1, reveal(0, 1), ErrorCode.FORBIDDEN, 403),
        ):
            with self.subTest(code=code):
                with self.assertRaises(ApiError) as caught:
                    self.service.move(actor, self.session_id, revision, action)
                self.assertEqual((caught.exception.code, caught.exception.status_code), (code, status))
                self.assertEqual(self.service.get("host", self.session_id), first)

    def suspend_and_resume(self, actor, action):
        before = self.service.get(actor, self.session_id)
        revision = before["revision"]
        self.round.refresh_from_db()
        private = self.round.state
        suspended = self.service.act(actor, self.session_id, revision, "suspend")
        self.assertEqual(suspended["status"], "suspended")
        self.assertEqual(suspended["round"], {**before["round"], "available_actions": []})
        with self.assertRaises(ApiError) as caught:
            self.service.move(actor, self.session_id, revision + 1, action)
        self.assertEqual(caught.exception.code, ErrorCode.SESSION_NOT_ACTIVE)
        resumed = self.service.act(actor, self.session_id, revision + 1, "resume")
        self.assertEqual(resumed["status"], "active")
        self.assertEqual(resumed["revision"], revision + 2)
        self.assertEqual(resumed["round"], before["round"])
        self.round.refresh_from_db()
        self.assertEqual(self.round.state, private)
        self.shuffle.assert_called_once()
        return self.service.move(actor, self.session_id, resumed["revision"], action)

    def test_resume_with_one_card_revealed(self):
        self.service.move("host", self.session_id, 0, reveal(0, 0))
        after = self.suspend_and_resume("host", reveal(0, 1))
        self.assertEqual(after["round"]["score"][0]["points"], 1)
        self.assertEqual(after["round"]["turn"], 0)

    def test_resume_with_hide_pending(self):
        self.service.move("host", self.session_id, 0, reveal(0, 0))
        self.service.move("host", self.session_id, 1, reveal(0, 2))
        pending = self.service.get("guest", self.session_id)["round"]
        self.assertEqual(pending["step"], "hide_pending")
        self.assertEqual(pending["available_actions"], [HIDE])
        after = self.suspend_and_resume("guest", HIDE)
        self.assertEqual(after["revision"], 5)
        self.assertEqual(after["round"]["step"], "play")
        self.assertEqual(after["round"]["turn"], 1)
        self.assertEqual(len(after["round"]["available_actions"]), 12)

    def test_connect4_uses_its_own_engine_in_the_same_plan(self):
        # Preparamos la segunda ronda directamente, sin simular el avance de SDJ-17.
        self.session.round_index = 1
        self.session.save(update_fields=["round_index"])
        second = start_round(self.session, 1)
        self.assertEqual((second.game, second.engine_version), ("connect4", "1"))
        with self.assertRaises(ApiError) as caught:
            self.service.move("host", self.session_id, 0, reveal(0, 0))
        self.assertEqual(caught.exception.code, ErrorCode.INVALID_MOVE)
        view = self.service.move("host", self.session_id, 0, {"type": "drop", "column": 2})
        board = view["round"]["board"]
        self.assertEqual((board["rows"], board["columns"]), (6, 7))
        self.assertEqual(board["cells"][5 * 7 + 2]["seat"], 0)
        original = self.round.state
        self.round.refresh_from_db()
        self.assertEqual(self.round.state, original)
