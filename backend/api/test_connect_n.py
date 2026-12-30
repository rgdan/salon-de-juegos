from django.test import SimpleTestCase

from .games.connect4 import Connect4Engine
from .games.validation.connect4 import Connect4ConfigSerializer


class ConnectNTests(SimpleTestCase):
    def test_config_defaults_and_bounds(self):
        for rows, columns, expected in ((6, 7, 4), (3, 3, 3), (3, 5, 4)):
            serializer = Connect4ConfigSerializer(data={"tokens": "sun_moon", "rows": rows, "columns": columns})
            self.assertTrue(serializer.is_valid(), serializer.errors)
            self.assertEqual(serializer.validated_data["to_win"], expected)
        for value in (2, 6, True, "3", 3.0, None):
            serializer = Connect4ConfigSerializer(data={"tokens": "sun_moon", "rows": 3, "columns": 5, "to_win": value})
            self.assertFalse(serializer.is_valid(), value)

    def test_longer_chain_and_legacy_rounds(self):
        engine = Connect4Engine()
        for config, target in (({"tokens": "sun_moon"}, 4), ({"tokens": "sun_moon", "rows": 3, "columns": 3}, 3), ({"tokens": "sun_moon", "to_win": 5}, 5)):
            state = engine.start(config)
            for column in range(target):
                state = engine.apply(state, config, 0, {"type": "drop", "column": column})
                self.assertEqual(state["over"], column == target - 1)
            self.assertEqual(state["winner"], 0)

    def test_vertical_and_both_diagonal_directions(self):
        engine = Connect4Engine()
        config = {"tokens": "sun_moon", "rows": 5, "columns": 5, "to_win": 3}
        for cells, column in (
            ([(4, 0), (3, 0)], 0),
            ([(4, 0), (3, 1)], 2),
            ([(4, 4), (3, 3)], 2),
        ):
            state = engine.start(config)
            for row, col in cells:
                state["grid"][row][col] = 0
                for lower in range(row + 1, 5):
                    if state["grid"][lower][col] is None:
                        state["grid"][lower][col] = 1
            if column == 2:
                state["grid"][4][2] = state["grid"][3][2] = 1
            result = engine.apply(state, config, 0, {"type": "drop", "column": column})
            self.assertTrue(result["over"])
            self.assertEqual(result["winner"], 0)
