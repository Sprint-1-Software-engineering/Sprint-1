# Booking API integration

This backend work implements lesson requests, teacher decisions and the participant-
scoped booking list in the combined develop-targeted [PR #104](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/104).
Requests/list ([#23](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/23),
[#37](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/37),
[#25](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/25)) and teacher
decisions ([#24](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/24),
[#38](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/38)) are separate
implementation increments combined in one develop-targeted PR because the decision branch
contains the request/list branch. It does not implement Kemal's calendar UI or Berke's
cancellation behavior.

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

The relationship table and invitation/connection API from [PR #95](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/95)
are now in `develop` (at `ae1f8dc`) and are included in this branch. Booking-specific
tests still create the exact `relationships` fixture shape; they do not claim a
combined invitation-acceptance-to-booking journey. The request route retains a
fail-closed 503 response if the connection schema is missing.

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
