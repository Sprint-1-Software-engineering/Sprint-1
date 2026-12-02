"""HTTP/SQLite integration tests against the real availability routes."""
import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timezone
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Barrier, Thread
from unittest.mock import patch
from uuid import uuid4

from src import server


class AvailabilityApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        database_patch = patch.object(server, "DATABASE_PATH", Path(temporary.name) / "test.db")
        database_patch.start()
        cls.addClassCleanup(database_patch.stop)
        clock_patch = patch.object(server, "utc_now", return_value=datetime(2035, 1, 1, tzinfo=timezone.utc))
        clock_patch.start()
        cls.addClassCleanup(clock_patch.stop)
        server.initialize_database()

        with closing(server.connect_database()) as db, db:
            for user_id, role in (
                ("teacher-one", "teacher"),
                ("teacher-two", "teacher"),
                ("student", "student"),
            ):
                db.execute(
                    "INSERT INTO users VALUES (?, ?, ?, 'unused-test-hash', ?, '2035-01-01')",
                    (user_id, user_id, f"{user_id}@example.test", role),
                )
                db.execute("INSERT INTO auth_tokens VALUES (?, ?, '2035-01-02T00:00:00+00:00')", (user_id, user_id))

        http = ThreadingHTTPServer(("127.0.0.1", 0), server.TutorBridgeHandler)
        cls.addClassCleanup(http.server_close)
        thread = Thread(target=http.serve_forever, daemon=True)
        thread.start()
        cls.addClassCleanup(thread.join, 5)
        cls.addClassCleanup(http.shutdown)
        cls.port = http.server_port

    def request(self, method, path, token=None, payload=None):
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        if payload is not None:
            headers["Content-Type"] = "application/json"
        with closing(HTTPConnection("127.0.0.1", self.port, timeout=10)) as connection:
            connection.request(method, "/api/v1/availability" + path,
                               body=json.dumps(payload) if payload is not None else None, headers=headers)
            response = connection.getresponse()
            raw = response.read()
            return response.status, json.loads(raw) if raw else None

    def publish(self, day, start="10:00:00+03:00", end="11:00:00+03:00", token="teacher-one", **extra):
        return self.request("POST", "", token, {
            "startTime": f"2035-01-{day:02d}T{start}",
            "endTime": f"2035-01-{day:02d}T{end}",
            **extra,
        })

    def test_publish_normalizes_utc_and_keeps_adjacent_slots(self):
        status, slot = self.publish(2)
        self.assertEqual(status, 201)
        self.assertEqual(slot["teacherId"], "teacher-one")
        self.assertEqual(slot["startTime"], "2035-01-02T07:00:00.000000+00:00")
        self.assertEqual(self.publish(2, "08:00:00Z", "09:00:00Z")[0], 201)
        self.assertEqual(self.publish(2, "07:30:00Z", "07:45:00Z")[0], 409)
        self.assertEqual(self.publish(2, token="teacher-two")[0], 201)

    def test_publish_checks_auth_role_time_and_request_shape(self):
        self.assertEqual(self.publish(3, token=None)[0], 401)
        self.assertEqual(self.publish(3, token="student")[0], 403)
        self.assertEqual(self.publish(1, "00:00:00Z", "01:00:00Z")[0], 400)
        self.assertEqual(self.publish(1, "01:00:00+02:00", "02:00:00+02:00")[0], 400)
        self.assertEqual(self.publish(3, start="07:00:00")[0], 400)
        self.assertEqual(self.publish(3, teacherId="teacher-two")[0], 400)

    def test_simultaneous_overlap_yields_one_created_slot(self):
        barrier = Barrier(2, timeout=5)

        def publish():
            barrier.wait()
            return self.publish(4)[0]

        with ThreadPoolExecutor(max_workers=2) as pool:
            requests = [pool.submit(publish) for _ in range(2)]
            self.assertEqual(sorted(request.result(timeout=15) for request in requests), [201, 409])

    def test_delete_requires_owner_and_returns_empty_204(self):
        status, slot = self.publish(5)
        self.assertEqual(status, 201)
        path = "/" + slot["id"]
        self.assertEqual(self.request("DELETE", path)[0], 401)
        self.assertEqual(self.request("DELETE", path, "student")[0], 403)
        self.assertEqual(self.request("DELETE", path, "teacher-two")[0], 403)
        self.assertEqual(self.request("DELETE", "/not-a-uuid", "teacher-one")[0], 400)
        self.assertEqual(self.request("DELETE", path, "teacher-one"), (204, None))
        self.assertEqual(self.request("DELETE", path, "teacher-one")[0], 404)
        self.assertEqual(self.publish(5)[0], 201)

    def test_active_bookings_block_delete_and_terminal_history_survives(self):
        for day, state in ((6, "pending"), (7, "approved")):
            with self.subTest(state=state):
                status, slot = self.publish(day)
                self.assertEqual(status, 201)
                slot_id = slot["id"]
                with closing(server.connect_database()) as db, db:
                    db.execute(
                        """
                        INSERT INTO bookings
                            (id, teacher_id, student_id, availability_id, start_time, end_time, status)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            str(uuid4()),
                            "teacher-one",
                            "student",
                            slot_id,
                            slot["startTime"],
                            slot["endTime"],
                            state,
                        ),
                    )
                self.assertEqual(self.request("DELETE", "/" + slot_id, "teacher-one")[0], 409)
                with closing(server.connect_database()) as db, db:
                    db.execute("UPDATE bookings SET status = 'cancelled' WHERE availability_id = ?", (slot_id,))
                self.assertEqual(self.request("DELETE", "/" + slot_id, "teacher-one"), (204, None))
                with closing(server.connect_database()) as db:
                    booking = db.execute("SELECT status FROM bookings WHERE availability_id = ?", (slot_id,)).fetchone()
                    self.assertEqual(booking["status"], "cancelled")
