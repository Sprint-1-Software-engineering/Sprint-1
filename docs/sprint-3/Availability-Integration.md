# Sprint 3 availability integration

Tasks #34/#36 add teacher-only `POST /api/v1/availability` and
`DELETE /api/v1/availability/{id}`. Both use the existing bearer session. The server
normalizes offset-aware timestamps to UTC with fixed microsecond precision. One SQLite
write transaction covers overlap detection and insert, or ownership/booking checks and removal.
Intervals are half-open. No new environment variables or runtime packages are needed.

Start from a fresh checkout with Python 3.12: run `python3.12 src/server.py` and use
`http://127.0.0.1:8000`. The server creates the availability table additively in
`data/tutorbridge.db`. Register and sign in with synthetic teacher data for local testing.
To run the focused checks:

```sh
python -m unittest discover -s tests/unit -t tests -p test_availability.py -v
python -m unittest discover -s tests -p test_availability_api.py -v
```

## Schema handoff for list and booking owners

- `availability(id, teacher_id, start_time, end_time, deleted_at)` uses UUID IDs and a
  foreign key to `users.id`. The stored UTC timestamp format is
  `2035-01-02T07:00:00.000000+00:00`. Normalize SQL comparison inputs to the same format.
- Live slot queries must filter `deleted_at IS NULL`. Removal keeps the row so terminal
  bookings can retain their slot reference while the slot is no longer visible or reservable.
- The removal guard checks `bookings(availability_id, status)` for `pending` or `approved`
  rows when that table exists. The HTTP regression uses a temporary table with that shape.
  Coordinate those columns and an index with the booking owner. Booking creation must
  check for a live slot and insert its booking in one write transaction. It must not
  read availability outside the transaction and later create a booking for a removed slot.
- When incorporating PR #95, reuse one session lookup and preserve both sets of routes
  and additive migrations. The unmerged PR touches the same server module.

Availability listing, role-specific UI and the shared booking-state router have separate
owners/dependencies. Lesson cancellation (#40) still needs the shared PATCH handler
and booking schema. Verify the exact-start boundary with that implementation.
