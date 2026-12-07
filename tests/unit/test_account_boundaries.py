"""Boundary tests for account input (SRS BR-02, AC-01.1 to AC-01.3, OpenAPI RegisterRequest).

Expected limits come from the SRS and OpenAPI: name 1-100 non-blank characters after trimming,
email at most 254 characters, password 12-128 characters, role teacher or student. The 64-character
local-part and 63-character domain-label limits are the usual email rules (RFC 5321) that the
current implementation enforces; the SRS only says "valid email format".
These tests use mocked persistence and no HTTP or SQLite.
"""
import unittest
from unittest.mock import patch

from src import server

from .handler_support import ScriptedDatabase, make_handler, sent

VALID = {"name": "Test Teacher", "email": "teacher@example.test",
         "password": "Example local password", "role": "teacher"}


class RegistrationBoundaryTests(unittest.TestCase):
    def register(self, **change):
        data = dict(VALID, **change)
        handler = make_handler(data)
        database = ScriptedDatabase()
        with (patch.object(server, "connect_database", return_value=database.connection) as connect,
              patch.object(server, "hash_password", return_value="stored-hash")):
            handler.register_user()
        return handler, database, connect

    def accepted(self, **change):
        handler, database, _ = self.register(**change)
        profile = sent(handler, 201)
        self.assertEqual(len(database.ran("INSERT INTO users")), 1)
        return profile

    def rejected(self, **change):
        handler, database, connect = self.register(**change)
        self.assertEqual(sent(handler, 400)["code"], "invalid_input")
        connect.assert_not_called()  # AC-01.3: invalid input creates no account

    def test_name_length_is_counted_after_trimming(self):
        self.assertEqual(self.accepted(name="a")["name"], "a")
        self.assertEqual(self.accepted(name="a" * 100)["name"], "a" * 100)
        self.assertEqual(self.accepted(name="  " + "a" * 100 + "\t\n")["name"], "a" * 100)
        self.rejected(name="a" * 101)

    def test_blank_or_non_text_names_are_rejected(self):
        for name in ("", " ", "\t\n ", None, 5, True, ["a"], {"a": 1}):
            with self.subTest(name=name):
                self.rejected(name=name)

    def test_email_total_length_limit_is_254_characters(self):
        # Valid parts only (64-character local part, labels of at most 63), so only the total length decides.
        base = "a" * 64 + "@" + "b" * 63 + "." + "c" * 63 + "."
        email_254 = base + "d" * (254 - len(base))
        email_255 = base + "d" * (255 - len(base))
        self.assertEqual((len(email_254), len(email_255)), (254, 255))
        self.assertEqual(self.accepted(email=email_254)["email"], email_254)
        self.rejected(email=email_255)

    def test_email_local_part_and_domain_label_limits(self):
        self.accepted(email="a" * 64 + "@example.test")
        self.rejected(email="a" * 65 + "@example.test")
        self.accepted(email="user@" + "b" * 63 + ".test")
        self.rejected(email="user@" + "b" * 64 + ".test")

    def test_email_is_trimmed_and_lowercased_before_it_is_stored(self):
        self.assertEqual(self.accepted(email="  Teacher.One+Tag@EXAMPLE.Test \n")["email"],
                         "teacher.one+tag@example.test")

    def test_malformed_emails_are_rejected(self):
        for email in ("", "plain", "@example.test", "user@", "user@example", "user@@example.test",
                      "a@b@example.test", ".user@example.test", "user.@example.test", "us..er@example.test",
                      "user@-example.test", "user@example-.test", "user@example..test", "user@.example.test",
                      "user@example.test.", "us er@example.test", "user@exa mple.test", "üser@example.test",
                      "user@exämple.test", "user@example.test\u0000", None, 42, [], {}):
            with self.subTest(email=email):
                self.rejected(email=email)

    def test_password_limits_are_counted_in_characters(self):
        self.accepted(password="x" * 12)
        self.accepted(password="x" * 128)
        self.accepted(password="ğ" * 12)          # 24 bytes in UTF-8, but 12 characters
        self.accepted(password="ğ" * 128)
        self.rejected(password="x" * 11)
        self.rejected(password="x" * 129)
        self.rejected(password="ğ" * 129)

    def test_non_text_passwords_are_rejected(self):
        for password in (None, 123456789012, True, ["x" * 12], {"p": "x" * 12}):
            with self.subTest(password=password):
                self.rejected(password=password)

    def test_roles_are_exactly_teacher_or_student(self):
        self.assertEqual(self.accepted(role="student")["role"], "student")
        self.assertEqual(self.accepted(role="teacher")["role"], "teacher")
        for role in ("Teacher", "STUDENT", " student", "student ", "admin", "parent", "", None, 1, ["student"]):
            with self.subTest(role=role):
                self.rejected(role=role)

    def test_required_fields_cannot_be_omitted(self):
        for field in VALID:
            with self.subTest(field=field):
                data = dict(VALID)
                del data[field]
                handler = make_handler(data)
                with patch.object(server, "connect_database") as connect:
                    handler.register_user()
                self.assertEqual(sent(handler, 400)["code"], "invalid_input")
                connect.assert_not_called()

    def test_the_stored_record_never_contains_the_plaintext_password(self):
        _, database, _ = self.register()
        (sql, params), = database.ran("INSERT INTO users")
        self.assertNotIn(VALID["password"], params)
        self.assertIn("stored-hash", params)

    def test_the_response_has_exactly_the_public_fields(self):
        self.assertEqual(set(self.accepted()), {"id", "name", "email", "role"})


