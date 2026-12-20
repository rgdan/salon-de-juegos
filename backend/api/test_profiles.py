from unittest import skipUnless
from uuid import uuid4

from django.db import IntegrityError, connection, transaction
from rest_framework.test import APIClient, APITestCase

from .authentication import SupabaseUser
from .models import PlayerProfile


class ProfileTests(APITestCase):
    url = "/api/v1/me/"
    initial = {"nick": None, "language": "es", "points": 0, "level": "beginner"}

    def setUp(self):
        self.user = SupabaseUser(sub=str(uuid4()))
        self.client.force_authenticate(user=self.user)

    def patch_profile(self, changes):
        return self.client.patch(self.url, changes, format="json")

    def test_first_get_creates_profile_once(self):
        for _ in range(2):
            response = self.client.get(self.url)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), self.initial)
        self.assertEqual(PlayerProfile.objects.get().pk, self.user.sub)

    def test_first_patch_persists_preferences_across_sessions(self):
        changes = {"nick": "Luna", "language": "en"}
        response = self.patch_profile(changes)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), self.initial | changes)

        other_client = APIClient()
        other_client.force_authenticate(user=SupabaseUser(sub=self.user.sub))
        self.assertEqual(other_client.get(self.url).json(), self.initial | changes)

    def test_partial_updates_preserve_omitted_fields(self):
        profile = PlayerProfile.objects.create(user_sub=self.user.sub, nick="Sol", points=12)
        expected = {"nick": "Sol", "language": "en", "points": 12, "level": "intermediate"}
        self.assertEqual(self.patch_profile({"language": "en"}).json(), expected)
        expected["nick"] = "Luna"
        self.assertEqual(self.patch_profile({"nick": "Luna"}).json(), expected)
        profile.refresh_from_db()
        self.assertEqual((profile.nick, profile.language, profile.points), ("Luna", "en", 12))

    def test_nick_length_boundaries(self):
        for nick in ("A", "a" * 30):
            with self.subTest(nick=nick):
                response = self.patch_profile({"nick": nick})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["nick"], nick)

    def test_nick_requires_a_json_string(self):
        for nick in (123, 1.5, True, ["Sol"], {"name": "Sol"}):
            with self.subTest(nick=nick):
                response = self.patch_profile({"nick": nick})
                self.assertEqual(response.status_code, 400)
                self.assertIn("nick", response.json()["errors"])
                self.assertFalse(PlayerProfile.objects.exists())

    def test_nick_length_is_checked_before_trimming(self):
        response = self.patch_profile({"nick": " " * 27 + "123"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["nick"], "123")
        for nick in (" " * 30 + "X", "X" + " " * 30, " " + "a" * 29 + " "):
            with self.subTest(nick=nick):
                response = self.patch_profile({"nick": nick, "language": "en"})
                self.assertEqual(response.status_code, 400)
                self.assertIn("nick", response.json()["errors"])
                self.assertEqual(self.client.get(self.url).json(), self.initial | {"nick": "123"})

    def test_invalid_updates_do_not_create_profile(self):
        for changes in (
            {}, {"nick": ""}, {"nick": "   "}, {"nick": "\t\n"}, {"nick": None},
            {"nick": "a" * 31}, {"language": "fr"}, {"language": ""}, {"language": None},
        ):
            with self.subTest(changes=changes):
                response = self.patch_profile(changes)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()["code"], "bad_request")
                self.assertFalse(PlayerProfile.objects.exists())

    def test_protected_fields_reject_entire_update(self):
        self.client.get(self.url)
        for field, value in (
            ("points", 100), ("level", "advanced"), ("sub", str(uuid4())), ("user_sub", str(uuid4())),
        ):
            with self.subTest(field=field):
                response = self.patch_profile({"nick": "Luna", field: value})
                self.assertEqual(response.status_code, 400)
                self.assertEqual(self.client.get(self.url).json(), self.initial)
                self.assertEqual(PlayerProfile.objects.get().pk, self.user.sub)

    def test_players_only_access_their_own_profile(self):
        self.patch_profile({"nick": "Sol", "language": "en"})
        self.client.force_authenticate(user=SupabaseUser(sub=str(uuid4())))
        self.assertEqual(self.client.get(self.url).json(), self.initial)
        self.assertEqual(self.patch_profile({"nick": "Luna"}).json(), self.initial | {"nick": "Luna"})
        self.client.force_authenticate(user=self.user)
        self.assertEqual(self.client.get(self.url).json(), self.initial | {"nick": "Sol", "language": "en"})
        self.assertEqual(PlayerProfile.objects.count(), 2)

    def test_database_rejects_duplicate_subject(self):
        PlayerProfile.objects.create(user_sub=self.user.sub)
        with self.assertRaises(IntegrityError), transaction.atomic():
            PlayerProfile.objects.create(user_sub=self.user.sub)

    @skipUnless(connection.vendor == "postgresql", "Requiere PostgreSQL")
    def test_profile_table_blocks_public_roles(self):
        table = PlayerProfile._meta.db_table
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT relrowsecurity, EXISTS (SELECT 1 FROM pg_policy WHERE polrelid = c.oid) "
                "FROM pg_class c WHERE c.oid = %s::regclass",
                [table],
            )
            self.assertEqual(cursor.fetchone(), (True, False))
            cursor.execute(
                "SELECT rolname FROM pg_roles WHERE rolname IN ('anon', 'authenticated') "
                "AND (has_table_privilege(rolname, %s, 'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER') "
                "OR has_any_column_privilege(rolname, %s, 'SELECT,INSERT,UPDATE,REFERENCES'))",
                [table, table],
            )
            self.assertEqual(cursor.fetchall(), [])
            if connection.pg_version >= 170000:
                cursor.execute(
                    "SELECT rolname FROM pg_roles WHERE rolname IN ('anon', 'authenticated') "
                    "AND has_table_privilege(rolname, %s, 'MAINTAIN')",
                    [table],
                )
                self.assertEqual(cursor.fetchall(), [])

    def test_level_boundaries(self):
        profile = PlayerProfile.objects.create(user_sub=self.user.sub)
        for points, level in (
            (0, "beginner"), (9, "beginner"), (10, "intermediate"),
            (24, "intermediate"), (25, "advanced"), (100, "advanced"),
        ):
            with self.subTest(points=points):
                profile.points = points
                profile.save(update_fields=["points"])
                self.assertEqual(self.client.get(self.url).json(), self.initial | {"points": points, "level": level})

    def test_anonymous_requests_are_rejected(self):
        self.client.force_authenticate(user=None)
        for response in (self.client.get(self.url), self.patch_profile({"nick": "Luna"})):
            self.assertEqual(response.status_code, 401)
            self.assertEqual(response["WWW-Authenticate"], "Bearer")
            self.assertEqual(response.json()["code"], "unauthenticated")
        self.assertFalse(PlayerProfile.objects.exists())
