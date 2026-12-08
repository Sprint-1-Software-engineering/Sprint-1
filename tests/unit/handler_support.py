"""Shared helpers for handler unit tests: in-memory IO, a fixed clock and a scripted database.

Nothing here opens a socket or a SQLite file. Test doubles only.
"""
import io
import json
import sqlite3
from datetime import datetime, timezone
from unittest.mock import MagicMock, Mock

from src import server

FIXED_NOW = datetime(2030, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
TEACHER = {"id": "11111111-1111-4111-8111-111111111111", "name": "Test Teacher",
           "email": "teacher@example.test", "role": "teacher"}
STUDENT = {"id": "22222222-2222-4222-8222-222222222222", "name": "Test Student",
           "email": "student@example.test", "role": "student"}


def make_handler(body=None, headers=None, raw=None, path="/"):
    """Build a request handler without a socket. `body` is JSON-encoded; `raw` sends bytes as is."""
    handler = object.__new__(server.TutorBridgeHandler)
    payload = raw if raw is not None else (b"" if body is None else json.dumps(body).encode("utf-8"))
    handler.headers = {"Content-Length": str(len(payload))}
    handler.headers.update(headers or {})
    handler.rfile = io.BytesIO(payload)
    handler.wfile = io.BytesIO()
    handler.path = path
    handler.client_address = ("127.0.0.1", 50000)  # set by the socket server in real requests
    handler.send_response = Mock()
    handler.send_header = Mock()
    handler.end_headers = Mock()
    return handler


def sent(handler, status):
    """Assert exactly one response with `status` and return its decoded JSON body (None if empty)."""
    handler.send_response.assert_called_once_with(status)
    raw = handler.wfile.getvalue()
    return json.loads(raw) if raw else None


BEARER = {"Authorization": "Bearer synthetic-session-token"}


class ScriptedDatabase:
    """A sqlite3.Connection stand-in. `answers` maps a SQL fragment to the row `fetchone` returns.

    `user` is the account the session lookup (the auth_tokens query) resolves to; None means an
    unknown or expired token. Sessions are simulated at the database seam on purpose, so the
    tests do not depend on the name of the handler's internal session helper.
    Every executed statement is recorded in `statements` as (sql, params).
    """

    SESSION = "FROM auth_tokens"

    def __init__(self, answers=None, user=None):
        self.answers = {self.SESSION: user}
        self.answers.update(answers or {})
        self.statements = []
        self.connection = MagicMock(spec=sqlite3.Connection)
        self.connection.__enter__.return_value = self.connection
        self.connection.execute.side_effect = self._execute

    def _execute(self, sql, params=()):
        self.statements.append((" ".join(sql.split()), tuple(params)))
        cursor = Mock()
        cursor.fetchone.return_value = next(
            (row for fragment, row in self.answers.items() if fragment in sql), None)
        return cursor

    @property
    def domain_statements(self):
        """Everything except the session lookup."""
        return [entry for entry in self.statements if self.SESSION not in entry[0]]

    def ran(self, fragment):
        return [entry for entry in self.statements if fragment in entry[0]]
