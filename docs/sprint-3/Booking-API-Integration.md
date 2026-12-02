# Booking API integration

This backend work implements lesson requests, teacher decisions and the participant-
scoped booking list. Requests/list ([#23](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/23),
[#37](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/37),
[#25](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/25)) and teacher
decisions ([#24](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/24),
[#38](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/38)) are separate
increments. It does not implement Kemal's calendar UI or Berke's cancellation behavior.

## Persistence and dependencies

The additive `bookings` table stores a UUID, teacher/student/availability references,
copied UTC start/end timestamps and a constrained lifecycle status. Foreign keys retain
the account and availability references. Partial indexes prevent duplicate active
requests by one student for one slot and support teacher overlap checks.

Request creation uses one `BEGIN IMMEDIATE` transaction to read the live slot, verify
the teacher/student connection, check duplicate and approved-overlap conflicts, and
insert the pending booking. Pending requests do not reserve a slot. The separate
teacher-decision increment uses the same serialized-write boundary to recheck the live
slot and overlapping approved lessons before changing status.

The relationship table is defined by the still-open [PR #95](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/95)
and is not in the current `develop` schema. The request route returns a documented
503 until that migration is integrated; tests create the exact `relationships`
fixture shape and do not claim a live connection-flow integration.

## API and ownership boundary

- `POST /api/v1/bookings` accepts only `availabilityId`. The authenticated connected
  student and the slot's teacher/times are server-derived.
- `GET /api/v1/bookings` derives the participant from the session, supports offset-aware
  `from`/`to` and status filters, applies half-open interval matching, and returns at
  most 200 results ordered by start time.
- `PATCH /api/v1/bookings/{id}/status` is the shared status route. The teacher-decision
  increment owns pending-to-approved/rejected. Its transactional status helper is the
  boundary for a later cancellation implementation; participant cancellation
  under [#26](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/26)
  and [#40](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/40)
  remains Berke's work and is not claimed here.

The current conflict rule prevents overlapping approved lessons for the same teacher.
Cross-teacher student conflicts remain unresolved in SRS decision OD-06.
