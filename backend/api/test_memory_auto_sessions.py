from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from django.db import connections
from django.test import TestCase, TransactionTestCase, skipUnlessDBFeature
from rest_framework.test import APIClient

from .errors import ApiError, ErrorCode
from .games.memory import MemoryEngine
from .models import GameRound, PlayerProfile
from .sessions.service import DatabaseSessionService

MEMORY = {"game": "memory", "config": {"pairs": 6}}
CONNECT = {"game": "connect4", "config": {"tokens": "sun_moon"}}
HOST = str(uuid4())
CHOICE = "api.games.memory_auto.choice"


def reveal(index):
    row, column = divmod(index, 4)
    return {"type": "reveal", "row": row, "column": column}


def first(actions):
    return actions[0]


class MemorySoloTests(TestCase):
    def setUp(self):
        self.service = DatabaseSessionService()
        self.client = APIClient()
        self.client.force_authenticate(SimpleNamespace(sub=HOST, is_authenticated=True))
        # Las parejas quedan juntas en orden de lectura.
        shuffle = patch("api.games.memory.SystemRandom.shuffle", side_effect=list.sort)
        shuffle.start()
        self.addCleanup(shuffle.stop)

    def create(self, rounds):
        response = self.client.post("/api/v1/sessions/", {"mode": "solo", "rounds": rounds}, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        return response.json()

    def move(self, session, index):
        action = reveal(index)
        self.assertIn(action, session["round"]["available_actions"])
        return self.service.move(HOST, session["id"], session["revision"], action)

    def test_immediate_start_and_human_replay(self):
        session = self.create([MEMORY, CONNECT])
        self.assertEqual(session["status"], "active")
        self.assertIsNone(session["code"])
        self.assertTrue(session["players"][1]["automatic"])
        self.assertEqual(session["round"]["turn"], 0)
        session = self.move(session, 0)
        self.assertNotIn("intermediate_rounds", session)
        url = f"/api/v1/sessions/{session['id']}/"
        with patch(CHOICE, side_effect=lambda actions: actions[-1]):
            response = self.client.post(url + "moves/", {
                "revision": session["revision"], "action": reveal(2),
            }, format="json")
        self.assertEqual(response.status_code, 200)
        result = response.json()
        frames = result.pop("intermediate_rounds")
        self.assertEqual(len(frames), 13)
        self.assertEqual(result["revision"], session["revision"] + 1)
        self.assertEqual(self.client.get(url).json(), result)
        self.assertEqual(result["round"]["result"]["winner_seat"], 1)
        self.assertEqual(PlayerProfile.objects.get().points, 0)

        engine = MemoryEngine()
        config = MEMORY["config"]
        state = engine.start(config)
        state = engine.apply(state, config, 0, reveal(0))
        state = engine.apply(state, config, 0, reveal(2))
        for frame in frames:
            self.assertEqual(frame, engine.project(state, config, 0))
            self.assertEqual(frame["available_actions"], [])
            for cell in frame["board"]["cells"]:
                if cell["state"] == "hidden":
                    self.assertIsNone(cell["appearance"])
            action = engine.project(state, config, 1)["available_actions"][-1]
            state = engine.apply(state, config, 1, action)
        self.assertEqual(result["round"], engine.project(state, config, 0))
        self.assertEqual(GameRound.objects.get().state, state)

    def test_bot_miss_suspend_resume_and_cancel(self):
        session = self.move(self.create([MEMORY, MEMORY]), 0)
        choices = iter([0, 0, 1])
        with patch(CHOICE, side_effect=lambda actions: actions[next(choices)]):
            session = self.move(session, 2)
        frames = session["intermediate_rounds"]
        self.assertEqual(len(frames), 3)
        for frame, visible in zip(frames + [session["round"]], [{0, 2}, set(), {0}, {0, 2}]):
            self.assertEqual(
                {i for i, cell in enumerate(frame["board"]["cells"]) if cell["appearance"] is not None},
                visible,
            )
        self.assertEqual(session["round"]["turn"], 0)
        self.assertEqual(session["round"]["available_actions"], [{"type": "hide_pair"}])
        sid = session["id"]
        frozen = self.service.act(HOST, sid, session["revision"], "suspend")
        self.assertEqual(frozen["round"]["available_actions"], [])
        resumed = self.service.act(HOST, sid, frozen["revision"], "resume")
        self.assertEqual(resumed["round"], session["round"])
        self.assertNotIn("intermediate_rounds", resumed)
        hidden = self.service.move(HOST, sid, resumed["revision"], {"type": "hide_pair"})
        self.assertEqual(len(hidden["round"]["available_actions"]), 12)
        self.service.act(HOST, sid, hidden["revision"], "cancel")
        self.assertFalse(PlayerProfile.objects.exists())

    def test_win_then_draw_and_experience(self):
        session = self.create([MEMORY, {"game": "memory", "config": {"pairs": 8}}])
        for index in range(12):
            session = self.move(session, index)
        self.assertEqual(session["phase"], "between_rounds")
        self.assertEqual(session["round"]["result"]["winner_seat"], 0)
        self.assertEqual(PlayerProfile.objects.get().points, 3)
        session = self.service.act(HOST, session["id"], session["revision"], "advance")
        for index in range(9):
            session = self.move(session, index)
        with patch(CHOICE, side_effect=first):
            session = self.move(session, 10)
        self.assertEqual(session["status"], "finished")
        self.assertEqual(session["round"]["result"]["outcome"], "draw")
        self.assertEqual(session["result"]["winner_seat"], 0)
        self.assertEqual([s["points"] for s in session["scores"]], [4, 1])
        self.assertEqual(PlayerProfile.objects.get(user_sub=HOST).points, 4)
        self.assertEqual(PlayerProfile.objects.count(), 1)

    def test_multiplayer_waits_for_guest_to_hide(self):
        session = self.service.create(HOST, [MEMORY, MEMORY])
        self.assertEqual(session["status"], "waiting")
        guest = str(uuid4())
        joined = self.service.join(guest, session["code"])
        self.assertEqual(joined["round"]["available_actions"], [])
        session = self.service.get(HOST, session["id"])
        session = self.move(self.move(session, 0), 2)
        self.assertNotIn("intermediate_rounds", session)
        view = self.service.get(guest, session["id"])
        self.assertEqual(view["round"]["available_actions"], [{"type": "hide_pair"}])

    def test_connect_n_still_responds_once(self):
        session = self.create([CONNECT, MEMORY])
        result = self.service.move(HOST, session["id"], session["revision"], {"type": "drop", "column": 0})
        self.assertNotIn("intermediate_rounds", result)
        self.assertEqual(result["round"]["turn"], 0)
        self.assertEqual(sum(c["seat"] is not None for c in result["round"]["board"]["cells"]), 2)

    def test_stalled_engine_rolls_back_whole_turn(self):
        session = self.move(self.create([MEMORY, MEMORY]), 0)
        apply = MemoryEngine.apply

        def stalled(engine, state, config, seat, action):
            return state if seat == 1 else apply(engine, state, config, seat, action)

        with patch.object(MemoryEngine, "apply", stalled), patch(CHOICE, side_effect=first) as choose:
            with self.assertRaises(ApiError) as error:
                self.move(session, 2)
            self.assertEqual(error.exception.code, ErrorCode.CONFLICT)
            self.assertEqual(choose.call_count, 13)
        self.assertEqual(self.service.get(HOST, session["id"]), session)
        self.assertFalse(PlayerProfile.objects.exists())


class MemorySoloConcurrencyTests(TransactionTestCase):
    @skipUnlessDBFeature("has_select_for_update")
    def test_duplicate_miss_triggers_one_bot_turn_and_one_credit(self):
        service = DatabaseSessionService()
        with patch("api.games.memory.SystemRandom.shuffle", side_effect=list.sort):
            session = service.create(HOST, [MEMORY, MEMORY], "solo")
        sid = session["id"]
        for index in range(7):
            session = service.move(HOST, sid, session["revision"], reveal(index))
        barrier = Barrier(2)

        def submit():
            try:
                barrier.wait(timeout=10)
                result = service.move(HOST, sid, session["revision"], reveal(8))
                return result["round"]["result"]["outcome"]
            except ApiError as error:
                return error.code
            finally:
                connections.close_all()

        with patch(CHOICE, side_effect=first) as choose, ThreadPoolExecutor(2) as pool:
            futures = [pool.submit(submit) for _ in range(2)]
            self.assertCountEqual([f.result() for f in futures], ["draw", ErrorCode.STALE_REVISION])
            self.assertEqual(choose.call_count, 7)
        self.assertEqual(service.get(HOST, sid)["revision"], session["revision"] + 1)
        self.assertEqual(PlayerProfile.objects.get().points, 1)
