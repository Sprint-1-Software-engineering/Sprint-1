"""HTTP/SQLite integration tests against the real availability routes."""
import json
import tempfile
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta, timezone
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Barrier, Thread
from urllib.parse import urlencode
from unittest.mock import patch

from src import server


class AvailabilityApiTests(unittest.TestCase):
    list_teacher_id = "11111111-1111-4111-8111-111111111111"
    other_list_teacher_id = "22222222-2222-4222-8222-222222222222"
    connected_student_id = "33333333-3333-4333-8333-333333333333"
    foreign_student_id = "44444444-4444-4444-8444-444444444444"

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
                (cls.list_teacher_id, "teacher"),
                (cls.other_list_teacher_id, "teacher"),
                (cls.connected_student_id, "student"),
                (cls.foreign_student_id, "student"),
            ):
                db.execute(
                    "INSERT INTO users VALUES (?, ?, ?, 'unused-test-hash', ?, '2035-01-01')",
                    (user_id, user_id, f"{user_id}@example.test", role),
                )
                db.execute("INSERT INTO auth_tokens VALUES (?, ?, '2035-01-02T00:00:00+00:00')", (user_id, user_id))
            db.execute("""
                CREATE TABLE relationships (
                    teacher_id TEXT NOT NULL,
                    student_id TEXT NOT NULL,
                    PRIMARY KEY (teacher_id, student_id)
                )
            """)
            db.execute(
                "INSERT INTO relationships (teacher_id, student_id) VALUES (?, ?)",
                (cls.list_teacher_id, cls.connected_student_id),
            )
            db.execute("""
                CREATE TABLE bookings (
                    id TEXT PRIMARY KEY,
                    teacher_id TEXT NOT NULL,
                    student_id TEXT NOT NULL,
                    availability_id TEXT NOT NULL REFERENCES availability(id),
                    start_time TEXT NOT NULL,
                    end_time TEXT NOT NULL,
                    status TEXT NOT NULL
                )
            """)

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

    def list_availability(self, teacher_id, token=None, **filters):
        parameters = {"teacherId": teacher_id, **filters}
        return self.request("GET", "?" + urlencode(parameters), token)

    def add_slot(self, start, end, teacher_id=None, deleted_at=None):
        slot_id = str(uuid.uuid4())
        with closing(server.connect_database()) as db, db:
            db.execute(
                """
                INSERT INTO availability (id, teacher_id, start_time, end_time, deleted_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    slot_id,
                    teacher_id or self.list_teacher_id,
                    server.utc_storage(datetime.fromisoformat(start.replace("Z", "+00:00"))),
                    server.utc_storage(datetime.fromisoformat(end.replace("Z", "+00:00"))),
                    deleted_at,
                ),
            )
        return slot_id

    def add_booking(self, slot_id, teacher_id, student_id, start, end, status):
        with closing(server.connect_database()) as db, db:
            db.execute(
                """
                INSERT INTO bookings
                    (id, teacher_id, student_id, availability_id, start_time, end_time, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(uuid.uuid4()),
                    teacher_id,
                    student_id,
                    slot_id,
                    start,
                    end,
                    status,
                ),
            )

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
                self.add_booking(
                    slot_id,
                    "teacher-one",
                    "student",
                    slot["startTime"],
                    slot["endTime"],
                    state,
                )
                self.assertEqual(self.request("DELETE", "/" + slot_id, "teacher-one")[0], 409)
                with closing(server.connect_database()) as db, db:
                    db.execute("UPDATE bookings SET status = 'cancelled' WHERE availability_id = ?", (slot_id,))
                self.assertEqual(self.request("DELETE", "/" + slot_id, "teacher-one"), (204, None))
                with closing(server.connect_database()) as db:
                    booking = db.execute("SELECT status FROM bookings WHERE availability_id = ?", (slot_id,)).fetchone()
                    self.assertEqual(booking["status"], "cancelled")

    def test_list_availability_validates_authentication_filters_and_teacher(self):
        self.assertEqual(self.request("GET", "", token=None)[0], 401)
        self.assertEqual(self.request("GET", "", token=self.list_teacher_id)[0], 400)
        self.assertEqual(self.list_availability("not-a-uuid", self.list_teacher_id)[0], 400)
        self.assertEqual(
            self.list_availability(self.list_teacher_id, self.list_teacher_id, **{"from": "bad"})[0],
            400,
        )
        self.assertEqual(
            self.list_availability(
                self.list_teacher_id,
                self.list_teacher_id,
                **{"from": "2035-01-03T12:00:00Z", "to": "2035-01-03T11:00:00Z"},
            )[0],
            400,
        )
        self.assertEqual(
            self.list_availability("55555555-5555-4555-8555-555555555555", self.list_teacher_id)[0],
            404,
        )
        self.assertEqual(self.list_availability(self.connected_student_id, self.list_teacher_id)[0], 404)

    def test_list_availability_enforces_teacher_ownership_and_student_relationship(self):
        self.assertEqual(
            self.list_availability(self.list_teacher_id, self.list_teacher_id),
            (200, {"items": []}),
        )
        self.assertEqual(self.list_availability(self.list_teacher_id, self.other_list_teacher_id)[0], 403)
        self.assertEqual(
            self.list_availability(self.list_teacher_id, self.connected_student_id),
            (200, {"items": []}),
        )
        self.assertEqual(self.list_availability(self.list_teacher_id, self.foreign_student_id)[0], 403)

    def test_list_availability_filters_future_live_slots_and_only_approved_overlaps(self):
        pending_slot = self.add_slot("2035-01-02T10:00:00Z", "2035-01-02T11:00:00Z")
        self.add_booking(
            pending_slot,
            self.list_teacher_id,
            self.connected_student_id,
            "2035-01-02T10:00:00.000000+00:00",
            "2035-01-02T11:00:00.000000+00:00",
            "pending",
        )
        approved_slot = self.add_slot("2035-01-03T10:00:00Z", "2035-01-03T11:00:00Z")
        self.add_booking(
            approved_slot,
            self.list_teacher_id,
            self.connected_student_id,
            "2035-01-03T10:00:00.000000+00:00",
            "2035-01-03T11:00:00.000000+00:00",
            "approved",
        )
        adjacent_slot = self.add_slot("2035-01-03T11:00:00Z", "2035-01-03T12:00:00Z")
        self.add_slot("2034-12-31T10:00:00Z", "2034-12-31T11:00:00Z")
        self.add_slot(
            "2035-01-04T10:00:00Z",
            "2035-01-04T11:00:00Z",
            deleted_at="2035-01-01T00:00:00.000000+00:00",
        )

        status, response = self.list_availability(self.list_teacher_id, self.connected_student_id)
        self.assertEqual(status, 200)
        self.assertEqual([slot["id"] for slot in response["items"]], [pending_slot, adjacent_slot])

        status, response = self.list_availability(
            self.list_teacher_id,
            self.connected_student_id,
            **{"from": "2035-01-03T13:30:00+03:00", "to": "2035-01-03T14:30:00+03:00"},
        )
        self.assertEqual(status, 200)
        self.assertEqual([slot["id"] for slot in response["items"]], [adjacent_slot])

        status, response = self.list_availability(
            self.list_teacher_id,
            self.connected_student_id,
            **{"from": "2035-01-03T10:30:00Z", "to": "2035-01-03T11:00:00Z"},
        )
        self.assertEqual((status, response), (200, {"items": []}))

    def test_list_availability_sorts_and_limits_results_to_200(self):
        start = datetime(2035, 2, 1, tzinfo=timezone.utc)
        expected = []
        for index in range(201):
            slot_start = start + timedelta(minutes=index * 30)
            slot_end = slot_start + timedelta(minutes=20)
            expected.append(
                self.add_slot(
                    slot_start.isoformat(),
                    slot_end.isoformat(),
                    teacher_id=self.other_list_teacher_id,
                )
            )

        status, response = self.list_availability(
            self.other_list_teacher_id,
            self.other_list_teacher_id,
        )
        self.assertEqual(status, 200)
        self.assertEqual(len(response["items"]), 200)
        self.assertEqual([slot["id"] for slot in response["items"]], expected[:200])

    def test_list_availability_reports_missing_shared_schemas(self):
        with closing(server.connect_database()) as db, db:
            db.execute("DROP TABLE relationships")
        self.assertEqual(
            self.list_availability(self.list_teacher_id, self.connected_student_id)[0],
            503,
        )
        with closing(server.connect_database()) as db, db:
            db.execute("""
                CREATE TABLE relationships (
                    teacher_id TEXT NOT NULL,
                    student_id TEXT NOT NULL,
                    PRIMARY KEY (teacher_id, student_id)
                )
            """)
            db.execute(
                "INSERT INTO relationships (teacher_id, student_id) VALUES (?, ?)",
                (self.list_teacher_id, self.connected_student_id),
            )
            db.execute("DROP TABLE bookings")
        self.assertEqual(self.list_availability(self.list_teacher_id, self.list_teacher_id)[0], 503)
        with closing(server.connect_database()) as db, db:
            db.execute("""
                CREATE TABLE bookings (
                    id TEXT PRIMARY KEY,
                    teacher_id TEXT NOT NULL,
                    student_id TEXT NOT NULL,
                    availability_id TEXT NOT NULL REFERENCES availability(id),
                    start_time TEXT NOT NULL,
                    end_time TEXT NOT NULL,
                    status TEXT NOT NULL
                )
            """)
