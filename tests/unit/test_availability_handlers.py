"""Unit tests for availability create/delete decisions (SRS AC-06, AC-08, BR-04, BR-05, BR-08).

The database is a scripted test double, so SQL semantics (for example how overlap is evaluated)
are covered by tests/test_availability_api.py, not here. These tests check the decisions the
handler makes from what the database returns, and the order of its steps.
"""
import unittest
import uuid
from datetime import timedelta
from unittest.mock import patch

from src import server

from .handler_support import BEARER, FIXED_NOW, STUDENT, TEACHER, ScriptedDatabase, make_handler, sent

SLOT_ID = "33333333-3333-4333-8333-333333333333"
OTHER_TEACHER = "44444444-4444-4444-8444-444444444444"


def iso(value):
    return value.isoformat().replace("+00:00", "Z")


def interval(start_offset, length=timedelta(hours=1)):
    start = FIXED_NOW + start_offset
    return {"startTime": iso(start), "endTime": iso(start + length)}


class CreateAvailabilityTests(unittest.TestCase):
    def create(self, body, user=TEACHER, rows=None):
        handler = make_handler(body, headers=BEARER)
        database = ScriptedDatabase(rows, user=user)
        with (patch.object(server, "connect_database", return_value=database.connection) as connect,
              patch.object(server, "utc_now", return_value=FIXED_NOW)):
            handler.create_availability()
        return handler, database, connect

    def test_student_is_403_and_nothing_is_read_or_written(self):
        handler, database, _ = self.create(interval(timedelta(days=1)), user=STUDENT)
        self.assertEqual(sent(handler, 403)["code"], "forbidden")
        self.assertEqual(database.domain_statements, [])

    def test_unknown_session_is_401_and_nothing_is_read_or_written(self):
        handler, database, _ = self.create(interval(timedelta(days=1)), user=None)
        self.assertEqual(sent(handler, 401)["code"], "unauthorized")
        self.assertEqual(database.domain_statements, [])

    def test_invalid_requests_are_400_before_any_availability_access(self):
        valid = interval(timedelta(days=1))
        bad_bodies = [None, [], "text", {}, {"startTime": valid["startTime"]},
                      dict(valid, teacherId=TEACHER["id"]),           # owner must come from the session
                      dict(valid, startTime="2030-01-02T12:00:00"),   # no offset
                      dict(valid, endTime=valid["startTime"]),        # empty interval
                      {"startTime": valid["endTime"], "endTime": valid["startTime"]}]  # reversed
        for body in bad_bodies:
            with self.subTest(body=body):
                handler, database, _ = self.create(body)
                self.assertEqual(sent(handler, 400)["code"], "invalid_input")
                self.assertEqual(database.domain_statements, [])

    def test_a_start_equal_to_now_or_in_the_past_is_400_and_one_microsecond_later_is_allowed(self):
        for offset, status in ((timedelta(days=-1), 400), (timedelta(0), 400),
                               (timedelta(microseconds=1), 201)):
            with self.subTest(offset=offset):
                body = {"startTime": (FIXED_NOW + offset).isoformat(),
                        "endTime": (FIXED_NOW + offset + timedelta(hours=1)).isoformat()}
                handler, database, _ = self.create(body)
                response = sent(handler, status)
                if status == 400:
                    self.assertEqual(response["message"], "startTime must be in the future.")
                    self.assertEqual(database.ran("INSERT"), [])

    def test_overlap_with_own_availability_is_409_and_inserts_nothing(self):
        handler, database, _ = self.create(interval(timedelta(days=1)), rows={"FROM availability": {"x": 1}})
        self.assertEqual(sent(handler, 409)["code"], "conflict")
        self.assertEqual(database.ran("INSERT"), [])

    def test_success_uses_the_session_owner_and_stores_utc_microseconds(self):
        body = {"startTime": "2030-01-02T15:00:00+03:00", "endTime": "2030-01-02T16:30:00.5+03:00"}
        handler, database, _ = self.create(body)
        created = sent(handler, 201)
        self.assertEqual(created["teacherId"], TEACHER["id"])
        self.assertEqual(created["startTime"], "2030-01-02T12:00:00.000000+00:00")
        self.assertEqual(created["endTime"], "2030-01-02T13:30:00.500000+00:00")
        self.assertEqual(str(uuid.UUID(created["id"], version=4)), created["id"])
        self.assertEqual(set(created), {"id", "teacherId", "startTime", "endTime"})
        (_, insert_params), = database.ran("INSERT")
        self.assertEqual(insert_params, (created["id"], TEACHER["id"], created["startTime"], created["endTime"]))

    def test_the_write_transaction_starts_before_the_overlap_check_and_the_insert(self):
        _, database, _ = self.create(interval(timedelta(days=1)))
        kinds = [" ".join(sql.split(" ")[:2]) for sql, _ in database.domain_statements]
        self.assertEqual(kinds[0], "BEGIN IMMEDIATE")
        self.assertLess(kinds.index("SELECT 1"), kinds.index("INSERT INTO"))

    def test_overlap_check_is_scoped_to_the_owner_and_to_undeleted_slots(self):
        _, database, _ = self.create(interval(timedelta(days=1)))
        (sql, params), = database.ran("SELECT 1 FROM availability")
        self.assertIn("teacher_id = ?", sql)
        self.assertIn("deleted_at IS NULL", sql)
        self.assertIn("start_time < ?", sql)
        self.assertIn("end_time > ?", sql)  # strict comparisons keep adjacent slots legal (BR-05)
        start, end = (FIXED_NOW + timedelta(days=1)), (FIXED_NOW + timedelta(days=1, hours=1))
        self.assertEqual(params, (TEACHER["id"], end.isoformat(timespec="microseconds"),
                                  start.isoformat(timespec="microseconds")))


