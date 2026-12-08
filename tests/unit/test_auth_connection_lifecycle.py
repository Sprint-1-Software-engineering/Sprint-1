"""Auth must release its SQLite handle on success and early failure."""
import sqlite3
import unittest
from unittest.mock import MagicMock, patch

from src import server


class AuthConnectionLifecycleTests(unittest.TestCase):
    def setUp(self):
        if hasattr(server, "LoginAttemptLimiter"):
            limiter = patch.object(server, "LOGIN_ATTEMPT_LIMITER", server.LoginAttemptLimiter())
            limiter.start()
            self.addCleanup(limiter.stop)

    def handler(self, payload):
        handler = object.__new__(server.TutorBridgeHandler)
        handler.read_json = MagicMock(return_value=payload)
        handler.send_json = MagicMock()
        handler.client_address = ("127.0.0.1", 50000)
        return handler

    def connection(self):
        connection = MagicMock()
        connection.__enter__.return_value = connection
        connection.__exit__.return_value = False
        return connection

    def test_register_releases_connection_for_success_and_duplicate(self):
        for duplicate in (False, True):
            with self.subTest(duplicate=duplicate):
                connection = self.connection()
                if duplicate:
                    connection.execute.side_effect = sqlite3.IntegrityError("duplicate")
                handler = self.handler({"name": "Tutor", "email": "tutor@example.test",
                                        "password": "Synthetic-password-123", "role": "teacher"})
                with patch.object(server, "connect_database", return_value=connection), \
                        patch.object(server, "hash_password", return_value="synthetic-hash"):
                    handler.register_user()
                self.assertEqual(handler.send_json.call_args.args[0], 409 if duplicate else 201)
                connection.close.assert_called_once_with()
                self.assertEqual(connection.__exit__.call_args.args[0], sqlite3.IntegrityError if duplicate else None)

    def test_login_releases_connection_for_success_and_bad_credentials(self):
        for valid in (False, True):
            with self.subTest(valid=valid):
                connection = self.connection()
                connection.execute.return_value.fetchone.return_value = {
                    "id": "synthetic-user", "password_hash": "synthetic-hash",
                }
                handler = self.handler({"email": "tutor@example.test", "password": "Synthetic-password-123"})
                with patch.object(server, "connect_database", return_value=connection), \
                        patch.object(server, "verify_password", return_value=valid):
                    handler.login_user()
                self.assertEqual(handler.send_json.call_args.args[0], 200 if valid else 401)
                connection.close.assert_called_once_with()
                self.assertIsNone(connection.__exit__.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
