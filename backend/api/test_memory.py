import json
from copy import deepcopy
from unittest.mock import patch

from django.test import SimpleTestCase

from . import engines
from .errors import ApiError, ErrorCode
from .games.memory import MemoryEngine


def reveal(index):
    row, column = divmod(index, 4)
    return {"type": "reveal", "row": row, "column": column}


HIDE = {"type": "hide_pair"}


class MemoryEngineTests(SimpleTestCase):
    def setUp(self):
        self.engine = MemoryEngine()
        self.config = {"pairs": 6}
        # Solo en pruebas: cada pareja ocupa dos posiciones consecutivas.
        random = self.enterContext(patch("api.games.memory.SystemRandom"))
        self.shuffle = random.return_value.shuffle
        self.shuffle.side_effect = list.sort
        self.state = self.engine.start(self.config)

    def play(self, seat, action):
        args = (self.state, self.config, seat, action)
        before = deepcopy(args)
        try:
            self.state = self.engine.apply(*args)
        finally:
            self.assertEqual(args, before)

    def reject(self, seat, action, code=ErrorCode.INVALID_MOVE):
        with self.assertRaises(ApiError) as caught:
            self.play(seat, action)
        self.assertEqual(caught.exception.code, code)

    def view(self, seat):
        return self.engine.project(self.state, self.config, seat)

    def test_registered_version(self):
        self.assertEqual(engines.current_version("memory"), "1")
        self.assertIsInstance(engines.get("memory", "1"), MemoryEngine)

    def test_board_sizes_and_pair_distribution(self):
        for pairs, rows in ((6, 3), (8, 4)):
            with self.subTest(pairs=pairs):
                config = {"pairs": pairs}
                self.shuffle.reset_mock()
                state = self.engine.start(config)
                self.shuffle.assert_called_once()
                self.assertEqual(config, {"pairs": pairs})
                self.assertCountEqual(state["cards"], list(range(pairs)) * 2)
                view = self.engine.project(state, config, 0)
                board = view["board"]
                self.assertEqual((board["rows"], board["columns"]), (rows, 4))
                self.assertIsNone(board["controls"])
                self.assertEqual(len(board["cells"]), pairs * 2)
                self.assertEqual(view["turn"], 0)
                self.assertEqual(view["available_actions"], [reveal(i) for i in range(2 * pairs)])
                self.assertIsNone(view["result"])

    def test_invalid_configuration(self):
        for pairs in (0, 7, 9, "6", 6.0, True, None):
            with self.subTest(pairs=pairs), self.assertRaises(ApiError) as caught:
                self.engine.start({"pairs": pairs})
            self.assertEqual(caught.exception.code, ErrorCode.INVALID_MOVE)

    def test_invalid_positions_and_actions(self):
        for row, column in ((-1, 0), (3, 0), (0, -1), (0, 4), (True, 0), (0, False), ("1", 0), (0, 1.5)):
            with self.subTest(row=row, column=column):
                self.reject(0, {"type": "reveal", "row": row, "column": column})
        for action in (HIDE, {"type": "drop", "column": 0}, {"type": "reveal"}, {**reveal(0), "seat": 1}):
            self.reject(0, action)

    def test_wrong_turn_and_repeated_card(self):
        self.reject(1, reveal(0), ErrorCode.NOT_YOUR_TURN)
        self.play(0, reveal(0))
        self.assertNotIn(reveal(0), self.view(0)["available_actions"])
        self.assertEqual(self.view(1)["available_actions"], [])
        self.reject(0, reveal(0))
        self.reject(0, HIDE)
        self.reject(1, reveal(1), ErrorCode.NOT_YOUR_TURN)

    def test_match_scores_once_and_keeps_turn(self):
        self.play(0, reveal(0))
        self.play(0, reveal(1))
        view = self.view(0)
        self.assertEqual(view["score"], [{"seat": 0, "points": 1}, {"seat": 1, "points": 0}])
        self.assertEqual((view["step"], view["turn"]), ("play", 0))
        self.assertEqual(view["available_actions"], [reveal(i) for i in range(2, 12)])
        for i in (0, 1):
            cell = view["board"]["cells"][i]
            self.assertEqual((cell["state"], cell["seat"]), ("matched", 0))
            self.assertEqual(cell["appearance"], {"color": "red", "symbol": "circle"})
            self.reject(0, reveal(i))

    def test_miss_requires_next_player_to_hide(self):
        self.play(0, reveal(0))
        self.play(0, reveal(2))
        for seat in (0, 1):
            view = self.view(seat)
            self.assertEqual((view["step"], view["turn"]), ("hide_pending", 1))
            self.assertEqual(view["available_actions"], [HIDE] if seat == 1 else [])
            self.assertEqual([s["points"] for s in view["score"]], [0, 0])
            for i in (0, 2):
                self.assertEqual(view["board"]["cells"][i]["state"], "revealed")
        self.reject(0, HIDE, ErrorCode.NOT_YOUR_TURN)
        self.reject(1, reveal(3))
        self.reject(1, {**HIDE, "row": 0})
        self.play(1, HIDE)
        self.assertEqual(self.view(1)["turn"], 1)
        self.assertEqual(self.view(1)["step"], "play")
        self.assertTrue(all(c["state"] == "hidden" for c in self.view(1)["board"]["cells"]))
        self.reject(1, HIDE)

    def test_hidden_order_is_indistinguishable_for_both_players(self):
        self.play(0, reveal(0))
        other = deepcopy(self.state)
        other["cards"][1:] = reversed(other["cards"][1:])
        for seat in (0, 1):
            view = self.view(seat)
            self.assertEqual(view, self.engine.project(other, self.config, seat))
            for i, cell in enumerate(view["board"]["cells"][1:], start=1):
                self.assertEqual(cell, {
                    "row": i // 4, "column": i % 4, "state": "hidden", "appearance": None, "seat": None,
                })

    def test_feedback_does_not_mutate_inputs(self):
        self.play(0, reveal(0))
        before = deepcopy((self.state, self.config))
        view = self.view(0)
        view["config"]["pairs"] = 8
        view["board"]["cells"][0]["appearance"]["symbol"] = "changed"
        self.assertEqual((self.state, self.config), before)
        self.assertEqual(self.view(0)["board"]["cells"][0]["appearance"]["symbol"], "circle")

    def test_json_restoration_preserves_next_move(self):
        for seat, action in ((0, reveal(0)), (0, reveal(2)), (1, HIDE), (1, reveal(2)), (1, reveal(3))):
            self.play(seat, action)
            restored = json.loads(json.dumps(self.state))
            self.assertEqual(restored, self.state)
            self.state = restored
        self.assertEqual(self.view(1)["score"][1]["points"], 1)
        self.shuffle.assert_called_once()

    def test_wins_draws_and_terminal_state(self):
        for pairs in (6, 8):
            for first, winner, points in ((pairs, 0, [3, 0]), (0, 1, [0, 3]), (pairs // 2, None, [1, 1])):
                with self.subTest(pairs=pairs, winner=winner):
                    self.config = {"pairs": pairs}
                    self.state = self.engine.start(self.config)
                    for pair in range(pairs):
                        i = pair * 2
                        if pair == first:
                            self.play(0, reveal(i))
                            self.play(0, reveal(i + 2))
                            self.play(1, HIDE)
                        seat = 0 if pair < first else 1
                        self.play(seat, reveal(i))
                        self.assertIsNone(self.view(seat)["result"])
                        self.play(seat, reveal(i + 1))
                    view = self.view(0)
                    self.assertEqual(view, self.view(1))
                    self.assertEqual((view["step"], view["turn"], view["available_actions"]), ("over", None, []))
                    self.assertEqual([s["points"] for s in view["score"]], [first, pairs - first])
                    self.assertEqual(view["result"], {
                        "outcome": "draw" if winner is None else "win",
                        "winner_seat": winner,
                        "points": [{"seat": s, "points": points[s]} for s in (0, 1)],
                    })
                    for key in ("color", "symbol"):
                        self.assertEqual(len({c["appearance"][key] for c in view["board"]["cells"]}), pairs)
                    self.reject(0, reveal(0))
                    self.reject(1, HIDE)
