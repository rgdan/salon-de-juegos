from unittest.mock import patch

from rest_framework.test import APITestCase

from .authentication import SupabaseUser
from .errors import ApiError, ErrorCode
from .models import GameRound, GameSession, PlayerProfile
from .profiles.service import credit_points
from .services import get_session_service
from .sessions.rounds import start_round

CONNECT4 = {"game": "connect4", "config": {"tokens": "sun_moon"}}
MEMORY = {"game": "memory", "config": {"pairs": 6}}
DROP = {"type": "drop", "column": 0}


def start(service, host="alice", guest="bob", plan=None):
    waiting = service.create(host, plan or [CONNECT4, CONNECT4])
    return service.join(guest, waiting["code"])


def drops(service, view, columns, players=("alice", "bob")):
    for column in columns:
        actor = players[view["round"]["turn"]]
        view = service.move(actor, view["id"], view["revision"], {"type": "drop", "column": column})
    return view


class ProgressionTests(APITestCase):
    def setUp(self):
        self.service = get_session_service()
        self.client.force_authenticate(SupabaseUser("alice"))

    def action(self, view, kind="advance", status=200):
        response = self.client.post(
            f"/api/v1/sessions/{view['id']}/actions/",
            {"type": kind, "revision": view["revision"]}, format="json",
        )
        self.assertEqual(response.status_code, status, response.data)
        return response.json()

    def win(self):
        return drops(self.service, start(self.service), [0, 1, 0, 1, 0, 1, 0])

    def test_host_then_guest_win_and_session_draw(self):
        first = self.win()
        self.assertEqual((first["phase"], first["next_game"]), ("between_rounds", "connect4"))
        self.assertIsNone(first["result"])
        saved = GameRound.objects.get()
        self.assertEqual(saved.status, "finished")
        self.assertIsNotNone(saved.finished_at)
        self.assertEqual(saved.result, first["round"]["result"])
        self.assertEqual(saved.result["points"], first["scores"])
        self.assertEqual(PlayerProfile.objects.get(pk="alice").points, 3)
        self.assertEqual(PlayerProfile.objects.get(pk="bob").points, 0)
        second = self.action(first)
        self.assertEqual((second["progress"]["index"], second["phase"]), (1, "playing"))
        self.assertEqual(second["scores"], first["scores"])
        final = drops(self.service, second, [0, 1, 0, 1, 0, 1, 2, 1])
        self.assertEqual(final["round"]["result"]["winner_seat"], 1)
        self.assertEqual(final["result"], {"outcome": "draw", "winner_seat": None})
        self.assertEqual((final["status"], final["phase"], final["next_game"]), ("finished", None, None))
        self.assertEqual([s["points"] for s in final["scores"]], [3, 3])
        self.assertEqual(self.service.list("bob")[0]["result"], final["result"])
        self.assertEqual(self.service.get("bob", final["id"]), final)
        self.assertEqual(self.action(final, status=409)["code"], "session_not_active")
        self.assertEqual(PlayerProfile.objects.get(pk="bob").points, 3)

    def test_memory_draw_levels_and_final_winner(self):
        for actor, points in (("alice", 9), ("bob", 24)):
            PlayerProfile.objects.create(user_sub=actor, points=points, nick=actor, language="en")
        with patch("api.games.memory.SystemRandom.shuffle", return_value=None):
            view = start(self.service, plan=[MEMORY, CONNECT4])
        # Tres pares por jugador, con un fallo para ceder el turno.
        for position in (0, 6, 1, 7, 2, 8, 3, 4, None, 3, 9, 4, 10, 5, 11):
            actor = ("alice", "bob")[view["round"]["turn"]]
            action = {"type": "hide_pair"} if position is None else {
                "type": "reveal", "row": position // 4, "column": position % 4,
            }
            view = self.service.move(actor, view["id"], view["revision"], action)
        self.assertEqual(view["round"]["result"]["outcome"], "draw")
        self.assertEqual([s["points"] for s in view["scores"]], [1, 1])
        for actor, points, level in (("alice", 10, "intermediate"), ("bob", 25, "advanced")):
            self.client.force_authenticate(SupabaseUser(actor))
            self.assertEqual(self.client.get("/api/v1/me/").json(), {
                "nick": actor, "language": "en", "points": points, "level": level,
            })
        self.client.force_authenticate(SupabaseUser("alice"))
        final = drops(self.service, self.action(view), [0, 1, 0, 1, 0, 1, 0])
        self.assertEqual(final["result"], {"outcome": "win", "winner_seat": 0})
        self.assertEqual([s["points"] for s in final["scores"]], [4, 1])
        for field in ({"points": 100}, {"level": "advanced"}):
            self.assertEqual(self.client.patch("/api/v1/me/", field, format="json").status_code, 400)
        self.assertEqual(PlayerProfile.objects.get(pk="alice").points, 13)

    def test_advance_permissions_and_repeated_requests(self):
        view = start(self.service, plan=[CONNECT4, MEMORY, CONNECT4])
        self.assertEqual(self.action(view, status=409)["code"], "conflict")
        first = drops(self.service, view, [0, 1, 0, 1, 0, 1, 0])
        self.client.force_authenticate(SupabaseUser("bob"))
        self.assertEqual(self.action(first, status=403)["code"], "forbidden")
        self.client.force_authenticate(SupabaseUser("alice"))
        second = self.action(first)
        self.assertEqual(second["round"]["game"], "memory")
        self.assertEqual(self.action(first, status=409)["code"], "stale_revision")
        self.assertEqual(self.action(second, status=409)["code"], "conflict")
        self.assertEqual(GameRound.objects.count(), 2)
        self.assertEqual(GameSession.objects.get().round_index, 1)

    def test_suspend_resume_rejoin_and_cancel(self):
        first = self.win()
        paused = self.action(first, "suspend")
        self.assertEqual(self.action(paused, status=409)["code"], "session_not_active")
        resumed = self.action(paused, "resume")
        reopened = self.service.join("alice", GameSession.objects.get().code)
        for view in (paused, resumed, reopened):
            self.assertEqual(view["phase"], "between_rounds")
            self.assertEqual(view["round"]["result"], first["round"]["result"])
            self.assertEqual(view["scores"], first["scores"])
        playing = drops(self.service, self.action(resumed), [0])
        cancelled = self.action(playing, "cancel")
        self.assertEqual(cancelled["scores"], first["scores"])
        self.assertIsNone(cancelled["result"])
        self.assertEqual(GameRound.objects.get(index=1).status, "cancelled")
        self.assertEqual(PlayerProfile.objects.get(pk="alice").points, 3)

    def test_duplicate_terminal_move(self):
        before = drops(self.service, start(self.service), [0, 1] * 3)
        url = f"/api/v1/sessions/{before['id']}/moves/"
        body = {"action": DROP, "revision": before["revision"]}
        final = self.client.post(url, body, format="json")
        self.assertEqual(final.status_code, 200)
        for revision, code in ((before["revision"], "stale_revision"), (final.json()["revision"], "conflict")):
            body["revision"] = revision
            response = self.client.post(url, body, format="json")
            self.assertEqual(response.status_code, 409)
            self.assertEqual(response.json()["code"], code)
        self.assertEqual(PlayerProfile.objects.get(pk="alice").points, 3)

    def test_old_terminal_state_is_not_credited(self):
        view = start(self.service)
        current = GameRound.objects.get()
        current.state.update(over=True, winner=0, turn=None)
        current.save()
        self.service.get("alice", view["id"])
        with self.assertRaises(ApiError) as error:
            self.service.move("alice", view["id"], view["revision"], DROP)
        self.assertEqual(error.exception.code, ErrorCode.INVALID_MOVE)
        self.assertFalse(PlayerProfile.objects.exists())
        self.assertIsNone(GameRound.objects.get().result)

    def test_credit_failure_rolls_back_final_move(self):
        before = drops(self.service, start(self.service), [0, 1] * 3)
        state = GameRound.objects.get().state

        def fail_second(actor, points):
            if actor == "bob":
                raise RuntimeError("credit")
            credit_points(actor, points)

        with patch("api.sessions.progression.credit_points", side_effect=fail_second):
            with self.assertRaises(RuntimeError):
                self.service.move("alice", before["id"], before["revision"], DROP)
        self.assertEqual(self.service.get("bob", before["id"]), before)
        self.assertFalse(PlayerProfile.objects.exists())
        saved = GameRound.objects.get()
        self.assertEqual(saved.state, state)
        self.assertEqual(saved.status, "in_progress")
        self.assertIsNone(saved.result)
        self.assertIsNone(saved.finished_at)

    def test_advance_requires_finished_round_and_valid_next_index(self):
        view = start(self.service)
        GameSession.objects.update(phase="between_rounds")
        self.assertEqual(self.action(view, status=409)["code"], "conflict")
        GameSession.objects.update(round_index=1)
        self.assertEqual(self.action(view, status=409)["code"], "conflict")
        self.assertEqual(GameRound.objects.count(), 1)
        self.assertEqual(GameSession.objects.get().revision, view["revision"])

    def test_cancel_first_round_does_not_award_experience(self):
        view = drops(self.service, start(self.service), [0, 1])
        cancelled = self.action(view, "cancel")
        self.assertEqual([s["points"] for s in cancelled["scores"]], [0, 0])
        self.assertFalse(PlayerProfile.objects.exists())
        self.assertIsNone(GameRound.objects.get().result)

    def test_failed_advance_rolls_back_new_round(self):
        first = self.win()

        def fail_after_start(session, index):
            start_round(session, index)
            raise RuntimeError("start")

        with patch("api.sessions.lifecycle.start_round", side_effect=fail_after_start):
            with self.assertRaises(RuntimeError):
                self.service.act("alice", first["id"], first["revision"], "advance")
        self.assertEqual(GameRound.objects.count(), 1)
        self.assertEqual(self.service.get("alice", first["id"]), first)
        self.assertEqual(PlayerProfile.objects.get(pk="alice").points, 3)
