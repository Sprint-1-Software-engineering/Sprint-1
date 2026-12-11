"""Independent QA tests for the invitation and connection API (Sprint 3, Issue #100).

These add cases that tests/test_connections_api.py does not cover, and they use accounts created through
the public register and login endpoints (real password hashes, real session tokens) instead of rows written
directly into SQLite:

* an invitation created before the student has an account (BR-03, accepted product decision);
* a wrong-role request does not consume the code;
* generated codes are unique, and no code or secret appears in any response except the creating one;
* two teachers connected to the same student keep independent, correctly scoped lists.

Synthetic data only. HTTP and SQLite are used on purpose: this is an integration test, not a unit test.
"""

import importlib.util
import json
import tempfile
import threading
import unittest
import uuid
from contextlib import closing
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "invitation_journey_server", Path(__file__).resolve().parents[1] / "src" / "server.py"
)
server = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(server)

PASSWORD = "Synthetic-journey-pass-1"


class QuietHandler(server.TutorBridgeHandler):
    def log_message(self, *args):
        pass


class InvitationJourneyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        server.DATABASE_PATH = Path(cls.directory.name) / "journey.db"
        server.initialize_database()
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()
        cls.port = cls.httpd.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.thread.join()
        cls.httpd.server_close()
        cls.directory.cleanup()

    def request(self, method, path, payload=None, account=None):
        headers = {"Content-Type": "application/json"}
        if account:
            headers["Authorization"] = "Bearer " + account["token"]
        connection = HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            connection.request(method, "/api/v1" + path,
                               body=json.dumps(payload) if payload is not None else None, headers=headers)
            response = connection.getresponse()
            raw = response.read()
            return response.status, (json.loads(raw) if raw else None), raw
        finally:
            connection.close()

    def register(self, role, email=None, name=None):
        email = email or f"{role}-{uuid.uuid4().hex[:10]}@example.test"
        status, user, _ = self.request("POST", "/auth/register", {
            "name": name or f"{role.title()} {uuid.uuid4().hex[:4]}", "email": email,
            "password": PASSWORD, "role": role,
        })
        self.assertEqual(status, 201, user)
        status, session, _ = self.request("POST", "/auth/login", {"email": email, "password": PASSWORD})
        self.assertEqual(status, 200, session)
        return {"id": user["id"], "email": email, "name": user["name"], "token": session["accessToken"]}

    def invite(self, teacher, email):
        status, invitation, _ = self.request("POST", "/invitations", {"studentEmail": email}, teacher)
        self.assertEqual(status, 201, invitation)
        return invitation

    def accept(self, student, invitation):
        status, body, _ = self.request("POST", "/invitations/accept", {"code": invitation["code"]}, student)
        return status, body

    def count(self, sql, params=()):
        with closing(server.connect_database()) as database:
            return database.execute(sql, params).fetchone()[0]

    def test_invitation_may_precede_registration_and_then_connects(self):
        teacher = self.register("teacher")
        email = f"later-{uuid.uuid4().hex[:8]}@example.test"
        invitation = self.invite(teacher, email.upper())
        self.assertEqual(invitation["studentEmail"], email)
        stranger = self.register("student")
        self.assertEqual(self.accept(stranger, invitation)[0], 403)
        self.assertEqual(self.count("SELECT COUNT(*) FROM relationships WHERE teacher_id = ?", (teacher["id"],)), 0)

        student = self.register("student", email=email.capitalize())   # different letter case than the invitation
        status, body = self.accept(student, invitation)
        self.assertEqual((status, body), (201, {"teacherId": teacher["id"], "studentId": student["id"]}))
        status, listed, _ = self.request("GET", "/students/me/teachers", account=student)
        self.assertEqual((status, [row["id"] for row in listed["items"]]), (200, [teacher["id"]]))

    def test_wrong_role_request_does_not_consume_the_code(self):
        teacher, other_teacher, student = self.register("teacher"), self.register("teacher"), self.register("student")
        invitation = self.invite(teacher, student["email"])
        for impostor in (teacher, other_teacher):
            self.assertEqual(self.accept(impostor, invitation)[0], 403)
        self.assertEqual(self.request("POST", "/invitations/accept", {"code": invitation["code"]})[0], 401)
        self.assertEqual(self.count("SELECT COUNT(*) FROM invitations WHERE consumed_at IS NOT NULL AND teacher_id = ?",
                                    (teacher["id"],)), 0)
        self.assertEqual(self.accept(student, invitation)[0], 201)

    def test_an_invitation_addressed_to_a_teacher_account_cannot_be_accepted_by_it(self):
        # The API allows inviting any e-mail (accepted decision), so the role check, not only the e-mail
        # check, is what stops a teacher from becoming "connected" to another teacher.
        inviter, addressed = self.register("teacher"), self.register("teacher")
        invitation = self.invite(inviter, addressed["email"])
        status, body = self.accept(addressed, invitation)
        self.assertEqual(status, 403, body)
        self.assertEqual(self.count("SELECT COUNT(*) FROM relationships WHERE teacher_id = ? OR student_id = ?",
                                    (inviter["id"], addressed["id"])), 0)
        self.assertEqual(self.count("SELECT COUNT(*) FROM invitations WHERE consumed_at IS NOT NULL AND teacher_id = ?",
                                    (inviter["id"],)), 0)

    def test_codes_are_unique_and_never_returned_again(self):
        teacher, student = self.register("teacher"), self.register("student")
        invitations = [self.invite(teacher, student["email"]) for _ in range(25)]
        codes = [invitation["code"] for invitation in invitations]
        self.assertEqual(len(set(codes)), 25)
        self.assertTrue(all(len(code) >= 16 for code in codes))
        self.assertEqual(self.accept(student, invitations[7])[0], 201)
        seen = []
        for path, account in (("/teachers/me/students", teacher), ("/students/me/teachers", student)):
            status, _, raw = self.request("GET", path, account=account)
            self.assertEqual(status, 200)
            seen.append(raw.decode("utf-8"))
        status, _, raw = self.request("GET", "/users/me", account=student)
        seen.append(raw.decode("utf-8"))
        status, _, raw = self.request("POST", "/invitations/accept", {"code": codes[8]}, student)
        self.assertEqual(status, 409)
        seen.append(raw.decode("utf-8"))
        for text in seen:
            for secret in codes + ["code_hash", "password", "token"]:
                self.assertNotIn(secret, text)

    def test_two_teachers_with_one_student_keep_independent_scoped_lists(self):
        # Eight names: ids are random, so a wrong ordering could pass by chance only 1 time in 40320.
        names = ["Echo Teacher", "Bravo Teacher", "Hotel Teacher", "Delta Teacher", "Alpha Teacher",
                 "Golf Teacher", "Charlie Teacher", "Foxtrot Teacher"]
        teachers = [self.register("teacher", name=name) for name in names]
        unconnected = self.register("teacher")
        student = self.register("student")
        for teacher in teachers:
            self.assertEqual(self.accept(student, self.invite(teacher, student["email"]))[0], 201)
        self.assertEqual(self.request("POST", "/invitations", {"studentEmail": student["email"]}, teachers[0])[0], 409)

        for teacher in teachers:
            status, listed, _ = self.request("GET", "/teachers/me/students", account=teacher)
            self.assertEqual((status, [row["id"] for row in listed["items"]]), (200, [student["id"]]))
        status, listed, _ = self.request("GET", "/teachers/me/students", account=unconnected)
        self.assertEqual((status, listed), (200, {"items": []}))
        status, listed, _ = self.request("GET", "/students/me/teachers", account=student)
        self.assertEqual(status, 200)
        self.assertEqual([row["name"] for row in listed["items"]], sorted(names))   # BR-10: by name
        for row in listed["items"]:
            self.assertEqual(set(row), {"id", "name", "email", "role"})


if __name__ == "__main__":
    unittest.main()
