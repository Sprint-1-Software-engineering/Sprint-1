"""Invitation decisions without a listening server or SQLite database."""
import hashlib
import sqlite3
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

from src import server

NOW = datetime(2030, 1, 1, 12, tzinfo=timezone.utc)
TEACHER = {"id": "teacher-id", "name": "Tutor", "email": "tutor@example.test", "role": "teacher"}
STUDENT = {"id": "student-id", "name": "Learner", "email": "student@example.test", "role": "student"}
CODE = "synthetic-invitation-code-12345678"


class InvitationDecisionTests(unittest.TestCase):
    def setUp(self):
        clock = patch.object(server, "utc_now", return_value=NOW)
        clock.start()
        self.addCleanup(clock.stop)

    def database(self, row=None, rows=()):
        connection = MagicMock(spec=sqlite3.Connection)
        connection.__enter__.return_value = connection
        connection.__exit__.return_value = False
        connection.execute.return_value.fetchone.return_value = row
        connection.execute.return_value.fetchall.return_value = rows
        return connection

    def invoke(self, method, payload, user, domain=None, *args):
        handler = object.__new__(server.TutorBridgeHandler)
        handler.headers = {"Authorization": "Bearer synthetic-session"}
        handler.read_json = MagicMock(return_value=payload)
        handler.send_json = MagicMock()
        auth = self.database(user)
        databases = [auth] + ([domain] if domain is not None else [])
        with patch.object(server, "connect_database", side_effect=databases) as connect:
            getattr(handler, method)(*args)
        handler.send_json.assert_called_once()
        return handler.send_json.call_args.args, connect.call_count

    def invitation(self, **changes):
        row = {"id": "invitation-id", "teacher_id": TEACHER["id"],
               "student_email": STUDENT["email"], "consumed_at": None,
               "expires_at": (NOW + timedelta(days=7)).isoformat()}
        row.update(changes)
        return row

    def mutations(self, database):
        return [call.args for call in database.execute.call_args_list
                if call.args[0].lstrip().startswith(("INSERT", "UPDATE"))]

    def test_create_uses_session_owner_normalizes_email_and_hashes_code(self):
        domain = self.database()
        with patch.object(server.secrets, "token_urlsafe", return_value=CODE):
            (status, body), calls = self.invoke("create_invitation", {"studentEmail": " STUDENT@EXAMPLE.TEST "}, TEACHER, domain)
        self.assertEqual(status, 201)
        self.assertEqual(calls, 2)
        self.assertEqual(set(body), {"id", "teacherId", "studentEmail", "code", "expiresAt"})
        self.assertEqual(body["teacherId"], TEACHER["id"])
        self.assertEqual(body["studentEmail"], STUDENT["email"])
        self.assertEqual(body["code"], CODE)
        self.assertEqual(body["expiresAt"], (NOW + timedelta(days=7)).isoformat())
        stored = self.mutations(domain)[0][1]
        self.assertNotIn(CODE, stored)
        self.assertIn(hashlib.sha256(CODE.encode()).hexdigest(), stored)
        domain.execute.assert_any_call("BEGIN IMMEDIATE")
        domain.close.assert_called_once()

    def test_create_rejects_untrusted_identity_and_invalid_email_before_domain_access(self):
        for payload in (None, [], {}, {"studentEmail": None}, {"studentEmail": "bad@"},
                        {"studentEmail": STUDENT["email"], "teacherId": "someone-else"}):
            with self.subTest(payload=payload):
                (status, body), calls = self.invoke("create_invitation", payload, TEACHER)
                self.assertEqual((status, body["code"], calls), (400, "invalid_input", 1))

    def test_create_rejects_existing_connection_without_writing(self):
        domain = self.database({"connected": 1})
        (status, body), _ = self.invoke("create_invitation", {"studentEmail": STUDENT["email"]}, TEACHER, domain)
        self.assertEqual((status, body["code"]), (409, "conflict"))
        self.assertEqual(self.mutations(domain), [])

    def test_unknown_session_and_wrong_roles_never_reach_domain_writes(self):
        for method, user, status in (("create_invitation", None, 401), ("create_invitation", STUDENT, 403),
                                     ("accept_invitation", None, 401), ("accept_invitation", TEACHER, 403)):
            with self.subTest(method=method, user=user):
                (actual, _), calls = self.invoke(method, {"code": CODE}, user)
                self.assertEqual((actual, calls), (status, 1))

    def test_accept_returns_relationship_and_consumes_code_in_one_transaction(self):
        domain = self.database(self.invitation())
        (status, body), _ = self.invoke("accept_invitation", {"code": CODE}, STUDENT, domain)
        self.assertEqual((status, body), (201, {"teacherId": TEACHER["id"], "studentId": STUDENT["id"]}))
        self.assertEqual(domain.execute.call_args_list[0].args, ("BEGIN IMMEDIATE",))
        changes = self.mutations(domain)
        self.assertEqual(len(changes), 2)
        self.assertIn("INSERT INTO relationships", changes[0][0])
        self.assertEqual(changes[0][1], (TEACHER["id"], STUDENT["id"]))
        self.assertIn("UPDATE invitations", changes[1][0])
        self.assertEqual(changes[1][1], (NOW.isoformat(), "invitation-id"))
        domain.close.assert_called_once()

    def test_accept_rejects_code_shapes_before_domain_access(self):
        for payload in (None, [], {}, {"code": None}, {"code": "x" * 15}, {"code": "x" * 129},
                        {"code": CODE, "studentId": "someone-else"}):
            with self.subTest(payload=payload):
                (status, body), calls = self.invoke("accept_invitation", payload, STUDENT)
                self.assertEqual((status, body["code"], calls), (400, "invalid_input", 1))

    def test_accept_boundary_lengths_are_valid(self):
        for length in (16, 128):
            with self.subTest(length=length):
                domain = self.database(self.invitation())
                (status, _), _ = self.invoke("accept_invitation", {"code": "x" * length}, STUDENT, domain)
                self.assertEqual(status, 201)

    def test_accept_rejects_missing_wrong_email_consumed_and_expired_without_mutation(self):
        cases = ((None, 404), (self.invitation(student_email="other@example.test"), 403),
                 (self.invitation(consumed_at=NOW.isoformat()), 409),
                 (self.invitation(expires_at=NOW.isoformat()), 409),
                 (self.invitation(expires_at=(NOW - timedelta(microseconds=1)).isoformat()), 409))
        for invitation, expected in cases:
            with self.subTest(invitation=invitation):
                domain = self.database(invitation)
                (status, _), _ = self.invoke("accept_invitation", {"code": CODE}, STUDENT, domain)
                self.assertEqual(status, expected)
                self.assertEqual(self.mutations(domain), [])

    def test_accept_is_valid_one_microsecond_before_expiry(self):
        domain = self.database(self.invitation(expires_at=(NOW + timedelta(microseconds=1)).isoformat()))
        (status, _), _ = self.invoke("accept_invitation", {"code": CODE}, STUDENT, domain)
        self.assertEqual(status, 201)

    def test_duplicate_relationship_does_not_consume_invitation(self):
        domain = self.database(self.invitation())
        cursor = domain.execute.return_value
        def execute(sql, params=()):
            if "INSERT INTO relationships" in sql:
                raise sqlite3.IntegrityError("duplicate relationship")
            return cursor
        domain.execute.side_effect = execute
        (status, body), _ = self.invoke("accept_invitation", {"code": CODE}, STUDENT, domain)
        self.assertEqual((status, body["code"]), (409, "conflict"))
        self.assertFalse(any("UPDATE invitations" in call.args[0] for call in domain.execute.call_args_list))

    def test_connection_list_returns_public_records_for_the_matching_role(self):
        for role, user, row in (("teacher", TEACHER, STUDENT), ("student", STUDENT, TEACHER)):
            with self.subTest(role=role):
                domain = self.database(rows=[row])
                (status, body), _ = self.invoke("list_connections", None, user, domain, role)
                self.assertEqual((status, body), (200, {"items": [row]}))
                self.assertEqual(domain.execute.call_args.args[1], (user["id"],))
                domain.close.assert_called_once()

    def test_connection_list_handles_empty_results_and_forbids_other_role(self):
        (status, body), _ = self.invoke("list_connections", None, TEACHER, self.database(rows=[]), "teacher")
        self.assertEqual((status, body), (200, {"items": []}))
        for role, user in (("teacher", STUDENT), ("student", TEACHER)):
            with self.subTest(role=role):
                (status, _), calls = self.invoke("list_connections", None, user, None, role)
                self.assertEqual((status, calls), (403, 1))


if __name__ == "__main__":
    unittest.main()
