"""HTTP/SQLite integration tests for booking requests and personal lists."""
import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta, timezone
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Barrier, Thread
from unittest.mock import patch
from urllib.parse import urlencode
from uuid import uuid4

from src import server


TEACHER_ONE = "11111111-1111-4111-8111-111111111111"
TEACHER_TWO = "22222222-2222-4222-8222-222222222222"
STUDENT_ONE = "33333333-3333-4333-8333-333333333333"
STUDENT_TWO = "44444444-4444-4444-8444-444444444444"
UNCONNECTED_STUDENT = "55555555-5555-4555-8555-555555555555"
TOKENS = {
    TEACHER_ONE: "teacher-one-token",
    TEACHER_TWO: "teacher-two-token",
    STUDENT_ONE: "student-one-token",
    STUDENT_TWO: "student-two-token",
    UNCONNECTED_STUDENT: "unconnected-student-token",
}


class BookingsApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        database_patch = patch.object(server, "DATABASE_PATH", Path(temporary.name) / "test.db")
        database_patch.start()
        cls.addClassCleanup(database_patch.stop)
        clock_patch = patch.object(
            server, "utc_now", return_value=datetime(2035, 1, 1, tzinfo=timezone.utc)
        )
        clock_patch.start()
        cls.addClassCleanup(clock_patch.stop)
        server.initialize_database()

        with closing(server.connect_database()) as db, db:
            for user_id, role, token in (
                (TEACHER_ONE, "teacher", TOKENS[TEACHER_ONE]),
                (TEACHER_TWO, "teacher", TOKENS[TEACHER_TWO]),
                (STUDENT_ONE, "student", TOKENS[STUDENT_ONE]),
                (STUDENT_TWO, "student", TOKENS[STUDENT_TWO]),
                (UNCONNECTED_STUDENT, "student", TOKENS[UNCONNECTED_STUDENT]),
            ):
                db.execute(
                    """
                    INSERT INTO users (id, name, email, password_hash, role, created_at)
                    VALUES (?, ?, ?, 'test-hash', ?, '2035-01-01T00:00:00+00:00')
                    """,
                    (user_id, role, f"{user_id}@example.test", role),
                )
                db.execute(
                    "INSERT INTO auth_tokens (token, user_id, expires_at) VALUES (?, ?, ?)",
                    (token, user_id, "2035-01-02T00:00:00+00:00"),
                )

        http = ThreadingHTTPServer(("127.0.0.1", 0), server.TutorBridgeHandler)
        cls.addClassCleanup(http.server_close)
        thread = Thread(target=http.serve_forever, daemon=True)
        thread.start()
        cls.addClassCleanup(thread.join, 5)
        cls.addClassCleanup(http.shutdown)
        cls.port = http.server_port

    def setUp(self):
        with closing(server.connect_database()) as db, db:
            db.execute("DELETE FROM bookings")
            db.execute("DELETE FROM availability")
            db.execute("DROP TABLE IF EXISTS relationships")
            db.execute(
                """
                CREATE TABLE relationships (
                    teacher_id TEXT NOT NULL REFERENCES users(id),
                    student_id TEXT NOT NULL REFERENCES users(id),
                    PRIMARY KEY (teacher_id, student_id)
                )
                """
            )
            db.executemany(
                "INSERT INTO relationships (teacher_id, student_id) VALUES (?, ?)",
                ((TEACHER_ONE, STUDENT_ONE), (TEACHER_ONE, STUDENT_TWO)),
            )

    def request(self, method, path, user_id=None, payload=None):
        headers = {"Authorization": f"Bearer {TOKENS[user_id]}"} if user_id else {}
        if payload is not None:
            headers["Content-Type"] = "application/json"
        with closing(HTTPConnection("127.0.0.1", self.port, timeout=10)) as connection:
            connection.request(
                method,
                "/api/v1/bookings" + path,
                body=json.dumps(payload) if payload is not None else None,
                headers=headers,
            )
            response = connection.getresponse()
            raw = response.read()
            return response.status, json.loads(raw) if raw else None

    def change_status(self, booking_id, status, actor_id=TEACHER_ONE):
        return self.request(
            "PATCH",
            f"/{booking_id}/status",
            actor_id,
            {"status": status},
        )

    def add_slot(self, start, end, teacher_id=TEACHER_ONE, deleted_at=None):
        slot_id = str(uuid4())
        with closing(server.connect_database()) as db, db:
            db.execute(
                """
                INSERT INTO availability (id, teacher_id, start_time, end_time, deleted_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    slot_id,
                    teacher_id,
                    server.utc_storage(start),
                    server.utc_storage(end),
                    deleted_at,
                ),
            )
        return slot_id

    def add_booking(self, slot_id, student_id, status="pending", teacher_id=TEACHER_ONE):
        with closing(server.connect_database()) as db, db:
            slot = db.execute(
                "SELECT start_time, end_time FROM availability WHERE id = ?", (slot_id,)
            ).fetchone()
            booking_id = str(uuid4())
            db.execute(
                """
                INSERT INTO bookings
                    (id, teacher_id, student_id, availability_id, start_time, end_time, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    booking_id,
                    teacher_id,
                    student_id,
                    slot_id,
                    slot["start_time"],
                    slot["end_time"],
                    status,
                ),
            )
        return booking_id

    def future_interval(self, day=2, hour=10, duration=1):
        start = datetime(2035, 1, day, hour, tzinfo=timezone.utc)
        return start, start + timedelta(hours=duration)

    def test_request_uses_slot_identity_and_times_and_requires_connected_student(self):
        start, end = self.future_interval()
        slot_id = self.add_slot(start, end)

        self.assertEqual(self.request("POST", "", payload={"availabilityId": slot_id})[0], 401)
        self.assertEqual(self.request("POST", "", TEACHER_ONE, {"availabilityId": slot_id})[0], 403)
        self.assertEqual(
            self.request("POST", "", UNCONNECTED_STUDENT, {"availabilityId": slot_id})[0],
            403,
        )
        self.assertEqual(
            self.request(
                "POST",
                "",
                STUDENT_ONE,
                {"availabilityId": slot_id, "teacherId": TEACHER_TWO},
            )[0],
            400,
        )
        status, booking = self.request("POST", "", STUDENT_ONE, {"availabilityId": slot_id})

        self.assertEqual(status, 201)
        self.assertEqual(
            booking,
            {
                "id": booking["id"],
                "teacherId": TEACHER_ONE,
                "studentId": STUDENT_ONE,
                "availabilityId": slot_id,
                "startTime": server.utc_storage(start),
                "endTime": server.utc_storage(end),
                "status": "pending",
            },
        )

    def test_request_distinguishes_invalid_and_unknown_slots_and_time_boundaries(self):
        now = server.utc_now()
        current_slot = self.add_slot(now, now + timedelta(hours=1))
        past_slot = self.add_slot(now - timedelta(hours=1), now)
        self.assertEqual(
            self.request("POST", "", STUDENT_ONE, {"availabilityId": "not-a-uuid"})[0],
            400,
        )
        self.assertEqual(
            self.request("POST", "", STUDENT_ONE, {"availabilityId": str(uuid4())})[0],
            404,
        )
        self.assertEqual(
            self.request("POST", "", STUDENT_ONE, {"availabilityId": current_slot})[0],
            409,
        )
        self.assertEqual(
            self.request("POST", "", STUDENT_ONE, {"availabilityId": past_slot})[0],
            409,
        )

    def test_pending_requests_do_not_reserve_slot_but_same_student_cannot_duplicate(self):
        start, end = self.future_interval()
        slot_id = self.add_slot(start, end)
        first = self.request("POST", "", STUDENT_ONE, {"availabilityId": slot_id})
        duplicate = self.request("POST", "", STUDENT_ONE, {"availabilityId": slot_id})
        second_student = self.request("POST", "", STUDENT_TWO, {"availabilityId": slot_id})

        self.assertEqual(first[0], 201)
        self.assertEqual(duplicate[0], 409)
        self.assertEqual(second_student[0], 201)
        self.assertEqual(
            self.request("POST", "", STUDENT_TWO, {"availabilityId": slot_id})[0],
            409,
        )
        with closing(server.connect_database()) as db:
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM bookings WHERE availability_id = ?", (slot_id,)).fetchone()[0],
                2,
            )

    def test_request_rejects_deleted_slots_and_approved_overlaps(self):
        start, end = self.future_interval()
        deleted_slot = self.add_slot(start, end, deleted_at=server.utc_storage(server.utc_now()))
        self.assertEqual(
            self.request("POST", "", STUDENT_ONE, {"availabilityId": deleted_slot})[0],
            409,
        )

        first_slot = self.add_slot(start, end)
        overlapping_slot = self.add_slot(start + timedelta(minutes=30), end + timedelta(minutes=30))
        self.add_booking(first_slot, STUDENT_TWO, "approved")
        self.assertEqual(
            self.request("POST", "", STUDENT_ONE, {"availabilityId": overlapping_slot})[0],
            409,
        )

    def test_missing_connections_migration_is_reported_as_dependency_not_connection(self):
        start, end = self.future_interval()
        slot_id = self.add_slot(start, end)
        with closing(server.connect_database()) as db, db:
            db.execute("DROP TABLE relationships")

        status, payload = self.request("POST", "", STUDENT_ONE, {"availabilityId": slot_id})
        self.assertEqual(status, 503)
        self.assertEqual(payload["code"], "dependency_unavailable")

    def test_list_is_private_sorted_filtered_and_empty_results_are_successful(self):
        first_start, first_end = self.future_interval(hour=10)
        second_start, second_end = self.future_interval(hour=11)
        third_start, third_end = self.future_interval(hour=12)
        first_slot = self.add_slot(first_start, first_end)
        second_slot = self.add_slot(second_start, second_end)
        third_slot = self.add_slot(third_start, third_end)
        other_slot = self.add_slot(first_start, first_end, teacher_id=TEACHER_TWO)
        first_id = self.add_booking(first_slot, STUDENT_ONE, "pending")
        second_id = self.add_booking(second_slot, STUDENT_ONE, "approved")
        third_id = self.add_booking(third_slot, STUDENT_ONE, "rejected")
        other_id = self.add_booking(other_slot, STUDENT_TWO, "pending", teacher_id=TEACHER_TWO)

        self.assertEqual(self.request("GET", "")[0], 401)
        status, result = self.request("GET", "", STUDENT_ONE)
        self.assertEqual(status, 200)
        self.assertEqual([item["id"] for item in result["items"]], [first_id, second_id, third_id])
        self.assertTrue(all(item["studentId"] == STUDENT_ONE for item in result["items"]))
        teacher_status, teacher_result = self.request("GET", "", TEACHER_TWO)
        self.assertEqual(teacher_status, 200)
        self.assertEqual([item["id"] for item in teacher_result["items"]], [other_id])

        query = urlencode({
            "from": "2035-01-02T15:00:00+04:00",
            "to": "2035-01-02T16:00:00+04:00",
            "status": "approved",
        })
        filtered_status, filtered = self.request("GET", "?" + query, STUDENT_ONE)
        self.assertEqual(filtered_status, 200)
        self.assertEqual([item["id"] for item in filtered["items"]], [second_id])
        empty_status, empty = self.request("GET", "?status=cancelled", STUDENT_ONE)
        self.assertEqual((empty_status, empty), (200, {"items": []}))

    def test_list_filters_use_half_open_boundaries_and_validate_inputs(self):
        first_start, first_end = self.future_interval(hour=10)
        second_start, second_end = self.future_interval(hour=11)
        first_slot = self.add_slot(first_start, first_end)
        second_slot = self.add_slot(second_start, second_end)
        self.add_booking(first_slot, STUDENT_ONE)
        second_id = self.add_booking(second_slot, STUDENT_ONE)

        query = urlencode({
            "from": "2035-01-02T11:00:00Z",
            "to": "2035-01-02T12:00:00Z",
        })
        status, result = self.request("GET", "?" + query, STUDENT_ONE)
        self.assertEqual(status, 200)
        self.assertEqual([item["id"] for item in result["items"]], [second_id])
        for invalid_query in (
            "?from=2035-01-02T11%3A00%3A00",
            "?from=2035-01-02T12%3A00%3A00Z&to=2035-01-02T11%3A00%3A00Z",
            "?status=unknown",
            "?studentId=" + STUDENT_TWO,
            "?status=pending&status=approved",
        ):
            with self.subTest(query=invalid_query):
                self.assertEqual(self.request("GET", invalid_query, STUDENT_ONE)[0], 400)

    def test_list_is_capped_at_200_for_the_authenticated_participant(self):
        first = datetime(2035, 1, 2, 10, tzinfo=timezone.utc)
        with closing(server.connect_database()) as db, db:
            for index in range(201):
                start = first + timedelta(days=index)
                end = start + timedelta(hours=1)
                slot_id = str(uuid4())
                booking_id = str(uuid4())
                db.execute(
                    """
                    INSERT INTO availability (id, teacher_id, start_time, end_time)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        slot_id,
                        TEACHER_ONE,
                        server.utc_storage(start),
                        server.utc_storage(end),
                    ),
                )
                db.execute(
                    """
                    INSERT INTO bookings
                        (id, teacher_id, student_id, availability_id, start_time, end_time, status)
                    VALUES (?, ?, ?, ?, ?, ?, 'pending')
                    """,
                    (
                        booking_id,
                        TEACHER_ONE,
                        STUDENT_ONE,
                        slot_id,
                        server.utc_storage(start),
                        server.utc_storage(end),
                    ),
                )

        status, result = self.request("GET", "", STUDENT_ONE)
        self.assertEqual(status, 200)
        self.assertEqual(len(result["items"]), 200)
        self.assertEqual(result["items"][0]["startTime"], server.utc_storage(first))

    def test_teacher_can_approve_or_reject_only_own_pending_bookings(self):
        start, end = self.future_interval()
        approve_slot = self.add_slot(start, end)
        reject_slot = self.add_slot(*self.future_interval(day=3))
        approve_id = self.add_booking(approve_slot, STUDENT_ONE)
        reject_id = self.add_booking(reject_slot, STUDENT_TWO)

        approved_status, approved = self.change_status(approve_id, "approved")
        rejected_status, rejected = self.change_status(reject_id, "rejected")
        self.assertEqual(approved_status, 200)
        self.assertEqual(approved["status"], "approved")
        self.assertEqual(rejected_status, 200)
        self.assertEqual(rejected["status"], "rejected")
        self.assertEqual(self.change_status(reject_id, "approved")[0], 409)

        repeated_status, repeated = self.request(
            "POST", "", STUDENT_TWO, {"availabilityId": reject_slot}
        )
        self.assertEqual(repeated_status, 201)
        self.assertEqual(repeated["status"], "pending")

    def test_status_route_validates_input_and_hides_other_users_records(self):
        start, end = self.future_interval()
        slot_id = self.add_slot(start, end)
        booking_id = self.add_booking(slot_id, STUDENT_ONE)

        self.assertEqual(self.change_status(booking_id, "approved", actor_id=None)[0], 401)
        self.assertEqual(self.change_status(booking_id, "approved", actor_id=TEACHER_TWO)[0], 403)
        self.assertEqual(self.change_status(booking_id, "approved", actor_id=STUDENT_ONE)[0], 403)
        self.assertEqual(self.change_status(booking_id, "approved", actor_id=UNCONNECTED_STUDENT)[0], 403)
        self.assertEqual(self.change_status(str(uuid4()), "approved")[0], 404)
        self.assertEqual(self.change_status("not-a-uuid", "approved")[0], 400)
        self.assertEqual(
            self.request("PATCH", f"/{booking_id}/status", TEACHER_ONE, {"status": "unknown"})[0],
            400,
        )
        self.assertEqual(
            self.request(
                "PATCH",
                f"/{booking_id}/status",
                TEACHER_ONE,
                {"status": "approved", "teacherId": TEACHER_TWO},
            )[0],
            400,
        )

    def test_teacher_and_student_can_cancel_their_pending_and_approved_bookings(self):
        for day, (actor, initial) in enumerate(
            ((TEACHER_ONE, "pending"), (STUDENT_ONE, "approved"),
             (TEACHER_ONE, "approved"), (STUDENT_ONE, "pending")), start=2
        ):
            with self.subTest(actor=actor, initial=initial):
                slot = self.add_slot(*self.future_interval(day=day))
                booking = self.add_booking(slot, STUDENT_ONE, initial)
                status, result = self.change_status(booking, "cancelled", actor)
                self.assertEqual(status, 200)
                self.assertEqual((result["id"], result["status"]), (booking, "cancelled"))
                self.assertEqual(self.change_status(booking, "cancelled", actor)[0], 409)
                self.assertEqual(self.change_status(booking, "approved")[0], 409)
                self.assertEqual(self.request("POST", "", STUDENT_ONE, {"availabilityId": slot})[0], 201)

    def test_cancellation_requires_a_booking_participant(self):
        slot = self.add_slot(*self.future_interval())
        booking = self.add_booking(slot, STUDENT_ONE)
        for actor, expected in ((None, 401), (TEACHER_TWO, 403), (STUDENT_TWO, 403),
                                (UNCONNECTED_STUDENT, 403)):
            with self.subTest(actor=actor):
                status, _ = self.change_status(booking, "cancelled", actor)
                self.assertEqual(status, expected)
        self.assertEqual(self.change_status(booking, "cancelled", STUDENT_ONE)[0], 200)

    def test_cancellation_rejects_terminal_bookings_and_start_boundary(self):
        now = server.utc_now()
        cases = (
            ("pending", now - timedelta(microseconds=1), 409),
            ("approved", now, 409),
            ("approved", now + timedelta(microseconds=1), 200),
            ("rejected", now + timedelta(hours=1), 409),
            ("cancelled", now + timedelta(hours=2), 409),
        )
        for initial, start, expected in cases:
            with self.subTest(initial=initial, start=start):
                slot = self.add_slot(start, start + timedelta(hours=1))
                booking = self.add_booking(slot, STUDENT_ONE, initial)
                status, result = self.change_status(booking, "cancelled", STUDENT_ONE)
                self.assertEqual(status, expected)
                if expected == 409:
                    self.assertEqual(result["code"], "conflict")
                with closing(server.connect_database()) as db:
                    state = db.execute("SELECT status FROM bookings WHERE id = ?", (booking,)).fetchone()
                self.assertEqual(state["status"], initial if expected == 409 else "cancelled")

    def test_approval_rechecks_live_slot_and_half_open_teacher_conflicts(self):
        start, end = self.future_interval()
        approved_slot = self.add_slot(start, end)
        overlap_slot = self.add_slot(
            start + timedelta(minutes=30), end + timedelta(minutes=30)
        )
        adjacent_slot = self.add_slot(end, end + timedelta(hours=1))
        self.add_booking(approved_slot, STUDENT_TWO, "approved")
        overlapping_id = self.add_booking(overlap_slot, STUDENT_ONE)
        adjacent_id = self.add_booking(adjacent_slot, STUDENT_ONE)

        self.assertEqual(self.change_status(overlapping_id, "approved")[0], 409)
        adjacent_status, adjacent = self.change_status(adjacent_id, "approved")
        self.assertEqual(adjacent_status, 200)
        self.assertEqual(adjacent["status"], "approved")

        removed_slot = self.add_slot(*self.future_interval(day=5))
        removed_id = self.add_booking(removed_slot, STUDENT_ONE)
        with closing(server.connect_database()) as db, db:
            db.execute(
                "UPDATE availability SET deleted_at = ? WHERE id = ?",
                (server.utc_storage(server.utc_now()), removed_slot),
            )
        self.assertEqual(self.change_status(removed_id, "approved")[0], 409)

    def test_racing_conflicting_approvals_allow_only_one_success(self):
        start, end = self.future_interval()
        shared_slot = self.add_slot(start, end)
        first_id = self.add_booking(shared_slot, STUDENT_ONE)
        second_id = self.add_booking(shared_slot, STUDENT_TWO)
        barrier = Barrier(2, timeout=5)

        def approve(booking_id):
            barrier.wait()
            return self.change_status(booking_id, "approved")[0]

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(approve, (first_id, second_id)))

        self.assertEqual(sorted(results), [200, 409])
        with closing(server.connect_database()) as db:
            statuses = db.execute(
                "SELECT status, COUNT(*) AS count FROM bookings GROUP BY status"
            ).fetchall()
        self.assertEqual(
            {row["status"]: row["count"] for row in statuses},
            {"approved": 1, "pending": 1},
        )
