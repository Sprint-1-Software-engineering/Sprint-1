# Sprint 3 - Availability listing

## Design and scope

`GET /api/v1/availability` requires a UUID `teacherId`; optional `from` and `to`
values must include timezone offsets. The server authenticates from the bearer token,
checks the requested teacher in the database, and authorizes only that teacher or a
student connected through `relationships`. Client-supplied roles or identities do not
grant access.

The query returns only live slots whose start is after the UTC server time. Optional
date bounds use the half-open overlap rule (`endTime > from`, `startTime < to`).
Approved bookings hide overlapping slots; pending bookings do not. Results are ordered
by `startTime` and ID and capped at 200. Invalid or missing filters return 400, an
unknown teacher returns 404, and unauthorized users receive 403. If the connection or
booking schema is not installed, the endpoint returns 503 rather than claiming an
incomplete list is valid.

## Requirement-to-evidence traceability

| Requirement | Issue | API | PR | Verification and current status |
| --- | --- | --- | --- | --- |
| FR-07; BR-04, BR-05, BR-06, BR-07, BR-10 | [US-07 / #21](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/21); [T-07 / #35](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/35) | `GET /availability` | [Draft PR #106](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/106) | `test_availability_api.py` covers roles, connection ownership, future/deleted slots, approved versus pending bookings, adjacent intervals, filters, empty results and the 200-item cap. `test_availability.py` covers UUID and date-filter parsing. Local checks pass; review and CI are pending. Integration awaits the booking schema in PR #104. |

The local API tests use temporary SQLite fixtures matching the `relationships` table
from [PR #95](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/95),
which is merged in `develop`, and the booking schema from the separate,
still-open [PR #104](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/104).
This endpoint reuses those schemas and does not reimplement connection-list or booking
APIs. Until the booking schema is integrated, it returns 503 rather than claiming an
incomplete list is valid. [PR #98](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/98)
is merged and provides the availability table and create/remove behavior.

## Checks run

- `python -m unittest discover -s tests -p 'test_availability*.py' -v` — passed, 43 tests after syncing with current `develop`.
- `python -m unittest discover -s tests/unit -t tests -p 'test_availability*.py' -v` — passed, 33 tests after syncing with current `develop`.
- `python -m unittest discover -s tests -v` — passed, 150 tests.
- `python scripts/check_submission.py` and `python scripts/check_sprint2.py` — passed.
- `git diff --check` — passed.
- Sprint 1 CI on code head `2caae82` — [passed](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/48071775839).
- Sprint 2 CI on code head `2caae82` — [passed](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/48071776077).
- Browser/UI checks and coverage measurement have not been run.
- Static delivery now uses an explicit allowlist for public HTML/CSS/JS assets; source, data and unknown paths return 404.
- Teacher/student dashboard pages now redirect unauthenticated users to login and reject a stored token whose role does not match the page.

This is Mehmet Ali Demircioğlu's API contribution for #35, not a claim that Arda's
earlier work was authored by Mehmet. GitHub's #35 assignee has not been changed.
