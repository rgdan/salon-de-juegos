from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import skipUnless
from unittest.mock import patch

from django.db import connection, connections
from django.test import TransactionTestCase

from .errors import ApiError, ErrorCode
from .models import GameRound, GameSession, SessionParticipant
from .services import get_session_service

PLAN = [
    {"game": "memory", "config": {"pairs": 8}},
    {"game": "connect4", "config": {"tokens": "sun_moon"}},
]


@skipUnless(connection.vendor == "postgresql", "Requiere bloqueo de filas de PostgreSQL")
class SessionConcurrencyTests(TransactionTestCase):
    def race(self, first, second):
        ready = Barrier(2, timeout=10)

        def run(operation):
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SET lock_timeout = '5s'")
                    cursor.execute("SELECT pg_backend_pid()")
                    pid = cursor.fetchone()[0]
                ready.wait()
                try:
                    return pid, operation()
                except ApiError as error:
                    return pid, error.code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            (pid_a, a), (pid_b, b) = pool.map(run, (first, second))
        self.assertNotEqual(pid_a, pid_b)
        return a, b

    def assert_activated_once(self):
        session = GameSession.objects.get()
        self.assertEqual((session.status, session.phase, session.revision), ("active", "playing", 1))
        self.assertCountEqual(session.participants.values_list("seat", flat=True), [0, 1])
        self.assertEqual(session.rounds.get().index, 0)

    def test_distinct_guests_compete_for_last_seat(self):
        service = get_session_service()
        code = service.create("host", PLAN)["code"]
        results = self.race(lambda: service.join("alice", code), lambda: service.join("bob", code))
        self.assertEqual(results.count(ErrorCode.ROOM_FULL), 1)
        winner = next(result for result in results if isinstance(result, dict))
        self.assertEqual(winner["viewer_seat"], 1)
        self.assert_activated_once()

    def test_same_guest_joins_twice(self):
        service = get_session_service()
        code = service.create("host", PLAN)["code"]
        first, second = self.race(lambda: service.join("alice", code), lambda: service.join("alice", code))
        self.assertEqual(first, second)
        self.assertEqual(first["viewer_seat"], 1)
        self.assert_activated_once()

    def test_simultaneous_code_collision_retries_in_losing_transaction(self):
        service = get_session_service()
        # Ambos intentan insertar antes de que alguno confirme el primer código.
        inserting = Barrier(2, timeout=10)
        original_save = GameSession.save

        def synchronized_save(session, *args, **kwargs):
            if session.code == "ABC123":
                inserting.wait()
            return original_save(session, *args, **kwargs)

        with patch("api.sessions.admission._generate_code", side_effect=["ABC123", "ABC123", "DEF456"]), \
                patch.object(GameSession, "save", synchronized_save):
            a, b = self.race(lambda: service.create("alice", PLAN), lambda: service.create("bob", PLAN))
        self.assertCountEqual([a["code"], b["code"]], ["ABC123", "DEF456"])
        self.assertEqual(GameSession.objects.get(pk=a["id"]).host_sub, "alice")
        self.assertEqual(GameSession.objects.get(pk=b["id"]).host_sub, "bob")
        self.assertEqual(SessionParticipant.objects.count(), 2)

    def test_join_competes_with_host_cancellation(self):
        service = get_session_service()
        waiting = service.create("host", PLAN)
        join, cancel = self.race(
            lambda: service.join("alice", waiting["code"]),
            lambda: service.act("host", waiting["id"], 0, "cancel"),
        )
        if join == ErrorCode.SESSION_CLOSED:
            self.assertEqual((cancel["status"], cancel["revision"]), ("cancelled", 1))
            self.assertEqual(SessionParticipant.objects.count(), 1)
            self.assertFalse(GameRound.objects.exists())
        else:
            self.assertEqual(join["status"], "active")
            self.assertEqual(cancel, ErrorCode.STALE_REVISION)
            self.assert_activated_once()
