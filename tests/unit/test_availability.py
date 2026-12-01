import unittest
from datetime import timezone

from src.server import parse_availability_interval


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
