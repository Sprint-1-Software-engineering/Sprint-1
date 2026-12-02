import hashlib
import importlib.util
import json
import tempfile
import threading
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import timedelta
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch


SPEC = importlib.util.spec_from_file_location(
    "connections_server", Path(__file__).resolve().parents[1] / "src" / "server.py"
)
server = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(server)


class QuietHandler(server.TutorBridgeHandler):
    def log_message(self, *args):
        pass


class ConnectionApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory()
        server.DATABASE_PATH = Path(cls.directory.name) / "test.db"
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

    def setUp(self):
        with closing(server.connect_database()) as database, database:
            for table in ("relationships", "invitations", "availability", "auth_tokens", "users"):
                database.execute(f"DELETE FROM {table}")
        self.teacher = self.account("teacher", "Tutor", "teacher@example.test")
        self.student = self.account("student", "Student", "student@example.test")

    def account(self, role, name, email):
        user_id, token = str(uuid.uuid4()), str(uuid.uuid4())
        with closing(server.connect_database()) as database, database:
            database.execute("INSERT INTO users VALUES (?, ?, ?, ?, ?, ?)",
                             (user_id, name, email, "not-a-real-password-hash", role, server.utc_now().isoformat()))
            database.execute("INSERT INTO auth_tokens VALUES (?, ?, ?)",
                             (token, user_id, (server.utc_now() + timedelta(days=30)).isoformat()))
        return {"id": user_id, "token": token, "email": email}

    def request(self, method, path, payload=None, account=None):
        headers = {"Content-Type": "application/json"}
        if account:
            headers["Authorization"] = "Bearer " + account["token"]
        connection = HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            connection.request(method, "/api/v1" + path,
                               body=json.dumps(payload) if payload is not None else None, headers=headers)
            response = connection.getresponse()
            return response.status, json.loads(response.read())
        finally:
            connection.close()

    def invite(self, email=None, teacher=None):
        status, invitation = self.request("POST", "/invitations",
                                          {"studentEmail": email or self.student["email"]},
                                          teacher or self.teacher)
        self.assertEqual(status, 201)
        return invitation

    def accept(self, invitation, student=None):
        return self.request("POST", "/invitations/accept", {"code": invitation["code"]}, student or self.student)

    def test_invitation_contract_expiry_normalization_and_hashed_storage(self):
        now = server.utc_now()
        with patch.object(server, "utc_now", return_value=now):
            invitation = self.invite(" STUDENT@EXAMPLE.TEST ")
        self.assertEqual(set(invitation), {"id", "teacherId", "studentEmail", "code", "expiresAt"})
        self.assertEqual(invitation["teacherId"], self.teacher["id"])
        self.assertEqual(invitation["studentEmail"], self.student["email"])
        self.assertEqual(invitation["expiresAt"], (now + timedelta(days=7)).isoformat())
        self.assertGreaterEqual(len(invitation["code"]), 16)
        with closing(server.connect_database()) as database:
            row = database.execute("SELECT * FROM invitations").fetchone()
        self.assertEqual(row["code_hash"], hashlib.sha256(invitation["code"].encode()).hexdigest())
        self.assertNotIn(invitation["code"], tuple(row))

    def test_accept_and_list_only_own_connections(self):
        unrelated = self.account("teacher", "Other Tutor", "other@example.test")
        status, body = self.accept(self.invite())
        self.assertEqual((status, body), (201, {"teacherId": self.teacher["id"], "studentId": self.student["id"]}))
        for path, owner, expected in (("/teachers/me/students", self.teacher, self.student),
                                      ("/students/me/teachers", self.student, self.teacher)):
            status, body = self.request("GET", path, account=owner)
            self.assertEqual(status, 200)
            self.assertEqual(set(body), {"items"})
            self.assertEqual(len(body["items"]), 1)
            self.assertEqual(body["items"][0]["id"], expected["id"])
            self.assertEqual(set(body["items"][0]), {"id", "name", "email", "role"})
        self.assertEqual(self.request("GET", "/teachers/me/students", account=unrelated), (200, {"items": []}))

    def test_authentication_and_role_guards(self):
        for method, path, wrong in (("POST", "/invitations", self.student),
                                    ("POST", "/invitations/accept", self.teacher),
                                    ("GET", "/teachers/me/students", self.student),
                                    ("GET", "/students/me/teachers", self.teacher)):
            with self.subTest(path=path):
                self.assertEqual(self.request(method, path, {})[0], 401)
                self.assertEqual(self.request(method, path, {}, {"token": "unknown"})[0], 401)
                self.assertEqual(self.request(method, path, {}, wrong)[0], 403)
        with closing(server.connect_database()) as database, database:
            database.execute("UPDATE auth_tokens SET expires_at = ?", (server.utc_now().isoformat(),))
        self.assertEqual(self.request("POST", "/invitations", {}, self.teacher)[0], 401)

    def test_invalid_requests_leave_no_invitation(self):
        for payload in ([], None, {}, {"studentEmail": None}, {"studentEmail": "bad@"},
                        {"studentEmail": "a@example.test", "teacherId": self.teacher["id"]}):
            self.assertEqual(self.request("POST", "/invitations", payload, self.teacher)[0], 400)
        for payload in ({}, [], {"code": None}, {"code": "short"}, {"code": "x" * 129},
                        {"code": "x" * 32, "studentId": self.student["id"]}):
            self.assertEqual(self.request("POST", "/invitations/accept", payload, self.student)[0], 400)
        with closing(server.connect_database()) as database:
            self.assertEqual(database.execute("SELECT COUNT(*) FROM invitations").fetchone()[0], 0)

    def test_unknown_and_wrong_email_do_not_consume_code(self):
        self.assertEqual(self.accept({"code": "missing-code-123456"})[0], 404)
        invitation = self.invite()
        stranger = self.account("student", "Other", "stranger@example.test")
        self.assertEqual(self.accept(invitation, stranger)[0], 403)
        self.assertEqual(self.accept(invitation)[0], 201)

    def test_expiry_at_exact_boundary(self):
        now = server.utc_now()
        with patch.object(server, "utc_now", return_value=now):
            invitation = self.invite()
        with patch.object(server, "utc_now", return_value=now + timedelta(days=7)):
            self.assertEqual(self.accept(invitation)[0], 409)
        self.assertEqual(self.request("GET", "/students/me/teachers", account=self.student), (200, {"items": []}))

    def test_replay_and_existing_relationship_return_conflict(self):
        first, second = self.invite(), self.invite()
        self.assertEqual(self.accept(first)[0], 201)
        self.assertEqual(self.accept(first)[0], 409)
        self.assertEqual(self.accept(second)[0], 409)
        self.assertEqual(self.request("POST", "/invitations", {"studentEmail": self.student["email"]}, self.teacher)[0], 409)

    def test_concurrent_accept_is_atomic(self):
        invitation = self.invite()
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: self.accept(invitation)[0], range(2)))
        self.assertEqual(sorted(results), [201, 409])
        with closing(server.connect_database()) as database:
            self.assertEqual(database.execute("SELECT COUNT(*) FROM relationships").fetchone()[0], 1)
            self.assertIsNotNone(database.execute("SELECT consumed_at FROM invitations").fetchone()[0])

    def test_distinct_codes_cannot_create_duplicate_relationships(self):
        invitations = [self.invite(), self.invite()]
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda invitation: self.accept(invitation)[0], invitations))
        self.assertEqual(sorted(results), [201, 409])
        with closing(server.connect_database()) as database:
            self.assertEqual(database.execute("SELECT COUNT(*) FROM relationships").fetchone()[0], 1)
            self.assertEqual(database.execute("SELECT COUNT(*) FROM invitations WHERE consumed_at IS NOT NULL").fetchone()[0], 1)

    def test_register_login_then_connect_through_http(self):
        accounts = []
        for role in ("teacher", "student"):
            email = f"journey-{role}@example.test"
            status, user = self.request("POST", "/auth/register", {
                "name": role, "email": email, "password": "Synthetic-password-123", "role": role,
            })
            self.assertEqual(status, 201)
            status, session = self.request("POST", "/auth/login", {
                "email": email, "password": "Synthetic-password-123",
            })
            self.assertEqual(status, 200)
            accounts.append({"id": user["id"], "email": email, "token": session["accessToken"]})
        teacher, student = accounts
        invitation = self.invite(student["email"], teacher)
        self.assertEqual(self.accept(invitation, student)[0], 201)
        self.assertEqual(self.request("GET", "/students/me/teachers", account=student)[1]["items"][0]["id"], teacher["id"])
        start = server.utc_now() + timedelta(days=2)
        status, slot = self.request("POST", "/availability", {
            "startTime": start.isoformat(), "endTime": (start + timedelta(hours=1)).isoformat(),
        }, teacher)
        self.assertEqual(status, 201)
        self.assertEqual(slot["teacherId"], teacher["id"])
        self.assertEqual(self.request("POST", "/availability", {
            "startTime": start.isoformat(), "endTime": (start + timedelta(hours=1)).isoformat(),
        }, student)[0], 403)
        # The helper expects JSON; DELETE has an intentionally empty response.
        with closing(HTTPConnection("127.0.0.1", self.port, timeout=5)) as connection:
            connection.request("DELETE", "/api/v1/availability/" + slot["id"],
                               headers={"Authorization": "Bearer " + teacher["token"]})
            response = connection.getresponse()
            self.assertEqual(response.status, 204)
            self.assertEqual(response.read(), b"")

    def test_connections_are_capped_sorted_and_persist_across_initialization(self):
        with closing(server.connect_database()) as database, database:
            for i in reversed(range(205)):
                student_id = str(uuid.uuid4())
                database.execute("INSERT INTO users VALUES (?, ?, ?, ?, ?, ?)",
                                 (student_id, f"Student {i:03}", f"s{i}@example.test", "unused", "student", server.utc_now().isoformat()))
                database.execute("INSERT INTO relationships VALUES (?, ?)", (self.teacher["id"], student_id))
        server.initialize_database()
        status, body = self.request("GET", "/teachers/me/students", account=self.teacher)
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 200)
        self.assertEqual([row["name"] for row in body["items"]], [f"Student {i:03}" for i in range(200)])


class EmailValidationUnitTests(unittest.TestCase):
    def test_normalizes_valid_email(self):
        self.assertEqual(server.normalize_email(" Student+math@Example.test "), "student+math@example.test")

    def test_rejects_invalid_types_and_formats(self):
        for value in (None, {}, [], 4, "", "a@", "a@@b.test", ".a@b.test", "a..b@c.test",
                      "a.@b.test", "a@localhost", "a@-b.test", "a@b-.test", "a@b..test",
                      "a b@c.test", "a" * 65 + "@b.test", "a@" + "b" * 64 + ".test", "a@" + "b" * 255):
            with self.subTest(value=value):
                self.assertIsNone(server.normalize_email(value))


if __name__ == "__main__":
    unittest.main()
