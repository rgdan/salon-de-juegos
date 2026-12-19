"""Pruebas del contrato: el YAML es valido y los ejemplos JSON lo cumplen.

Los ejemplos son la fuente de datos de prueba para Next.js. Cada uno se valida
contra el esquema de la ruta que lo referencia, asi no pueden desfasarse.
"""

import json
from pathlib import Path

import yaml
from django.conf import settings
from django.test import SimpleTestCase
from jsonschema import Draft202012Validator
from openapi_spec_validator import validate

from .errors import ErrorCode

DOCS = Path(settings.BASE_DIR).parent / "docs" / "api"
SPEC = yaml.safe_load((DOCS / "openapi.yaml").read_text(encoding="utf8"))
METHODS = ("get", "post", "patch", "put", "delete")


def _operations():
    for path, item in SPEC["paths"].items():
        for method in METHODS:
            if method in item:
                yield path, method, item[method]


def _media():
    """(descripcion, esquema, {nombre: ruta de archivo}) de cada cuerpo con ejemplos."""
    for path, method, op in _operations():
        bodies = []
        if "requestBody" in op:
            bodies.append(("request", op["requestBody"]["content"]))
        for status, resp in op["responses"].items():
            if "content" in resp:
                bodies.append((status, resp["content"]))
        for where, content in bodies:
            for media in content.values():
                files = {
                    name: DOCS / ex["externalValue"]
                    for name, ex in media.get("examples", {}).items()
                    if "externalValue" in ex
                }
                if files:
                    yield f"{method.upper()} {path} {where}", media["schema"], files


def _validator(schema):
    # Se cuelga `components` en la raiz para que los `$ref: '#/components/...'` resuelvan.
    return Draft202012Validator({**schema, "components": SPEC["components"]})


class SpecTests(SimpleTestCase):
    def test_spec_is_valid_openapi(self):
        validate(SPEC)

    def test_error_codes_match_python_catalog(self):
        yaml_codes = set(SPEC["components"]["schemas"]["ErrorCode"]["enum"])
        self.assertEqual(yaml_codes, {c.value for c in ErrorCode})

    def test_every_operation_requires_identity_and_documents_401(self):
        self.assertEqual(SPEC["security"], [{"bearerAuth": []}])
        for path, method, op in _operations():
            with self.subTest(op=f"{method} {path}"):
                self.assertIn("401", op["responses"])
                self.assertNotIn("security", op)

    def test_routes_cover_the_agreed_surface(self):
        found = {(m.upper(), p) for p, m, _ in _operations()}
        expected = {
            ("GET", "/me/"), ("PATCH", "/me/"),
            ("GET", "/sessions/"), ("POST", "/sessions/"),
            ("POST", "/sessions/join/"), ("GET", "/sessions/{id}/"),
            ("POST", "/sessions/{id}/moves/"), ("POST", "/sessions/{id}/actions/"),
        }
        self.assertEqual(found, expected)

    def test_agreed_status_codes_are_documented(self):
        statuses = {s for _, _, op in _operations() for s in op["responses"]}
        self.assertTrue({"400", "401", "403", "409", "422"} <= statuses)

    def test_join_distinguishes_invalid_code_full_room_and_closed(self):
        responses = SPEC["paths"]["/sessions/join/"]["post"]["responses"]
        names = {
            Path(ex["externalValue"]).stem
            for status in ("404", "409")
            for ex in responses[status]["content"]["application/json"]["examples"].values()
        }
        self.assertEqual(names, {"error-invalid-code", "error-room-full", "error-session-closed"})


class ExampleTests(SimpleTestCase):
    def test_every_linked_example_exists_and_matches_its_schema(self):
        checked = 0
        for where, schema, files in _media():
            validator = _validator(schema)
            for name, file in files.items():
                with self.subTest(where=where, example=name):
                    self.assertTrue(file.is_file(), f"falta {file}")
                    data = json.loads(file.read_text(encoding="utf8"))
                    errors = [e.message for e in validator.iter_errors(data)]
                    self.assertEqual(errors, [])
                    checked += 1
        self.assertGreater(checked, 10)

    def test_no_example_file_is_orphaned(self):
        linked = {f.name for _, _, files in _media() for f in files.values()}
        present = {p.name for p in (DOCS / "examples").glob("*.json")}
        self.assertEqual(present - linked, set())

    def _sessions(self):
        for path in sorted((DOCS / "examples").glob("session-*.json")):
            if path.stem.endswith("-request"):
                continue
            yield path.name, json.loads(path.read_text(encoding="utf8"))

    def test_hidden_cells_never_leak_appearance(self):
        for name, session in self._sessions():
            round_ = session["round"]
            if round_ is None:
                continue
            for cell in round_["board"]["cells"]:
                with self.subTest(example=name, cell=(cell["row"], cell["column"])):
                    if cell["state"] in ("hidden", "empty"):
                        self.assertIsNone(cell["appearance"])
                        self.assertIsNone(cell["seat"])

    def test_session_payload_has_no_private_engine_state(self):
        forbidden = {"deck", "order", "layout", "engine_state", "state", "secret"}
        for name, session in self._sessions():
            with self.subTest(example=name):
                self.assertEqual(forbidden & set(session), set())
                if session["round"]:
                    self.assertEqual(forbidden & set(session["round"]), set())

    def test_board_is_complete_and_zero_based(self):
        for name, session in self._sessions():
            round_ = session["round"]
            if round_ is None:
                continue
            board = round_["board"]
            coords = {(c["row"], c["column"]) for c in board["cells"]}
            with self.subTest(example=name):
                self.assertEqual(len(board["cells"]), board["rows"] * board["columns"])
                self.assertEqual(
                    coords,
                    {(r, c) for r in range(board["rows"]) for c in range(board["columns"])},
                )

    def test_actions_are_only_offered_to_the_player_whose_turn_it_is(self):
        for name, session in self._sessions():
            round_ = session["round"]
            if round_ is None:
                continue
            with self.subTest(example=name):
                if round_["turn"] != session["viewer_seat"]:
                    self.assertEqual(round_["available_actions"], [])
                for control in round_["board"]["controls"] or []:
                    if round_["turn"] != session["viewer_seat"]:
                        self.assertFalse(control["enabled"])

    def test_revision_and_ids_are_present_everywhere(self):
        for name, session in self._sessions():
            with self.subTest(example=name):
                self.assertIsInstance(session["revision"], int)
                self.assertTrue(session["id"])
                self.assertEqual(len(session["scores"]), 2)

    def test_code_is_only_visible_while_waiting(self):
        for name, session in self._sessions():
            with self.subTest(example=name):
                if session["status"] != "waiting":
                    self.assertIsNone(session["code"])
