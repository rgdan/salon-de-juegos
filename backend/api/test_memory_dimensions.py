from copy import deepcopy
from itertools import product

from django.test import SimpleTestCase

from . import engines
from .errors import ApiError
from .games.memory import MemoryEngine
from .games.validation.memory import MemoryConfigSerializer


def reveal(row, column):
    return {"type": "reveal", "row": row, "column": column}


class MemoryDimensionsTests(SimpleTestCase):
    def setUp(self):
        self.engine = MemoryEngine()

    def test_all_sizes_and_coordinates(self):
        valid = 0
        for rows, columns in product(range(3, 7), repeat=2):
            with self.subTest(rows=rows, columns=columns):
                config = {"rows": rows, "columns": columns}
                serializer = MemoryConfigSerializer(data=config)
                if rows * columns % 2:
                    self.assertFalse(serializer.is_valid())
                    with self.assertRaises(ApiError):
                        self.engine.start(config)
                    continue
                valid += 1
                self.assertTrue(serializer.is_valid(), serializer.errors)
                self.assertEqual(serializer.validated_data, config)
                state = self.engine.start(config)
                self.assertEqual(set(state), {"cards", "matched", "revealed", "turn"})
                self.assertCountEqual(state["cards"], list(range(rows * columns // 2)) * 2)
                view = self.engine.project(state, config, 0)
                board = view["board"]
                self.assertEqual((board["rows"], board["columns"]), (rows, columns))
                actions = [reveal(r, c) for r in range(rows) for c in range(columns)]
                self.assertEqual(view["available_actions"], actions)
                for index, action in enumerate(actions):
                    updated = self.engine.apply(state, config, 0, action)
                    self.assertEqual(updated["revealed"], [index])
                    cell = self.engine.project(updated, config, 1)["board"]["cells"][index]
                    self.assertEqual((cell["row"], cell["column"]), divmod(index, columns))
                    self.assertEqual(cell["state"], "revealed")
                for invalid in (reveal(rows, 0), reveal(0, columns), reveal(-1, 0), reveal(0, -1)):
                    with self.assertRaises(ApiError):
                        self.engine.apply(state, config, 0, invalid)
        self.assertEqual(valid, 12)

    def test_invalid_configurations(self):
        invalid = [{}, {"rows": 4}, {"columns": 4}, {"pairs": 7},
                   {"rows": 3, "columns": 4, "pairs": 6}, {"pairs": 6, "extra": 0}]
        for value in (True, False, None, "4", 4.0, 3.5, [], {}, -1, 0, 2, 7, 8):
            invalid.extend([{"rows": value, "columns": 4}, {"rows": 4, "columns": value}])
        invalid.extend({"pairs": value} for value in ("6", 6.0, True, None))
        for config in invalid:
            with self.subTest(config=config):
                self.assertFalse(MemoryConfigSerializer(data=config).is_valid())
                with self.assertRaises(ApiError):
                    self.engine.start(config)

    def test_catalog_and_legacy_meaning(self):
        self.assertEqual(engines.current_version("memory"), "1")
        config = {"rows": 6, "columns": 6}
        state = self.engine.start(config)
        for pair in range(18):
            for index, identity in enumerate(state["cards"]):
                if identity == pair:
                    state = self.engine.apply(state, config, 0, reveal(*divmod(index, 6)))
        view = self.engine.project(state, config, 1)
        self.assertEqual(view["step"], "over")
        self.assertEqual(view["score"][0]["points"], 18)
        self.assertEqual(view["result"]["points"][0]["points"], 3)
        original = [
            ("red", "circle"), ("blue", "triangle"), ("green", "square"), ("amber", "star"),
            ("purple", "diamond"), ("teal", "cross"), ("orange", "heart"), ("pink", "hexagon"),
        ]
        symbols = [symbol for _, symbol in original] + [f"letter_{letter}" for letter in "abcdefghjk"]
        for identity, cell in zip(state["cards"], view["board"]["cells"], strict=True):
            appearance = cell["appearance"]
            self.assertEqual(appearance["symbol"], symbols[identity])
            if identity < 8:
                self.assertEqual((appearance["color"], appearance["symbol"]), original[identity])

    def test_hidden_identities_never_affect_either_projection(self):
        config = {"rows": 6, "columns": 6}
        state = self.engine.start(config)
        state["cards"] = list(range(18)) * 2
        state = self.engine.apply(state, config, 0, reveal(5, 5))
        for step in ("play", "hide_pending"):
            other = deepcopy(state)
            other["cards"][0], other["cards"][1] = other["cards"][1], other["cards"][0]
            for seat in (0, 1):
                view = self.engine.project(state, config, seat)
                self.assertEqual(view["step"], step)
                self.assertEqual(view, self.engine.project(other, config, seat))
                for cell in view["board"]["cells"]:
                    if cell["state"] == "hidden":
                        self.assertIsNone(cell["appearance"])
                        self.assertIsNone(cell["seat"])
            if step == "play":
                state = self.engine.apply(state, config, 0, reveal(5, 4))
        state = self.engine.apply(state, config, 1, {"type": "hide_pair"})
        for seat in (0, 1):
            cells = self.engine.project(state, config, seat)["board"]["cells"]
            self.assertTrue(all(cell["appearance"] is None for cell in cells))
