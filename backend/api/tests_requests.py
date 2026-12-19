import json
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from . import serializers as s

EXAMPLES = Path(settings.BASE_DIR).parent / "docs" / "api" / "examples"


def example(name):
    return json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf8"))


class ExampleRequestsAreAccepted(SimpleTestCase):
    def test_documented_examples_validate(self):
        cases = [
            (s.ProfileUpdateSerializer, "profile-update-request"),
            (s.CreateSessionSerializer, "create-session-request"),
            (s.JoinSerializer, "join-request"),
            (s.MoveSerializer, "move-request-memory-reveal"),
            (s.MoveSerializer, "move-request-connect4-drop"),
            (s.SessionActionSerializer, "session-action-request"),
        ]
        for serializer, name in cases:
            with self.subTest(example=name):
                ser = serializer(data=example(name))
                self.assertTrue(ser.is_valid(), ser.errors)


def invalid(serializer, data):
    ser = serializer(data=data)
    return not ser.is_valid(), ser.errors


class ProfileUpdate(SimpleTestCase):
    def test_blank_or_spaces_only_nick_is_rejected(self):
        for nick in ("", "   ", "\t"):
            with self.subTest(nick=nick):
                self.assertTrue(invalid(s.ProfileUpdateSerializer, {"nick": nick})[0])

    def test_only_nick_and_language_are_editable(self):
        bad, errors = invalid(s.ProfileUpdateSerializer, {"nick": "Luna", "points": 99})
        self.assertTrue(bad)
        self.assertIn("points", errors)

    def test_empty_body_and_unknown_language_are_rejected(self):
        self.assertTrue(invalid(s.ProfileUpdateSerializer, {})[0])
        self.assertTrue(invalid(s.ProfileUpdateSerializer, {"language": "fr"})[0])

    def test_nick_is_trimmed(self):
        ser = s.ProfileUpdateSerializer(data={"nick": "  Luna  "})
        self.assertTrue(ser.is_valid())
        self.assertEqual(ser.validated_data["nick"], "Luna")


class CreateSession(SimpleTestCase):
    def rounds(self, *items):
        return {"rounds": list(items)}

    MEMORY = {"game": "memory", "config": {"pairs": 6}}
    C4 = {"game": "connect4", "config": {"tokens": "sun_moon"}}

    def test_fewer_than_two_rounds_is_rejected(self):
        self.assertTrue(invalid(s.CreateSessionSerializer, self.rounds(self.MEMORY))[0])
        self.assertTrue(invalid(s.CreateSessionSerializer, self.rounds())[0])

    def test_two_rounds_of_the_same_or_different_game_are_accepted(self):
        for data in (self.rounds(self.MEMORY, self.MEMORY), self.rounds(self.MEMORY, self.C4)):
            self.assertTrue(s.CreateSessionSerializer(data=data).is_valid())

    def test_options_outside_the_game_are_rejected(self):
        bad_configs = [
            {"game": "memory", "config": {"pairs": 7}},
            {"game": "memory", "config": {"pairs": "6"}},
            {"game": "memory", "config": {}},
            {"game": "memory", "config": {"tokens": "sun_moon"}},
            {"game": "connect4", "config": {"tokens": "emoji"}},
            {"game": "connect4", "config": {"pairs": 6}},
            {"game": "chess", "config": {}},
        ]
        for bad in bad_configs:
            with self.subTest(round=bad):
                self.assertTrue(invalid(s.CreateSessionSerializer, self.rounds(self.MEMORY, bad))[0])

    def test_eight_pairs_are_allowed(self):
        data = self.rounds({"game": "memory", "config": {"pairs": 8}}, self.C4)
        self.assertTrue(s.CreateSessionSerializer(data=data).is_valid())


class Join(SimpleTestCase):
    def test_code_is_trimmed_and_uppercased(self):
        ser = s.JoinSerializer(data={"code": "  k7m2q9 "})
        self.assertTrue(ser.is_valid())
        self.assertEqual(ser.validated_data["code"], "K7M2Q9")

    def test_missing_blank_or_extra_fields_are_rejected(self):
        for data in ({}, {"code": ""}, {"code": "   "}, {"code": "K7M2Q9", "session": "x"}):
            with self.subTest(data=data):
                self.assertTrue(invalid(s.JoinSerializer, data)[0])


class Move(SimpleTestCase):
    def move(self, **action):
        return {"revision": 7, "action": action}

    def test_valid_actions(self):
        for action in ({"type": "reveal", "row": 0, "column": 1}, {"type": "hide_pair"}, {"type": "drop", "column": 2}):
            with self.subTest(action=action):
                self.assertTrue(s.MoveSerializer(data=self.move(**action)).is_valid())

    def test_drop_cannot_choose_the_row(self):
        bad, errors = invalid(s.MoveSerializer, self.move(type="drop", column=2, row=0))
        self.assertTrue(bad)
        self.assertIn("row", errors["action"])

    def test_missing_coordinates_and_negative_values_are_rejected(self):
        for action in (
            {"type": "reveal", "row": 0},
            {"type": "drop"},
            {"type": "drop", "column": -1},
            {"type": "hide_pair", "column": 0},
            {"type": "jump", "column": 0},
        ):
            with self.subTest(action=action):
                self.assertTrue(invalid(s.MoveSerializer, self.move(**action))[0])

    def test_revision_is_required_and_non_negative(self):
        action = {"type": "drop", "column": 2}
        self.assertTrue(invalid(s.MoveSerializer, {"action": action})[0])
        self.assertTrue(invalid(s.MoveSerializer, {"revision": -1, "action": action})[0])
        self.assertTrue(invalid(s.MoveSerializer, {"revision": "7x", "action": action})[0])


class SessionAction(SimpleTestCase):
    def test_all_lifecycle_actions_are_accepted(self):
        for kind in ("suspend", "resume", "cancel", "advance"):
            self.assertTrue(s.SessionActionSerializer(data={"revision": 1, "type": kind}).is_valid())

    def test_unknown_type_and_missing_revision_are_rejected(self):
        self.assertTrue(invalid(s.SessionActionSerializer, {"revision": 1, "type": "pause"})[0])
        self.assertTrue(invalid(s.SessionActionSerializer, {"type": "cancel"})[0])
