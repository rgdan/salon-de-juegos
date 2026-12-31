from unittest.mock import patch

from rest_framework.test import APITestCase

from .authentication import SupabaseUser
from .models import GameRound, GameSession, PlayerProfile


def memory(**config):
    return {"game": "memory", "config": config}


class MemoryDimensionSessionTests(APITestCase):
    def setUp(self):
        self.host = SupabaseUser("host")
        self.guest = SupabaseUser("guest")
        self.client.force_authenticate(self.host)
        shuffle = patch("api.games.memory.SystemRandom.shuffle", return_value=None)
        self.shuffle = shuffle.start()
        self.addCleanup(shuffle.stop)

    def post(self, url, data, status=200):
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, status, response.data)
        return response.json()

    def start(self, plan):
        waiting = self.post("/api/v1/sessions/", {"rounds": plan}, 201)
        self.url = f"/api/v1/sessions/{waiting['id']}/"
        self.client.force_authenticate(self.guest)
        view = self.post("/api/v1/sessions/join/", {"code": waiting["code"]})
        self.client.force_authenticate(self.host)
        return view

    def act(self, view, kind):
        return self.post(self.url + "actions/", {"revision": view["revision"], "type": kind})

    def reveal(self, view, row, column):
        return self.post(self.url + "moves/", {
            "revision": view["revision"], "action": {"type": "reveal", "row": row, "column": column},
        })

    def test_invalid_requests_do_not_create_sessions(self):
        for config in ({"rows": 5, "columns": 3}, {"columns": 6}, {"rows": "4", "columns": 4},
                       {"rows": 6, "columns": 6, "pairs": 8}, {"rows": 7, "columns": 4}):
            body = {"rounds": [memory(**config), memory(pairs=6)]}
            self.assertEqual(self.post("/api/v1/sessions/", body, 400)["code"], "bad_request")
        self.assertFalse(GameSession.objects.exists())

    def test_resume_preserves_rectangle_and_pending_cards(self):
        view = self.start([memory(rows=5, columns=6), memory(pairs=8)])
        view = self.reveal(view, 4, 5)
        for step, positions in (("play", [29]), ("hide_pending", [29, 28])):
            saved = GameRound.objects.get().state
            self.assertEqual(saved["revealed"], positions)
            self.assertEqual(view["round"]["step"], step)
            paused = self.act(view, "suspend")
            self.assertEqual(paused["round"]["available_actions"], [])
            resumed = self.act(paused, "resume")
            self.assertEqual(resumed["round"], view["round"])
            self.assertEqual(GameRound.objects.get().state, saved)
            self.client.force_authenticate(self.guest)
            board = self.client.get(self.url).json()["round"]["board"]
            self.assertEqual(board, view["round"]["board"])
            self.assertEqual((board["rows"], board["columns"]), (5, 6))
            for i, cell in enumerate(board["cells"]):
                self.assertEqual((cell["row"], cell["column"]), divmod(i, 6))
                self.assertEqual(cell["appearance"] is not None, i in positions)
            self.client.force_authenticate(self.host)
            if step == "play":
                view = self.reveal(resumed, 4, 4)
        self.shuffle.assert_called_once()

    def test_legacy_plan_and_saved_v1_round(self):
        plan = [memory(pairs=6), memory(pairs=8)]
        view = self.start(plan)
        self.assertEqual(GameSession.objects.get().plan, plan)
        for index, rows in enumerate((3, 4)):
            saved = GameRound.objects.get(index=index)
            self.assertEqual(saved.engine_version, "1")
            self.assertEqual(saved.config, plan[index]["config"])
            self.assertEqual(view["round"]["config"], saved.config)
            board = view["round"]["board"]
            self.assertEqual((board["rows"], board["columns"]), (rows, 4))
            view = self.reveal(view, rows - 1, 3)
            self.assertEqual(self.act(self.act(view, "suspend"), "resume")["round"], view["round"])
            if index == 0:
                view = self.client.get(self.url).json()
                for position in (5, 0, 6, 1, 7, 2, 8, 3, 9, 4, 10):
                    view = self.reveal(view, *divmod(position, 4))
                view = self.act(view, "advance")

    def test_multiple_sizes_then_connect_n_and_experience(self):
        connect = {"game": "connect4", "config": {"tokens": "sun_moon", "rows": 3, "columns": 5, "to_win": 3}}
        view = self.start([memory(rows=4, columns=3), memory(rows=6, columns=6), connect])
        for index, (rows, columns) in enumerate(((4, 3), (6, 6))):
            self.assertEqual(view["round"]["config"], {"rows": rows, "columns": columns})
            pairs = rows * columns // 2
            for pair in range(pairs):
                view = self.reveal(view, *divmod(pair, columns))
                view = self.reveal(view, *divmod(pair + pairs, columns))
            self.assertEqual(view["phase"], "between_rounds")
            self.assertEqual(view["round"]["score"][0]["points"], pairs)
            self.assertEqual(view["scores"][0]["points"], 3 * (index + 1))
            self.assertEqual(PlayerProfile.objects.get(pk="host").points, 3 * (index + 1))
            view = self.act(view, "advance")
        self.assertEqual(view["round"]["config"], connect["config"])
        for column in (0, 1, 0, 1, 0):
            self.client.force_authenticate(self.host if column == 0 else self.guest)
            view = self.post(self.url + "moves/", {
                "revision": view["revision"], "action": {"type": "drop", "column": column},
            })
        self.assertEqual(view["status"], "finished")
        self.assertEqual([entry["points"] for entry in view["scores"]], [9, 0])
        self.assertEqual(PlayerProfile.objects.get(pk="host").points, 9)
        self.assertEqual(PlayerProfile.objects.get(pk="guest").points, 0)
