# Lesson workspace verification

## Browser — 2026-12-08

On Windows, two synthetic accounts used a local candidate with #108
(`e73be31`), #104 (`6449bc0`), and #106 (`3bbb335`), with local
route conflict resolution. Both roles reached their respective dashboards
after sign-in. The workspace was opened directly from those dashboards'
browser sessions. The student saw two available slots and requested both.
The teacher approved one and rejected the other. The student calendar
showed both decisions. Cancellation returned HTTP 403 for the student
and HTTP 409 for the teacher on that candidate.

## HTTP API — 2026-12-10

Applied the booking server and test changes from #110 (`52098cd`) to
the same local candidate. On Windows with Python 3.12.16,
`python -m unittest discover -s tests -p test_bookings_api.py` passed
all 15 tests. This includes cancellation by either participant and
rejection at or after the lesson start. These are HTTP/API results.

## Remaining integration

#106 (`3e3bf83`) is draft. Its role dashboards still have no link to
the lesson workspace. Retest the full login-to-workspace path with
#94 (`7b3f08a`), the revised #106, #104, and #110 together. Browser
checks still needed include slot creation, both roles' cancellation and
calendar updates, the start-time cutoff, competing actions, failed list
refresh after a successful write, and removal of the stale request action.

#99 (`3146ed8`) is open. Retarget #108 to develop after #99 merges.
