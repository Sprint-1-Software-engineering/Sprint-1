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

## Combined candidate — 2026-12-11

Local commit `f558e6e55d7b171757a6ff54b4e39de3fa8d49e8` includes develop
`ed8647e`, #94 `7b3f08a`, #99 `3146ed8`, #104 `6449bc0`, #106
`7f8e36b`, #108 `5e23336`, and #110 `52098cd`. The three English
workspace files match #108 byte for byte. The candidate retains #106's
post-login redirect to the workspace, GET/HEAD allowlist, and path
validation. The availability tests use the production bookings schema.

Windows / Python 3.12.16: 173 discovery tests and 2 separate assignment
integration tests passed. The assignment HTTP checks cover workspace
assets, private-path rejection, and the assignment flow. Node syntax
checks passed for `src/script.js` and `src/workspace.js`.

The #106 navigation change supersedes the earlier missing-link finding.
Computer Use was unavailable for this run. The two-account browser
scenarios, including actual file download and the competing-action and
failed-refresh cases, remain unverified on this candidate. The candidate
is local. #99 was still open, so #108 keeps its current base.

## Combined-candidate browser run — 2026-12-11

Computer Use connected to the ChatGPT in-app browser on Windows. Tested
local candidate `f558e6e55d7b171757a6ff54b4e39de3fa8d49e8` with two
synthetic accounts linked during HTTP setup. Both signed in through the
normal form and landed directly in their role-specific workspace.

The teacher published four future slots. The student found and requested
all four. The stale Request lesson controls disappeared after each write
(three, two, one, zero remaining). The teacher approved two and rejected
one, then cancelled the fourth while pending. The student cancelled one
approved booking. Both calendars showed one approved, one rejected, and
two cancelled bookings after refresh.

The teacher shared a synthetic PNG with the connected student. The student
opened its details and downloaded it through the browser. The saved PNG
matched the original by SHA-256.

Browser checks still open: cancellation after the start time, competing
actions on the same booking, and a list refresh failure after a successful
write. #99 remained open during this run.

## Booking edge cases — 2026-12-11

Tested local candidate `f558e6e55d7b171757a6ff54b4e39de3fa8d49e8`
on Windows in the ChatGPT in-app browser through Computer Use. Two
synthetic bookings were seeded in a disposable SQLite database. A
temporary server wrapper outside the repository delayed the future
booking PATCH for six seconds and failed its first calendar refresh.

- Started lesson: the approved booking remained approved in the teacher
  calendar and had no Cancel booking button, before and after reload.
  A separate authenticated HTTP cancellation returned 409, and SQLite
  still held the approved status.
- Competing actions: Approve, Reject, and Cancel booking were disabled
  while approval was pending. A browser click on Reject was blocked.
  The server received exactly one PATCH for that booking.
- Refresh recovery: approval returned 200 and the next calendar GET
  returned an injected 503. The UI displayed “Booking approved. Select
  Apply filters to reload the calendar.” with no error alert. Applying
  filters again returned 200 and showed the approved booking. The
  server log showed no repeat PATCH.

All three checks passed. The test harness and fault injection were kept
outside the product code.