class DeleteAvailabilityTests(unittest.TestCase):
    def delete(self, raw_id, user=TEACHER, rows=None, active_bookings=False):
        handler = make_handler(headers=BEARER)
        database = ScriptedDatabase(rows, user=user)
        with (patch.object(server, "connect_database", return_value=database.connection) as connect,
              patch.object(server, "has_active_bookings", return_value=active_bookings) as guard,
              patch.object(server, "utc_now", return_value=FIXED_NOW)):
            handler.delete_availability(raw_id)
        return handler, database, connect, guard

    def test_student_is_403_before_the_id_is_looked_at(self):
        handler, database, _, _ = self.delete("not-a-uuid", user=STUDENT)
        self.assertEqual(sent(handler, 403)["code"], "forbidden")
        self.assertEqual(database.domain_statements, [])

    def test_unknown_session_is_401_before_the_id_is_looked_at(self):
        handler, database, _, _ = self.delete("not-a-uuid", user=None)
        self.assertEqual(sent(handler, 401)["code"], "unauthorized")
        self.assertEqual(database.domain_statements, [])

    def test_malformed_ids_are_400_without_availability_access(self):
        valid = SLOT_ID
        for raw in ("", "not-a-uuid", valid.replace("-", ""), "{" + valid + "}", "urn:uuid:" + valid,
                    valid[:-1], valid + "0", " " + valid, "../" + valid):
            with self.subTest(raw=raw):
                handler, database, _, _ = self.delete(raw)
                self.assertEqual(sent(handler, 400)["code"], "invalid_input")
                self.assertEqual(database.domain_statements, [])

    def test_an_uppercase_uuid_is_accepted_and_looked_up_in_lowercase(self):
        handler, database, _, _ = self.delete(SLOT_ID.upper(), rows={"SELECT teacher_id": {"teacher_id": TEACHER["id"]}})
        sent(handler, 204)
        self.assertEqual(database.ran("SELECT teacher_id")[0][1], (SLOT_ID,))

    def test_unknown_slot_is_404_and_changes_nothing(self):
        handler, database, _, _ = self.delete(SLOT_ID, rows={})
        self.assertEqual(sent(handler, 404)["code"], "not_found")
        self.assertEqual(database.ran("UPDATE"), [])

    def test_another_teachers_slot_is_403_and_changes_nothing(self):
        handler, database, _, guard = self.delete(SLOT_ID, rows={"SELECT teacher_id": {"teacher_id": OTHER_TEACHER}})
        self.assertEqual(sent(handler, 403)["code"], "forbidden")
        self.assertEqual(database.ran("UPDATE"), [])
        guard.assert_not_called()  # ownership is decided before booking state is disclosed

    def test_pending_or_approved_bookings_make_it_409_and_the_slot_stays(self):
        handler, database, _, guard = self.delete(
            SLOT_ID, rows={"SELECT teacher_id": {"teacher_id": TEACHER["id"]}}, active_bookings=True)
        self.assertEqual(sent(handler, 409)["code"], "conflict")
        self.assertEqual(database.ran("UPDATE"), [])
        guard.assert_called_once()
        self.assertEqual(guard.call_args.args[1], SLOT_ID)

    def test_owner_delete_is_an_empty_204_that_soft_deletes_with_the_server_clock(self):
        handler, database, _, _ = self.delete(SLOT_ID, rows={"SELECT teacher_id": {"teacher_id": TEACHER["id"]}})
        self.assertIsNone(sent(handler, 204))
        (sql, params), = database.ran("UPDATE availability")
        self.assertIn("SET deleted_at = ?", sql)
        self.assertEqual(params, (FIXED_NOW.isoformat(timespec="microseconds"), SLOT_ID))
        self.assertEqual(database.ran("DELETE"), [])  # history stays available to terminal bookings

    def test_lookup_ignores_already_deleted_slots(self):
        _, database, _, _ = self.delete(SLOT_ID, rows={})
        (sql, _), = database.ran("SELECT teacher_id")
        self.assertIn("deleted_at IS NULL", sql)


