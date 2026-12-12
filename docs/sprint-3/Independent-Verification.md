# Sprint 3 - Unit tests and independent verification

Author: Berat Erdem Yalcin (QA). Issue: [#100](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/100).
Date of the runs: 8 December 2026. Environment: Windows 11 Home 10.0.26300, Python 3.12.10, coverage.py 7.6.12,
headless Chromium 159.0.8154.6 (Playwright). Measured base: `develop` at
[`e39dd94`](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/e39dd94b09d2fb89daa5f998bc767d98e35227eb).

This report separates four kinds of evidence: unit tests (no HTTP listener, no SQLite), integration tests (real HTTP
server and SQLite), independent probes (scripts that are not committed) and browser checks. A test count is never a
coverage percentage, and nothing below is a screen-reader, user-study or performance result.

## 1. What this change adds

67 unit tests in `tests/unit` (three files plus a helper), written against the SRS and OpenAPI, not against the code:

| File | Tests | Behaviour covered |
|---|---|---|
| `test_request_handling.py` | 21 | body parsing edge cases, POST/DELETE/GET routing, bearer header variants, session expiry boundary (AC-02.3), teacher/student decisions |
| `test_availability_handlers.py` | 29 | create/delete decisions (400, 401, 403, 404, 409, 201, 204), start equal to now (BR-04), owner taken from the session, soft delete with the server clock, active-booking guard, storage precision, date-time boundaries |
| `test_account_boundaries.py` | 17 | name 1-100 after trimming, email 254, password 12-128 characters, exact roles, login normalisation, generic 401, one session per user |
| `handler_support.py` | - | in-memory IO, fixed clock, scripted database double |

The unit tests use a scripted database double. They check the decisions the handler makes and the order of its steps;
they do not execute SQL, so SQL semantics (for example how overlap is evaluated) stay covered by the integration tests.
The sessions are simulated at the database seam so the tests keep working when PR #95 renames the internal session helper.

Mutation check (script not committed): 33 one-line defects were injected into `src/server.py` one at a time (limits off
by one, missing owner check, hard delete, wrong status filter, lost normalisation and similar). 32 were caught. The
survivor changes `content_length <= 0` to `< 0`; a zero-length body then decodes as empty JSON and gives the same result,
so it is an equivalent change, not a missed defect.

## 2. Test classification on this branch

| Kind | Tests | Files |
|---|---|---|
| Unit (no HTTP, no SQLite) | 69 | `tests/unit/*` (2 existing + 67 added) |
| Integration (HTTP server and SQLite) | 33 | `test_auth_api.py` (5), `test_auth_quality.py` (23), `test_availability_api.py` (5) |
| Delivery tooling | 14 | `test_delivery_tools.py` |
| Whole suite | 116 | `python -m unittest discover -s tests`: OK in 16.6 s |

The 116 and the earlier 42, 55 and 58 whole-suite counts are not unit coverage and are not relabelled as unit tests.

## 3. Unit coverage (statement coverage of `src/*.py`)

Type: statement coverage, unit tests only, production code in `src/`. Today `src/server.py` is the only Python file there.
Configuration: the `.coveragerc` of open PR [#97](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/97)
(`source = src`, `fail_under = 50`), which belongs to Osman Berke and is not changed here. No file is excluded.

| Run | Commit | Unit tests | Statements | Missed | Coverage | 50% gate |
|---|---|---|---|---|---|---|
| A. `develop` alone | `e39dd94` | 2 | 273 | 215 | 21.25% | fails |
| B. `develop` + this branch | `35b8382` | 69 | 273 | 35 | 87.18% | passes |
| C. #97 head + this branch (local scratch merge, not pushed) | scratch of `fe88f5f` + `35b8382` | 78 | 273 | 13 | 95.24% | passes |

Run C is a local simulation of the state after both PRs merge. #97's own claim for its head `fe88f5f` was re-run
independently and reproduced exactly: 11 unit tests, 178 of 273 statements, 65.20%, gate passes.
The GitHub Actions coverage job exists only after #97 merges; no CI coverage artifact for this branch is claimed.

Limits: statement coverage, not branch coverage. Handler tests use mocked persistence, so a high percentage shows that
decision paths were executed, not that every SQL statement is correct. The remaining misses in run B are
`connect_database` and `initialize_database` (lines 53-57, 61-62), the password helpers (98-115, covered by #97's
`test_passwords.py`), a few register/login rejection branches (300-306, 365-367, 377-383; #97's tests cover some of them) and the
`__main__` block (427-432). Front-end JavaScript has no unit tests and no coverage measurement.

## 4. Independent review of the open pull requests

Each PR was checked at its head on the date above, on the author's branch in an isolated checkout, with a temporary
database and random or fixed local port. The authors' own suites were re-run and my own probes were added. The probe
scripts are not committed. Expected values come from the SRS (AC-02 to AC-06, BR-01 to BR-12) and OpenAPI.

| PR | Head | Authors' suite re-run | My independent checks | Result |
|---|---|---|---|---|
| [#95](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/95) invitations | [`71790d7`](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/71790d7f33497182cb5c26766a4699a08f031b01) | 64 tests OK | 14 probes: contract and 7-day expiry, hashed storage, unique codes, 401/403/400 guards, wrong email and wrong role do not consume the code, length limits 16/128, expiry boundary (1 us before: 201, at expiresAt: 409), 8 simultaneous accepts (one 201, seven 409), 6 distinct codes for one pair (one relationship), isolation of lists, no secret fields, 200 cap, sorting | all pass; observations F-4, F-5 |
| [#93](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/93) login limiting | [`e6f311c`](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/e6f311cf558558ccee7ec8c81c0054e0cbfbc2ee) | 53 tests OK | 14 checks: 5 failures then 429, identical known/unknown bodies and `Retry-After`, cooldown boundary (899 s: 1, 900 s: ended), IP limit 20, case/space variants share a bucket, invalid bodies not counted, latency known vs unknown 60 ms / 60 ms, 40 parallel failures | all pass; policy observations F-2, F-3; merge effect F-1 |
| [#92](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/92) static allowlist | [`f5184f1`](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/f5184f12d085de0053ae86862512696cd11e3f99) | 51 tests OK | 15 checks with raw request lines: 7 allowlisted pages 200, 31 source/private/traversal/encoded/absolute-URI variants 404 with no file content, HEAD, query string, API paths unchanged, every file the pages reference is still served | all pass |
| [#91](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/91) form accessibility | [`39f1641`](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/39f1641ba86d79c705b17c292c42ac9984bd1997) | no tests in the PR | 14 headless Chromium checks: focus moves to the first invalid field, `aria-invalid` set and cleared, each field's `aria-describedby` resolves to a non-empty polite live region, server errors land in a focused form-level region, 409 attaches to the e-mail field, 128-character cap | all pass (DOM and focus behaviour only) |
| [#94](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/94) role-aware entry | [`23ae9e9`](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/23ae9e91367b187f9dcf4e0708b4355de3e2a7ed) | no tests in the PR | 14 headless Chromium checks: teacher and student see only their own workspace (62 differing text lines, so the Sprint 2 finding behind #61 no longer reproduces on this head), no token redirects to login, forged token is cleared, back after logout does not show a workspace, 503 shows a retry that recovers, unknown role is shown neither workspace, hostile display name rendered as text | all pass |
| [#97](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/97) coverage gate | [`fe88f5f`](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/fe88f5f22411e2be0e845ac2eb246458f1ba753f) | 11 unit tests OK, 58 mixed tests OK | numbers reproduced (section 3) | claim confirmed |
| [#99](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/99) assignments | [`3146ed8`](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/3146ed8891c7a1f5580aea63665cc7aa0474b749) | not reviewed | merge compatibility only (F-1, section 6) | not reviewed |

Assistive technology was not run: the browser checks show that the ARIA wiring and focus behave as designed, not that a
screen reader announces them. This report is not an approval of any PR and merges nothing.

## 5. Findings and decisions needed

| ID | Finding | Evidence | Suggested owner and decision |
|---|---|---|---|
| F-1 | Merging #93 breaks #97's login unit tests: `object.__new__(TutorBridgeHandler)` has no `client_address`, and #93's process-wide limiter is shared between tests. 2 of #97's 11 tests error with `AttributeError`. This branch's tests already provide the address and isolate the limiter. | Scratch merge of #93 into #97, `python -m unittest discover -s tests/unit -t tests` | Osman Berke or Mehmet: set `client_address` in the test double and give each login test a fresh `LoginAttemptLimiter` when the second of the two PRs is merged. |
| F-2 | #93: a correct password bypasses the identifier throttle and clears its counter (documented in its NFR SEC-10 text). The 5-failure limit therefore changes the response code but does not slow guessing; only the per-IP limit does. A distributed guesser is not slowed. | Probe U-03; 200 after 6 failures | Toprak with Mehmet, as part of the open policy review in #86: accept as designed or verify the identifier before answering. |
| F-3 | #93: 20 failures from one IP throttle every account from that IP for 15 minutes, valid credentials included. On a single demo machine or behind a proxy all users share one address. | Probe U-05b/U-05c | Toprak with Mehmet (#86): accept, raise the limit for the demo, or key on identifier plus IP. A process restart resets the counters. |
| F-4 | #95: connection lists are ordered by name with SQLite's binary collation: `Alpha, Zeta, alpha, beta, Cinar, Omer, Sule` (Turkish capitals after Z). BR-10 only says "sort by name". | Probe L03 | Toprak: confirm the intended ordering; a case-insensitive Turkish-aware order needs code support. |
| F-5 | #95: an invitation can be created for an e-mail with no account or for a teacher's address. The SRS does not forbid it, the backlog title says "existing student". The code is then unusable but exists for seven days. | Probe I04 | Toprak: product decision, not assumed by QA. |
| F-6 | The Windows smoke script still fails after all 17 probes pass: `check_auth_environment.py` ends with `PermissionError [WinError 32]` on `tutorbridge.db`, exit code 1, no final `Result:` line, on `develop` `e39dd94` and on the #95 head. The cause is `with sqlite3.connect(db) as connection:`, which commits but does not close the connection. This is a script clean-up problem, not an API failure, and CI on Linux is unaffected. | two local runs on the date above | Osman Berke. A small local change (`closing(...)` around both connections plus an explicit `commit()` after the token update) gave 17 passed and exit 0 in one run; it is not applied here and not claimed as fixed. |

Merge compatibility of the open heads (`git merge-tree`): conflicts in `src/server.py` between #92 and #93 and between #93
and #95; in `src/script.js` between #91 and #94; in `src/main_page.html` between #94 and #99; in
`CONTRIBUTIONS.md` between most pairs; and #92 and #93 both edit the same lines of the Sprint 2 NFR and test-plan
documents. #97 conflicts with none of them. No resolution is attempted here; the authors resolve their own conflicts.

### 5a. Status update, 8 December 2026 (after teammate review)

Sections 1 to 5 record what I found on the heads named above. This update records what happened afterwards, taken from
the PRs and from the [delivery audit](Delivery-Audit-2026-12-08.md); it is not a new test of everything.

| ID | Status on 8 December | Source |
|---|---|---|
| This branch | Reviewed and approved by Toprak Daldal, merged into `develop` at `ff32d02`. His local audit of a combined candidate (macOS, 163 tests, 63.05% unit-only coverage over `server.py` and `assignments.py`) is a different measurement from run B and C above and is not a CI result. | [#101](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/101) |
| F-1 | Open. Toprak requested the `client_address` and limiter fixture fix on #97 (Berke). Not changed by QA. | [#97 review](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/97) |
| F-2, F-3 | Product decision recorded by Toprak: limit only the attempted normalized e-mail plus client IP; other accounts on the same network stay able to sign in; an active cooldown must also block a correct password (429 with `Retry-After`). #93 has changes requested and no new head yet, so this is not implemented and I have not re-tested it. When a new head exists I will re-run my checks against these expectations: active pair cooldown and its expiry, no bypass by valid credentials, other accounts on the same IP unaffected, identical behaviour for known and unknown identifiers, thresholds unchanged. | [#93 review](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/93) |
| F-4, F-5 | Decided by Toprak: the binary name ordering stays, and an invitation may precede registration (BR-03). Recorded as accepted behaviour, not as defects. | Delivery audit |
| #95 | Approved by Mehmet Ali Demircioglu on `07e4ffa` and merged into `develop` at `ae1f8dc`. I re-ran on `07e4ffa`: the authors' suite 143 tests OK; my invitation probe 14 of 14 tests pass. The probe still reports one error in its own `tearDownClass` (Windows cannot delete its temporary `probe.db`); it is identical on `71790d7` and comes from my uncommitted script, not from #95. I did not re-run the probe on the merged `develop`. | [#95](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/95) |
| F-6 | Open as [Issue #102](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/102); the delivery audit assigns it to Berke. Not fixed at the time of writing. | Issue #102 |

Still pending for QA: re-measure unit-only coverage and obtain a CI artifact on the final integrated commit once #97 and
the remaining features are merged; re-test the scoped login limit; test cancellation and the complete lesson journey when
they exist.

## 6. Not run, not claimed

A screen reader or other assistive technology; real desktop Chrome, Firefox or Safari; the five-person usability session
and its 120-second target; performance, load and recovery targets (RPO/RTO) are still planned, not measured; hosted
deployment; branch coverage; JavaScript unit tests or front-end coverage; a review of #99's code; the live Figma file.
The 50% target is met on the measured commits above (runs B and C) and nowhere else: it is not claimed for the merged
`develop`. This branch is merged, but #97 (the coverage job) is not, so no coverage job has run on `develop` yet.

## 7. Reproduce

```sh
# After #97 is merged, requirements-tests.txt and .coveragerc exist; until then use coverage==7.6.12 and #97's .coveragerc.
python -m pip install -r requirements-tests.txt
python -m coverage run -m unittest discover -s tests/unit -t tests -v
python -m coverage report                      # enforces fail_under = 50
python -m unittest discover -s tests           # whole suite (unit + integration + tooling)
python scripts/check_sprint2.py && python scripts/check_submission.py
```
