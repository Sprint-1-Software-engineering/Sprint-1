"""Account handler unit tests with in-memory IO and mocked persistence."""
import io
import json
import sqlite3
import unittest
from unittest.mock import MagicMock, Mock, patch

from src import server


class AccountHandlerTests(unittest.TestCase):
    def setUp(self):
        if hasattr(server, "LoginAttemptLimiter"):
            limiter = patch.object(server, "LOGIN_ATTEMPT_LIMITER", server.LoginAttemptLimiter())
            limiter.start()
            self.addCleanup(limiter.stop)

    def handler(self, data):
        handler = object.__new__(server.TutorBridgeHandler)
        body = json.dumps(data).encode("utf-8")
        handler.headers = {"Content-Length": str(len(body))}
        handler.rfile = io.BytesIO(body)
        handler.wfile = io.BytesIO()
        handler.client_address = ("127.0.0.1", 50000)
        handler.send_response = Mock()
        handler.send_header = Mock()
        handler.end_headers = Mock()
        return handler

    def response(self, handler, status):
        handler.send_response.assert_called_once_with(status)
        return json.loads(handler.wfile.getvalue())

    def database(self):
        connection = MagicMock(spec=sqlite3.Connection)
        connection.__enter__.return_value = connection
        return connection

    def test_registration_rejects_invalid_input_before_persistence(self):
        valid = {
            "name": "Test Teacher", "email": "teacher@example.test",
            "password": "Example local password", "role": "teacher",
        }
        cases = [
            None, dict(valid, id="client-selected"), dict(valid, name=None),
            dict(valid, name="  "), dict(valid, email=42),
            dict(valid, email="missing-domain"), dict(valid, email="bad..name@example.test"),
            dict(valid, email="bad@-domain.test"), dict(valid, password=None),
            dict(valid, password="short"), dict(valid, role=[]), dict(valid, role="parent"),
        ]
        for data in cases:
            with self.subTest(data=data), patch.object(server, "connect_database") as connect:
                handler = self.handler(data)
                handler.register_user()
                self.assertEqual(self.response(handler, 400)["code"], "invalid_input")
                connect.assert_not_called()

    def test_registration_normalizes_identity_and_returns_public_fields(self):
        handler = self.handler({
            "name": "  Test Teacher ", "email": " Teacher@EXAMPLE.test ",
            "password": "Example local password", "role": "teacher",
        })
        connection = self.database()
        with (patch.object(server, "connect_database", return_value=connection),
              patch.object(server, "hash_password", return_value="stored-hash") as hash_password):
            handler.register_user()
        profile = self.response(handler, 201)
        self.assertEqual(profile, {
            "id": profile["id"], "name": "Test Teacher", "email": "teacher@example.test", "role": "teacher",
        })
        hash_password.assert_called_once_with("Example local password")
        _, values = connection.execute.call_args.args
        self.assertEqual(values[:5], (profile["id"], "Test Teacher", "teacher@example.test", "stored-hash", "teacher"))

    def test_duplicate_registration_reports_conflict(self):
        handler = self.handler({
            "name": "Test Teacher", "email": "teacher@example.test",
            "password": "Example local password", "role": "teacher",
        })
        connection = self.database()
        connection.execute.side_effect = sqlite3.IntegrityError
        with (patch.object(server, "connect_database", return_value=connection),
              patch.object(server, "hash_password", return_value="stored-hash")):
            handler.register_user()
        self.assertEqual(self.response(handler, 409)["code"], "conflict")

    def test_login_rejects_invalid_input_before_persistence(self):
        for data in ([], {"id": "extra"}, {"email": 42, "password": "example"}):
            with self.subTest(data=data), patch.object(server, "connect_database") as connect:
                handler = self.handler(data)
                handler.login_user()
                self.assertEqual(self.response(handler, 400)["code"], "invalid_input")
                connect.assert_not_called()

    def test_failed_login_hides_account_existence_and_never_writes_token(self):
        account = {"id": "teacher", "password_hash": "stored-hash"}
        responses = []
        for row in (None, account):
            handler = self.handler({"email": "teacher@example.test", "password": "wrong"})
            connection = self.database()
            connection.execute.return_value.fetchone.return_value = row
            with (patch.object(server, "connect_database", return_value=connection),
                  patch.object(server, "verify_password", return_value=False),
                  patch.object(server.secrets, "token_urlsafe") as issue_token):
                handler.login_user()
            responses.append(self.response(handler, 401))
            issue_token.assert_not_called()
            connection.execute.assert_called_once()
        self.assertEqual(responses[0], responses[1])
        self.assertEqual(responses[0]["code"], "unauthorized")

    def test_successful_login_reports_one_hour_opaque_session(self):
        handler = self.handler({"email": " Teacher@EXAMPLE.test ", "password": "correct"})
        connection = self.database()
        connection.execute.return_value.fetchone.return_value = {"id": "teacher", "password_hash": "stored-hash"}
        with (patch.object(server, "connect_database", return_value=connection),
              patch.object(server, "verify_password", return_value=True) as verify,
              patch.object(server.secrets, "token_urlsafe", return_value="opaque-test-token")):
            handler.login_user()
        verify.assert_called_once_with("correct", "stored-hash")
        self.assertEqual(self.response(handler, 200), {
            "accessToken": "opaque-test-token", "tokenType": "Bearer", "expiresIn": 3600,
        })
        calls = connection.execute.call_args_list
        self.assertEqual(calls[0].args[1], ("teacher@example.test",))
        self.assertEqual(calls[-1].args[1][:2], ("opaque-test-token", "teacher"))

    def test_profile_uses_session_lookup_and_rejects_missing_or_unknown_token(self):
        profile = {"id": "teacher", "name": "Test Teacher", "email": "teacher@example.test", "role": "teacher"}
        for token, account, expected in ((None, None, 401), ("unknown", None, 401), ("valid", profile, 200)):
            with self.subTest(token=token):
                handler = self.handler(None)
                if token:
                    handler.headers["Authorization"] = f"Bearer {token}"
                connection = self.database()
                connection.execute.return_value.fetchone.return_value = account
                with patch.object(server, "connect_database", return_value=connection) as connect:
                    handler.get_current_user()
                response = self.response(handler, expected)
                if expected == 200:
                    self.assertEqual(response, profile)
                else:
                    self.assertEqual(response["code"], "unauthorized")
                if token is None:
                    connect.assert_not_called()
