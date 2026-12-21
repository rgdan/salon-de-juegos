from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import skipUnless

from django.db import connection, connections
from django.test import TransactionTestCase

from .errors import ApiError, ErrorCode
from .models import GameRound, GameSession, PlayerProfile
from .services import get_session_service
from .test_session_progression import CONNECT4, DROP, drops, start


@skipUnless(connection.vendor == "postgresql", "Requiere bloqueo de filas de PostgreSQL")
class ProgressionConcurrencyTests(TransactionTestCase):
    def setUp(self):
        self.service = get_session_service()

    def race(self, first, second):
        ready = Barrier(2, timeout=10)

        def run(operation):
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SET lock_timeout = '5s'")
                ready.wait()
                return operation()
            except ApiError as error:
                return error.code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            return list(pool.map(run, (first, second)))

    def test_same_winning_move(self):
        view = drops(self.service, start(self.service), [0, 1] * 3)

        def win():
            return self.service.move("alice", view["id"], view["revision"], DROP)

        results = self.race(win, win)
        self.assertEqual(results.count(ErrorCode.STALE_REVISION), 1)
        self.assertEqual(GameSession.objects.get().revision, view["revision"] + 1)
        self.assertEqual(PlayerProfile.objects.get(pk="alice").points, 3)
        self.assertEqual(GameRound.objects.get().status, "finished")

    def test_same_advance(self):
        view = start(self.service, plan=[CONNECT4] * 3)
        first = drops(self.service, view, [0, 1] * 3 + [0])

        def advance():
            return self.service.act("alice", first["id"], first["revision"], "advance")

        results = self.race(advance, advance)
        self.assertEqual(results.count(ErrorCode.STALE_REVISION), 1)
        self.assertEqual(GameSession.objects.get().round_index, 1)
        self.assertEqual(GameRound.objects.count(), 2)

    def test_shared_profiles_with_reversed_seats(self):
        PlayerProfile.objects.create(user_sub="alice", points=9)
        one = drops(self.service, start(self.service), [0, 1] * 3)
        two = drops(self.service, start(self.service, "bob", "alice"), [1, 0] * 3 + [2], ("bob", "alice"))

        def finish(view):
            return self.service.move("alice", view["id"], view["revision"], DROP)

        results = self.race(lambda: finish(one), lambda: finish(two))
        self.assertTrue(all(isinstance(result, dict) for result in results))
        self.assertEqual(PlayerProfile.objects.get(pk="alice").points, 15)
        self.assertEqual(PlayerProfile.objects.get(pk="bob").points, 0)
        self.assertEqual(GameRound.objects.filter(status="finished").count(), 2)
