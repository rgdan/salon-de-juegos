from copy import deepcopy
from random import Random
from unittest import TestCase
from unittest.mock import patch

from .games.memory import MemoryEngine
from .games.memory_auto import choose_memory_action


class MemoryAutoTests(TestCase):
    def setUp(self):
        self.engine = MemoryEngine()
        self.config = {"pairs": 6}
        self.state = self.engine.start(self.config)
        self.state["cards"] = list(range(6)) * 2

    def test_reveal_only_from_legal_positions(self):
        state = self.state
        for row, column in ((0, 0), (1, 2), (0, 1)):
            action = {"type": "reveal", "row": row, "column": column}
            state = self.engine.apply(state, self.config, 0, action)
        view = self.engine.project(state, self.config, 0)
        original = deepcopy(view)
        with patch("api.games.memory_auto.choice", side_effect=Random(36).choice) as choose:
            move = choose_memory_action(view)
        choose.assert_called_once_with(original["available_actions"])
        self.assertIn(move, original["available_actions"])
        self.engine.apply(state, self.config, 0, move)
        move.clear()
        self.assertEqual(view, original)

    def test_hide_pair_after_mismatch(self):
        state = self.state
        for column in (0, 1):
            action = {"type": "reveal", "row": 0, "column": column}
            state = self.engine.apply(state, self.config, 0, action)
        move = choose_memory_action(self.engine.project(state, self.config, 1))
        self.assertEqual(move, {"type": "hide_pair"})
        self.assertEqual(self.engine.apply(state, self.config, 1, move)["revealed"], [])

    def test_no_actions_out_of_turn_or_after_game(self):
        finished = dict(self.state, matched=[0] * 12, turn=None)
        for state in (self.state, finished):
            view = self.engine.project(state, self.config, 1)
            with self.assertRaisesRegex(ValueError, "No hay acciones legales"):
                choose_memory_action(view)

    def test_identical_views_ignore_hidden_distribution(self):
        other = dict(self.state, cards=list(reversed(self.state["cards"])))
        self.assertNotEqual(self.state["cards"], other["cards"])
        views = [self.engine.project(state, self.config, 0) for state in (self.state, other)]
        self.assertEqual(*views)
        moves = []
        for view in views:
            self.assertNotIn("cards", view)
            self.assertTrue(all(cell["appearance"] is None for cell in view["board"]["cells"]))
            with patch("api.games.memory_auto.choice", side_effect=Random(36).choice):
                moves.append(choose_memory_action(view))
        self.assertEqual(*moves)

    def test_only_actions_are_needed_for_any_board_size(self):
        for rows in range(3, 7):
            for columns in range(3, 7):
                if rows * columns % 2:
                    continue
                with self.subTest(rows=rows, columns=columns):
                    last = {"type": "reveal", "row": rows - 1, "column": columns - 1}
                    self.assertEqual(choose_memory_action({"available_actions": [last]}), last)
