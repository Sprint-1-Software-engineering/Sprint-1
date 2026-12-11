# Assignment verification — 2026-12-02

Environment: Windows NT 10.0.26300.0, Python 3.12.14, Chromium-based in-app browser, local HTTP and isolated SQLite.

The local-only candidate `8756e02` combined PR #99 at `d984051`, the PR #95 SQLite cleanup fix at `71790d7`, and PR #92 at `f5184f1`. The dependency commits were used only in the detached verification worktree.

## Automated API and repository checks

- Full Python discovery: 71 passed. The two checks in `tests/integration_assignments.py` passed separately, including real invitation-to-download HTTP traffic, unrelated-user denial, and the static asset allowlist.
- The focused connection suite passed all 13 tests in a dedicated temporary directory. It had zero entries afterward. The earlier Windows SQLite cleanup error did not recur.
- OpenAPI, Sprint 2 documentation and workspace JavaScript syntax checks passed.

## Browser verification

- A synthetic teacher created the invitation and the linked student accepted it. The teacher selected the connected student and shared a real PNG through the browser form. The user selected the file and submitted the form after the upload permission handoff.
- The student opened the assignment and downloaded the PNG. Source and downloaded SHA-256 matched: `b1ff9c8ea3a780bad09b346c423d2d0e46815926879b18e841d928376a946640`.
- A third synthetic student saw an empty assignment list. Detail and download actions from the previously opened tab were rejected after switching the browser session to that account. Both requests returned HTTP 403.
- The workspace HTML, CSS and JavaScript loaded. The successful student journey produced no captured console errors. The server logged a nonblocking favicon 404. An initial test on an alternate port hit the existing login client's port-8000 fallback, so the completed journey used the standard port.

## Remaining integration

PRs #92 and #95 remain separate dependencies. Role-aware entry from #94 was outside this candidate. The full lesson journey, accessibility and coverage were not tested.
