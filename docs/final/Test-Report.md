# Final test report

Owner: SunsetEva (Berat Erdem Yalçın) · Issue [#123](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/123)

This report records what was actually run. The unit, integration, tooling and browser
suites are counted separately and are never added together.

## Status at a glance

| Item | State |
|---|---|
| Unit suite and 50% coverage gate on GitHub Actions | Passed, [run 51129678616](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/51129678616) |
| Integration and tooling suites | Passed locally and in the CI "full API and integration" step |
| Browser E2E against a **local process** (Windows, Chromium) | 30 of 30 passed |
| Browser E2E against the **Docker app** | **Pending.** The workflow that runs it is not pushed yet (see Blockers) |
| Re-run on the final release candidate | **Pending**, after the final merge |

## Tested commit

All numbers below were produced at code commit
`a6567987ee5142edcfe9fb5d90ac37fee763c619` (`develop` `cfa059c` plus this branch's tests).
Each report carries its own commit; `reports/<suite>/metadata.json` records it together with
the command, Python and platform, start and end time, and the result. The release-candidate
re-run will have a different SHA and will replace this section.

## Results

| Suite | Tests | Passed | Failed | Where it ran |
|---|---:|---:|---:|---|
| Unit (`tests/unit`) | 159 | 159 | 0 | CI (Ubuntu, Python 3.12.16) and local (Windows, Python 3.12.10) |
| Integration (real HTTP, temporary SQLite) | 87 | 87 | 0 | Local; the same modules also ran in CI through `unittest discover` |
| Delivery tooling (`test_delivery_tools.py`, not HTTP) | 14 | 14 | 0 | Local and CI |
| Browser E2E (Chromium) | 30 | 30 | 0 | Local process only so far |

`python -m unittest discover -s tests` finds 258 tests (159 unit + 85 HTTP + 14 tooling) and
`-p integration_assignments.py` runs 2 more; both passed in CI. Before this branch the figures were
195 and 2 (96 unit tests). The browser suite is not found by unittest discovery.

The integration suite lists these modules explicitly in `tests/run_final_tests.py`:
`test_auth_api`, `test_auth_quality`, `test_availability_api`, `test_bookings_api`,
`test_connections_api`, `test_assignments_api`, `test_invitation_journey_qa` and
`integration_assignments`.

## Unit coverage (unit tests only)

Statement coverage of `src/*.py` from `tests/unit`, the same command as the CI gate
(`python -m coverage run -m unittest discover -s tests/unit -t tests`, minimum 50%).
Integration and browser tests are not included.

| Module | Before (develop `cfa059c`, local) | After (CI, `a656798`) |
|---|---:|---:|
| `src/assignments.py` | 15.48% | 100.00% |
| `src/server.py` | 65.95% | 65.95% |
| Total | 52.58% | **74.97%** |

The 63 new tests in `tests/unit/test_assignment_decisions.py` check decisions, not lines: the
content decides the file type (PDF 1.0–1.7 and 2.0, JPEG, PNG, with colour/depth, interlace, checksum,
palette and size-bomb rules), the 10 MiB file limit and the 120/2000 character limits are inclusive,
upload framing is validated, and only the creating teacher or the recipient can read a detail or
download a file. Breaking the code 24 different ways, one change at a time, made 24 of 24 variants fail
(local check, not part of CI).

Known gap: the booking, calendar and status code in `src/server.py` (lines 312–362, 533–616, 683–844) still has
no unit tests; it is covered by the HTTP integration tests and the browser tests only.

## Browser E2E scenarios

Run against a real server and database; nothing is mocked on the success path.

| File | What it proves |
|---|---|
| `test_user_journey.py` | Registration form → sign-in form → invitation created and accepted → slot published → lesson requested → approved → assignment shared → file downloaded with an identical SHA-256 |
| `test_lessons.py` | Reject; cancel before start by student and teacher, pending and approved; started lesson cannot be cancelled (server 409 and no button); overlapping slot refused, adjacent accepted; past and backwards slots refused; second approval for the same slot refused; double actions blocked while a change is in flight; calendar refresh fails after a real approval and is recovered; publish outage leaves the form usable |
| `test_assignments.py` | PDF, PNG and JPEG downloads match byte for byte; outsider student and teacher get 403 on detail and file, anonymous and bad tokens get 401; unconnected student, unknown student and a student sender are refused; four invalid files refused in the form with nothing stored; exactly 10 MiB accepted, one byte more gets 413 |
| `test_sessions_and_invitations.py` | Wrong password, wrong role and missing role; per-account login limit (429, other account on the same address still signs in); unknown and expired sessions return to sign-in; an unfinished form is not sent after the session ended; wrong, malformed, foreign, expired, reused invitation codes; connected student cannot be invited again; invalid address blocked |

Failure injection exists only inside tests, in two places: holding one booking-status request at the browser, and
dropping the calendar-list or slot-publish request. The write itself is always real.

**Time.** The app has no test hook and gets none. The started-lesson test creates a lesson that starts 8 seconds
later and waits on the real clock (bounded at 60 s, 1.5 s margin). Two tests (expired session, expired invitation)
set the one expiry value in the app's own database to a past date through `Target.expire`, as waiting an hour or a week would.

**Do the tests fail when they should?** Ten single defects were put into the app one at a time (outsider access,
altered download bytes, started lesson cancellable, approved overlap allowed, buttons not disabled, refresh failure
unhandled, expired session accepted, expired invitation accepted, login limit bypassed, invalid image accepted).
The matching browser test failed every time. With the UI broken, `run_final_tests.py` reports `failed`, exits 1 and
keeps `trace.zip` and a screenshot per failing test. These were local checks.

## How to run

```sh
python -m pip install -r requirements-e2e.txt
python -m playwright install chromium            # add --with-deps on a fresh Linux machine
python tests/run_final_tests.py unit integration tooling e2e --output reports
bash tests/e2e/run_docker.sh reports              # Docker app in a disposable Compose project
```

`BASE_URL` (or `--base-url`) points the browser suite at a running app; without it a local `python src/server.py`
on a free port with a temporary database is used, and the report says so. The Docker script generates a project
name `tbe2e-*`, publishes the app on `127.0.0.1:$TB_E2E_PORT` (default 18080) through `tests/e2e/compose.e2e.yaml`,
and removes that project's containers and volume at the end. It never uses the developer's own project or database.
Versions: Playwright 1.66.1, pytest-playwright 0.10.0, pytest 9.2.0, Chromium only.

## Observations (not defects fixed here)

- Signing in again ends the earlier session: the login deletes all of the account's tokens. A second browser
  tab signed in as the same user is signed out at its next request. The tests avoid a second sign-in for the same
  account. Whether this is intended is for the product owner to confirm.
- The check `boundary.endswith(" ")` in `read_upload` cannot be true, because `Message.get_boundary()` strips
  trailing spaces. It is harmless: a boundary with a trailing space is simply parsed without the space.
- `scripts/check_sprint2.py` fails on a Windows machine with the Turkish default code page (`UnicodeDecodeError`,
  also on plain `develop`) and passes with `PYTHONUTF8=1`. `scripts/check_submission.py` and `check_sprint2.py`
  both pass with it on this branch. Linux CI is not affected.
- Traces keep request data, including synthetic passwords and session tokens, so the artifact is kept only for failing
  tests and uses synthetic accounts on a disposable database.

## Blockers and pending work

- `.github/workflows/final-tests.yml` is written and committed locally but could not be pushed: the account's token
  has no `workflow` scope (`refusing to allow an OAuth App to create or update workflow ... without workflow scope`).
  Until it is pushed, the Docker browser run has not happened. I did not change the account's permissions.
- Docker is not installed on the machine used for development, so `run_docker.sh` and `compose.e2e.yaml` have not run
  yet. They need Docker Compose 2.24.4 or later.
- The `BASE_URL` name and the disposable `tbe2e-*` project policy still need Berke's confirmation.
- A teammate must review the latest head of the pull request.
- Not done: other browsers, automated accessibility scan, performance and recovery measurements, SonarQube
  (Mehmet), and a jury-day rehearsal.
