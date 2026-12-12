import unittest
from datetime import timezone

from src.server import parse_availability_filters, parse_availability_interval


class AvailabilityIntervalTests(unittest.TestCase):
    def test_converts_offset_and_preserves_fractional_precision(self):
        start, end = parse_availability_interval({
            "startTime": "2035-06-01T10:00:00.123456+03:00",
            "endTime": "2035-06-01T07:00:01Z",
        })
        self.assertEqual(start.isoformat(), "2035-06-01T07:00:00.123456+00:00")
        self.assertEqual(end.tzinfo, timezone.utc)

    def test_rejects_invalid_intervals_and_unexpected_fields(self):
        valid = {"startTime": "2035-06-01T07:00:00Z", "endTime": "2035-06-01T08:00:00Z"}
        for change in (
            {"startTime": "2035-06-01T07:00:00"},
            {"startTime": "2035-02-30T07:00:00Z"},
            {"startTime": "2035-06-01T07:00:00+02:99"},
            {"startTime": "0001-01-01T00:00:00+01:00"},
            {"startTime": None},
            {"endTime": "2035-06-01T08:00:00+01:00"},
            {"endTime": "2035-06-01T06:00:00Z"},
            {"teacherId": "client-selected-owner"},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                parse_availability_interval(dict(valid, **change))

    def test_parses_uuid_and_normalizes_offset_aware_filters(self):
        teacher_id, start, end = parse_availability_filters(
            "teacherId=11111111-1111-4111-8111-111111111111"
            "&from=2035-06-01T10%3A00%3A00%2B03%3A00"
            "&to=2035-06-01T08%3A00%3A00Z"
        )
        self.assertEqual(teacher_id, "11111111-1111-4111-8111-111111111111")
        self.assertEqual(start.isoformat(), "2035-06-01T07:00:00+00:00")
        self.assertEqual(end.isoformat(), "2035-06-01T08:00:00+00:00")

    def test_rejects_missing_duplicate_unknown_or_invalid_filters(self):
        for query in (
            "",
            "teacherId=invalid",
            "teacherId=11111111-1111-4111-8111-111111111111&teacherId=11111111-1111-4111-8111-111111111111",
            "teacherId=11111111-1111-4111-8111-111111111111&from=2035-06-01T07%3A00%3A00",
            "teacherId=11111111-1111-4111-8111-111111111111&to=2035-02-30T07%3A00%3A00Z",
            "teacherId=11111111-1111-4111-8111-111111111111&unexpected=x",
            "teacherId=11111111-1111-4111-8111-111111111111&from=2035-06-01T08%3A00%3A00Z&to=2035-06-01T07%3A00%3A00Z",
        ):
            with self.subTest(query=query), self.assertRaises(ValueError):
                parse_availability_filters(query)