class ActiveBookingGuardTests(unittest.TestCase):
    def test_without_a_bookings_table_there_cannot_be_active_bookings(self):
        database = ScriptedDatabase({})
        self.assertFalse(server.has_active_bookings(database.connection, SLOT_ID))
        self.assertEqual(len(database.statements), 1)  # only the table check ran

    def test_an_active_booking_row_blocks_and_only_pending_or_approved_count(self):
        database = ScriptedDatabase({"FROM sqlite_master": {"1": 1}, "FROM bookings": {"1": 1}})
        self.assertTrue(server.has_active_bookings(database.connection, SLOT_ID))
        (sql, params), = database.ran("FROM bookings")
        self.assertIn("status IN ('pending', 'approved')", sql)
        self.assertEqual(params, (SLOT_ID,))

    def test_a_bookings_table_without_matching_rows_does_not_block(self):
        database = ScriptedDatabase({"FROM sqlite_master": {"1": 1}})
        self.assertFalse(server.has_active_bookings(database.connection, SLOT_ID))


class StorageFormatTests(unittest.TestCase):
    def test_storage_strings_have_fixed_precision_so_text_order_is_chronological(self):
        whole = FIXED_NOW
        fractional = FIXED_NOW + timedelta(microseconds=5)
        self.assertEqual(server.utc_storage(whole), "2030-01-01T12:00:00.000000+00:00")
        self.assertEqual(server.utc_storage(fractional), "2030-01-01T12:00:00.000005+00:00")
        moments = [whole + timedelta(seconds=s) for s in (0, 1, 59, 3600)] + [fractional, whole - timedelta(days=400)]
        self.assertEqual(sorted(map(server.utc_storage, moments)), list(map(server.utc_storage, sorted(moments))))


class IntervalBoundaryTests(unittest.TestCase):
    base = {"startTime": "2035-06-01T07:00:00Z", "endTime": "2035-06-01T08:00:00Z"}

    def parse(self, **change):
        return server.parse_availability_interval(dict(self.base, **change))

    def test_end_must_be_strictly_after_start(self):
        with self.assertRaises(ValueError):
            self.parse(endTime="2035-06-01T07:00:00Z")
        start, end = self.parse(endTime="2035-06-01T07:00:00.000001Z")
        self.assertEqual(end - start, timedelta(microseconds=1))

    def test_equivalent_offsets_denote_the_same_instant(self):
        zulu = self.parse()
        offset = self.parse(startTime="2035-06-01T09:00:00+02:00", endTime="2035-06-01T08:00:00+00:00")
        self.assertEqual(zulu, offset)

    def test_adjacent_intervals_share_one_boundary_instant(self):
        first = self.parse()
        second = self.parse(startTime="2035-06-01T08:00:00Z", endTime="2035-06-01T09:00:00Z")
        self.assertEqual(first[1], second[0])

    def test_one_to_six_fraction_digits_are_accepted_seven_are_not(self):
        for digits in range(1, 7):
            with self.subTest(digits=digits):
                self.parse(startTime="2035-06-01T07:00:00." + "1" * digits + "Z")
        with self.assertRaises(ValueError):
            self.parse(startTime="2035-06-01T07:00:00.1234567Z")

    def test_lowercase_separator_and_zone_letters_are_accepted(self):
        self.assertEqual(self.parse(startTime="2035-06-01t07:00:00z"), self.parse())

    def test_offset_range_edges(self):
        self.parse(startTime="2035-06-01T07:00:00+23:59")
        self.parse(startTime="2035-06-01T07:00:00-23:59", endTime="2035-06-02T08:00:00Z")
        for bad in ("+24:00", "+05:60", "+5:00", "+0500", "+05"):
            with self.subTest(offset=bad), self.assertRaises(ValueError):
                self.parse(startTime="2035-06-01T07:00:00" + bad)

    def test_instants_outside_the_representable_range_are_rejected_not_raised(self):
        for field, value in (("startTime", "0001-01-01T00:00:00+01:00"), ("endTime", "9999-12-31T23:59:59-01:00")):
            with self.subTest(field=field):
                with self.assertRaises(ValueError) as context:
                    self.parse(**{field: value})
                self.assertIn("valid date-time", str(context.exception))

    def test_wrong_json_types_are_rejected(self):
        for data in (None, [], "text", 5, {"startTime": 1, "endTime": 2},
                     {"startTime": self.base["startTime"]}, {"endTime": self.base["endTime"]}):
            with self.subTest(data=data), self.assertRaises(ValueError):
                server.parse_availability_interval(data)


if __name__ == "__main__":
    unittest.main()