class LoginBoundaryTests(unittest.TestCase):
    def setUp(self):
        # Once login-attempt limiting (#93) exists, its process-wide counters must not leak between tests.
        if hasattr(server, "LoginAttemptLimiter"):
            patcher = patch.object(server, "LOGIN_ATTEMPT_LIMITER", server.LoginAttemptLimiter())
            patcher.start()
            self.addCleanup(patcher.stop)

    def login(self, data, row=None, password_ok=False):
        handler = make_handler(data)
        database = ScriptedDatabase({"FROM users": row})
        with (patch.object(server, "connect_database", return_value=database.connection) as connect,
              patch.object(server, "verify_password", return_value=password_ok)):
            handler.login_user()
        return handler, database, connect

    def test_non_text_credentials_are_400_without_a_lookup(self):
        for data in ({"email": None, "password": "x"}, {"email": "a@example.test", "password": None},
                     {"email": 1, "password": "x"}, {"email": "a@example.test"}, {"password": "x"}, {}):
            with self.subTest(data=data):
                handler, _, connect = self.login(data)
                self.assertEqual(sent(handler, 400)["code"], "invalid_input")
                connect.assert_not_called()

    def test_the_email_is_trimmed_and_lowercased_for_the_lookup(self):
        handler, database, _ = self.login({"email": "  Teacher@EXAMPLE.test ", "password": "x"})
        sent(handler, 401)
        self.assertEqual(database.statements[0][1], ("teacher@example.test",))

    def test_unknown_account_and_wrong_password_look_identical(self):
        unknown, _, _ = self.login({"email": "a@example.test", "password": "x"}, row=None)
        wrong, _, _ = self.login({"email": "a@example.test", "password": "x"},
                                 row={"id": "u", "password_hash": "h"}, password_ok=False)
        self.assertEqual(sent(unknown, 401), sent(wrong, 401))

    def test_a_wrong_password_neither_issues_a_token_nor_clears_the_sessions(self):
        handler, database, _ = self.login({"email": "a@example.test", "password": "x"},
                                          row={"id": "u", "password_hash": "h"})
        sent(handler, 401)
        self.assertEqual(database.ran("DELETE"), [])
        self.assertEqual(database.ran("INSERT"), [])

    def test_a_successful_login_replaces_the_users_sessions_with_one_one_hour_token(self):
        fixed = server.datetime(2030, 1, 1, 12, 0, 0, tzinfo=server.timezone.utc)
        handler = make_handler({"email": "a@example.test", "password": "x"})
        database = ScriptedDatabase({"FROM users": {"id": "u", "password_hash": "h"}})
        with (patch.object(server, "connect_database", return_value=database.connection),
              patch.object(server, "verify_password", return_value=True),
              patch.object(server, "utc_now", return_value=fixed),
              patch.object(server.secrets, "token_urlsafe", return_value="opaque")):
            handler.login_user()
        self.assertEqual(sent(handler, 200), {"accessToken": "opaque", "tokenType": "Bearer", "expiresIn": 3600})
        (delete_sql, delete_params), = database.ran("DELETE FROM auth_tokens")
        self.assertIn("user_id = ?", delete_sql)  # one active session per user
        self.assertEqual(delete_params, ("u", fixed.isoformat()))
        (_, insert_params), = database.ran("INSERT INTO auth_tokens")
        self.assertEqual(insert_params, ("opaque", "u", "2030-01-01T13:00:00+00:00"))
        self.assertLess(database.statements.index((delete_sql, delete_params)),
                        database.statements.index(database.ran("INSERT INTO auth_tokens")[0]))


if __name__ == "__main__":
    unittest.main()
