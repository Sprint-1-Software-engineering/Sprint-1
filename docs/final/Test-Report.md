# Final test report

Owner: SunsetEva (Berat Erdem Yalçın) · Issue [#123](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/123)

This report records what was actually run. The unit, integration, tooling and browser
suites are counted separately and are never added together.

## Status at a glance

| Item | State |
|---|---|
| Re-run on merged `develop` `de14146` (all four suites, one commit) | **Complete**: unit 159, integration 87, tooling 32, browser 34, all passed locally (Windows, local-process app); the `develop` push run [51932252974](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/51932252974) passed every step, including the Docker browser step and the one-commit verification step |
| Re-run on merged `develop` `57a1638` (all four suites, one commit) | **Complete**: unit 159, integration 87, tooling 32, browser 34, all passed in [Final tests run 51937014561](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/51937014561) (artifact downloaded and read; Docker browser step) and locally (Windows, local-process app) |
| Earlier re-run on `develop` `de14146` (before #127) | Same counts, locally and in the [develop push run 51932252974](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/51932252974) (artifact not downloaded) |
| Last pull-request run with a read artifact | [Run 51150819669](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/51150819669), head `d56060e`: 159, 87, 32 and 34 passed |
| Unit coverage gate (50%) | Passed, 74.97% |
| Browser E2E against the **Docker app** (disposable Compose project, Chromium) | 34 of 34 passed (run 51937014561) |
| Browser E2E against a local process (Windows, Chromium) | 34 of 34 passed on `57a1638` |
| Re-run on the very last release candidate | **Pending**: pull request #107 (Mehmet's student dashboard pages) is still open and changes the product; if it is merged, or Toprak tags another commit, the suites must run again on that commit |

## Tested commit

Several states were tested; each report carries its own commit in `reports/<suite>/metadata.json` (with command,
Python and platform, start and end time, result).

- **Merged `develop` `57a16383765e5f6863ac1bad46b6c5a008456c0c` (after pull requests #124, #122, #126 and #127).**
  [Final tests run 51937014561](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/51937014561), push to `develop`: the artifact shows `Pull request head: none`, so the checkout under test is this commit itself.
  Compose project `tbe2e-1798282244-20487` (disposable, removed with its volume), unit 159, integration 87, tooling 32, browser 34, all passed, summary `COMPLETE`.
  Local run on a clean checkout (Windows, Python 3.12.10, Playwright Chromium, app as a local `python src/server.py` process, because Docker is not installed
  on this machine): the same four counts, all passed, `COMPLETE`, unit coverage 74.97%.
- **Earlier `develop` `de14146cec11968439d0886279a065b7883b4282` (after #124, #122 and #126, before #127).** Same counts locally; the [push run 51932252974](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/51932252974)
  passed every step, including the Docker browser step and `--require-complete`; its artifact was not downloaded.
- **GitHub Actions, Final tests run 51150819669.** Pull request head `d56060e710dae4cba36c6199b871c50cf7a12b17`;
  the checkout under test was the merge commit `dd7c06eed8269c7bac3a6c103d52bc1ab7d50b60` (that head merged into `develop`).
  Ubuntu, Python 3.12.16, Docker Compose v5.1.3, Playwright 1.66.1 with Chromium. The Docker app ran in the
  disposable project `tbe2e-1797968205-31208` on a random host port and the browser target was `http://127.0.0.1:<that port>`.
  The summary in the artifact (`summary.txt`) reads `COMPLETE` and covers this one commit. The artifact also holds JUnit,
  metadata, `environment.txt` and the container `service.log`.
- **Earlier GitHub Actions runs.** [Run 51140689716](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/51140689716)
  (merge `69f3435`, head `8c6535b`): 159, 87, 14 and 30 passed, the first Docker browser run. [Run 51149966299](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/51149966299)
  (merge `0e07851`, head `330046d`): 159, 87, 32 and 30 passed, the first run with the one-commit summary.
- **Local, Windows.** Code commit `a6567987ee5142edcfe9fb5d90ac37fee763c619` (`develop` `cfa059c` plus this branch's tests),
  local `python src/server.py` target, Python 3.12.10.

A later re-run on a different final commit would replace this section.

## Results

| Suite | Tests | Passed | Failed | Where it ran |
|---|---:|---:|---:|---|
| Unit (`tests/unit`) | 159 | 159 | 0 | CI and local |
| Integration (real HTTP, temporary SQLite) | 87 | 87 | 0 | CI (Final tests) and local |
| Delivery tooling (`test_delivery_tools.py` 14, `test_final_runner.py` 18; not HTTP) | 32 | 32 | 0 | CI (Final tests) and local |
| Browser E2E (Chromium; 30 browser tests and 4 fixture checks without a browser) | 34 | 34 | 0 | CI against the Docker app |

`python -m unittest discover -s tests` now finds 276 tests (159 unit + 85 HTTP + 32 tooling) and
`-p integration_assignments.py` runs 2 more; 258 and 2 passed in CI before the runner checks were added, and the 276 are
the three suites in the latest run. Before this branch the figures were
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

## One commit per summary

`tests/run_final_tests.py` writes `summary.txt` for the checked-out commit only. Reports of that commit that came from separate
runs are combined; a report from another commit, from a working tree with uncommitted changes, with a failed result or
with no tests is listed under *Not evidence for this commit* and is never counted. A suite run first deletes its own
previous report, so a run that dies cannot leave an older result behind. The coverage step and the coverage figure are
checked as well: a failing step or a missing file fails the unit suite. `--require-complete` (a workflow step) exits
non-zero unless all four suites passed at this commit.

This fixes a bug found after the first Docker run: a report left in the same folder by an older commit was added to the
summary and shown under the first report's commit. `tests/test_final_runner.py` covers it, including an old-commit browser
report next to a new-commit unit report; 11 of 11 single-defect variants of the runner fail those tests (local check).

## Browser E2E scenarios

Run against a real server and database; nothing is mocked on the success path.

| File | What it proves |
|---|---|
| `test_user_journey.py` | Registration form → sign-in form → invitation created and accepted → slot published → lesson requested → approved → assignment shared → file downloaded with an identical SHA-256 |
| `test_lessons.py` | Reject; cancel before start by student and teacher, pending and approved; started lesson cannot be cancelled (server 409 and no button); overlapping slot refused, adjacent accepted; past and backwards slots refused; second approval for the same slot refused; double actions blocked while a change is in flight; calendar refresh fails after a real approval and is recovered; publish outage leaves the form usable |
| `test_assignments.py` | PDF, PNG and JPEG downloads match byte for byte; outsider student and teacher get 403 on detail and file, anonymous and bad tokens get 401; unconnected student, unknown student and a student sender are refused; four invalid files refused in the form with nothing stored; exactly 10 MiB accepted, one byte more gets 413 |
| `test_target_isolation.py` | Fixture checks without a browser: expiry edits go into the Compose container and never a host database file, even if both variables are set (review finding by Berke, fixed) |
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

## Pending work

- If another change is merged, or Toprak tags a commit other than `57a1638`, run the four suites again on that commit and update the SHA above. #127 is merged and already covered.
- Berke reviewed the Docker contract ([review on the pull request](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/124)):
  the `BASE_URL` target, the disposable `tbe2e-*` project and its volume cleanup, and the unchanged container runtime match.
  His one finding (database path taking precedence over the Compose project) is fixed in `d56060e`. He did not rerun Docker locally.
- Pull request #124 was approved by Berke and merged by Toprak on 24 December 2026; Berke's Docker-contract finding was fixed before the merge.
- Docker is not installed on the development machine, so the Docker run is evidenced by the CI runs only; it needs
  Docker Compose 2.24.4 or later.
- Not done by me: other browsers, automated accessibility scan, performance and recovery measurements, a jury-day
  rehearsal, and any check of Mehmet's SonarQube work (#122).
