import copy
import json
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from . import projections as p

EXAMPLES = Path(settings.BASE_DIR).parent / "docs" / "api" / "examples"


def load(name):
    return json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf8"))


PROJECTIONS = ["session-memory", "session-connect4", "session-between-rounds", "session-finished", "session-waiting"]


class OutputMatchesExamples(SimpleTestCase):
    def test_projection_serializer_reproduces_every_example(self):
        for name in PROJECTIONS:
            with self.subTest(example=name):
                data = load(name)
                self.assertEqual(p.SessionProjectionSerializer(data).data, data)

    def test_profile_serializer_reproduces_the_example(self):
        data = load("me")
        self.assertEqual(p.ProfileSerializer(data).data, data)

    def test_summary_list_reproduces_the_example(self):
        data = load("sessions-list")
        out = {"results": p.SessionSummarySerializer(data["results"], many=True).data}
        self.assertEqual(out, data)


class OutputIsAWhitelist(SimpleTestCase):
    def test_private_engine_state_is_dropped(self):
        data = copy.deepcopy(load("session-memory"))
        data["engine_state"] = {"deck": [3, 1, 2]}
        data["round"]["deck"] = ["blue", "green"]
        data["round"]["board"]["cells"][0]["hidden_color"] = "red"
        out = p.SessionProjectionSerializer(data).data
        self.assertNotIn("engine_state", out)
        self.assertNotIn("deck", out["round"])
        self.assertNotIn("hidden_color", out["round"]["board"]["cells"][0])

    def test_null_nested_objects_stay_null(self):
        out = p.SessionProjectionSerializer(load("session-waiting")).data
        self.assertIsNone(out["round"])
        self.assertIsNone(out["result"])
        self.assertIsNone(out["phase"])
