# Individual Contributions

Names, IDs and responsibilities follow the team document. Only linked work is recorded as completed. An assigned Issue is not completed-work evidence.

Final preparation is indexed in [Contribution Index](docs/final/Contribution-Index.md).
Toprak took over final process/evidence preparation on 16 December; this is credited in
[Toprak's own final record](docs/final/contributions/toprakdaldal.md). Historical role
assignments and authored-work entries below are preserved.

## Mehmet Ali Demircioğlu
Student ID: 230201010 · GitHub: [@mehmetalidmrcgl-hue](https://github.com/mehmetalidmrcgl-hue)
Role: Architecture. Responsibilities: Backend & frontend; architecture and API design.
Recorded work: initial repository files, team/API drafts and license; foundation and workflow reviews.
Evidence: [initial API commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/64c108d59211a057da41a80237c72e89d48a19e7), [Issue #50](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/50), [review #43](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/43#pullrequestreview-5782968240), [review #49](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/49#pullrequestreview-5783564271), [review #51](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/51#pullrequestreview-5783740927). Early direct work has no issue-first record.

### Final - Sonar JavaScript coverage follow-up

For [#131](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/131) and [PR #132](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/132), added test-only Chromium coverage collection and LCOV conversion using Berat's existing browser tests. Tests passed at `e68ca642fc0ce0b23f9022b4374a981882669e58`; the authenticated Sonar analysis of `9c2954ea3664040aaf40d55086ee43b35a385fb1` imported LCOV and returned gate OK, with 100.0% new-code coverage. The [Sonar report](docs/final/SonarQube-and-Debt.md) records measurements and historical results. Python unit coverage remains separate.

### Sprint 2 - Architecture preparation

Prepared a technology-choice proposal, C4 context/container views, UML domain model, registration/sign-in and booking sequences, and editable Mermaid sources. These are design artifacts for review; team stack approval and implementation are not claimed. Tracking: [Issue #63](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/63). Evidence: [architecture commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/7b095a02ebfb5b32e51ccaaa4f124bb302503e52), [PR #70](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/70). Reviewed and merged through PR #70; the review is recorded in that PR.

### Sprint 2 - Architecture and auth

Prepared the architecture baseline and database-plan separation in [Architecture.md](docs/sprint-2/Architecture.md). Reconciled the local Python/SQLite implementation with the API draft and documented the random database-backed bearer token as the implemented auth choice; JWT adoption remains a separate team decision. Local HTTP API registration validation and UI password wording were corrected and focused auth regression tests were added.

Evidence: [Sprint 2 architecture and auth commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/9bb15e7) ; PR #58 is reviewed and merged into develop.

### Sprint 2 - Auth request validation

Handled malformed and negative `Content-Length` values on both registration and login without an unbounded body read. Added raw-socket regressions for both endpoints and removed the obsolete expected-failure marker. Removed the login form's contradictory 6-character password minimum; registration's existing 12-128 rule is unchanged.

Technical proposals for [Issue #75](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/75), pending team decision: associate field errors with `aria-describedby` and suitable live announcements; serve only an explicit front-end asset allowlist and test that `/server.py` and paths outside the static root return 404; and consider shared, expiring account/IP login counters with progressive delay or an agreed `429` policy while preventing permanent account lockout and username enumeration. The issue's 10-failures-per-15-minutes value remains a discussion starting point, not an accepted rule. None of these behaviors or thresholds is implemented here.

Validation on Python 3.14.5: `python -m unittest discover -s tests -v` passed (42 tests, no expected failures). These are local HTTP-handler tests with a temporary SQLite database; no browser or deployed-server test was run. Tracking: [Issue #71](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/71), [Issue #74](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/74).

### Sprint 3 - Availability listing API

Implemented and locally tested `GET /availability` for [T-07 / Issue #35](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/35) on `feature/35-availability-list-mehmet`; opened [draft PR #106](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/106). This work is mine; Arda's prior work is not reassigned or attributed to me. GitHub still lists Arda as the Issue assignee. The implementation uses stored roles and the existing #95 relationship schema, validates offset-aware filters, excludes past/deleted slots and approved overlaps, preserves pending and adjacent slots, sorts and caps results, and reports a missing booking schema explicitly. It does not duplicate #33's connection-list API or claim work from Toprak's #95. Added API/unit regressions, the [availability handover and evidence matrix](docs/sprint-3/Availability-Listing.md), and the OpenAPI dependency response.

After syncing with `develop` at `ae1f8dc`, `python -m unittest discover -s tests -p 'test_availability*.py' -v` passed (43 tests), `python -m unittest discover -s tests/unit -t tests -p 'test_availability*.py' -v` passed (33 tests), and the full `python -m unittest discover -s tests -v` suite passed (150 tests). `python scripts/check_submission.py`, `python scripts/check_sprint2.py`, and `git diff --check` also passed. Sprint 1 and Sprint 2 CI passed on code head `2caae82` ([Sprint 1](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/48071775839), [Sprint 2](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/48071776077)). The relationship schema from merged [PR #95](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/95) is available in `develop`; the booking schema remains part of open [PR #104](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/104). The list endpoint returns 503 until that schema is integrated. Full #35 acceptance, UI, independent review, browser testing, and coverage remain pending.

### Sprint 3 - Auth form validation accessibility

Under [Issue #84](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/84), associated field errors with their inputs, exposed server errors to assistive technology, updated `aria-invalid`, and focused the first invalid field. PR validation reports 42 passing unit tests, `node --check src/script.js`, `git diff --check`, and headless browser checks; no screen-reader test was performed. Evidence: [PR #91](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/91), [implementation commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/8a13833fb233a9494c184620bbdfebbd6ff312ea).

### Sprint 3 - Booking requests and listing

Under [#23](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/23) and [#37](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/37), implemented authenticated booking requests and participant-scoped `GET /bookings` with UTC/date/status filters, stable ordering and the 200-item cap. The relationships schema from PR #95 is now in `develop`; booking-specific tests still use synthetic relationship fixtures and do not claim a combined invitation-acceptance-to-booking journey. The list API is backend support for Kemal's calendar work; the UI is not complete. Validation: the request/list branch passed `python -m unittest discover -s tests -v` (57 tests). Evidence: [request/list implementation commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/dfaee277afb0396773d32980cc321ea2779542dd), [combined PR #104](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/104).

### Sprint 3 - Teacher booking decisions

Under [#24](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/24) and [#38](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/38), added the owning teacher's pending-request approve/reject API, terminal-state checks and serialized overlap revalidation so conflicting approvals cannot both succeed. Cancellation remains Berke's separate [#26](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/26)/[#40](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/40) work and is not claimed complete. The original decision branch at `4e07e1a` passed 62 tests, including 13 booking API tests. After merging latest `develop` at `ae1f8dc`, `python -m unittest discover -s tests` passed (156 tests); `python scripts/check_sprint2.py` and `git diff --check` passed. No browser journey or measured coverage is claimed. Evidence: [request/list implementation commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/dfaee277afb0396773d32980cc321ea2779542dd), [teacher-decision implementation commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/7a560edd5a16507177ed44d0885ef5e833d9cfd1), [combined PR #104](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/104).
### Sprint 3 - Login attempt limits

Updated the single-process prototype to scope temporary login throttling to the normalized-identifier/client-IP pair. The first 5 failed attempts per pair return generic 401; attempts during the following 15-minute cooldown return generic 429 with `Retry-After`, including a correct password. A successful login before cooldown clears only that pair; another account at the same IP remains eligible. This replaces the earlier global 20-failures-per-IP limit, which blocked unrelated accounts. Counters remain in memory and reset on process restart; production calibration and shared-instance enforcement remain open under Issue [#86](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/86).

Validation on 8 December 2026 after syncing current `develop`: `python -m unittest tests.test_auth_quality tests.unit.test_account_boundaries` passed (46 tests); `python -m unittest discover -s tests` passed (122 tests); `python scripts/check_sprint2.py` passed. Deterministic tests cover `Retry-After`, expiry, known/unknown-account parity, same-IP account isolation, successful-login recovery and valid credentials during an active pair cooldown. No browser result or coverage percentage is claimed. Evidence: [PR #93](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/93).

### Sprint 3 - Static asset allowlist

Under [Issue #85](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/85), restricted static responses to an explicit frontend asset allowlist while returning 404 for server source, private/runtime files, and traversal paths. PR validation reports 44 passing unit tests, `python scripts/check_sprint2.py`, `git diff --check`, and HTTP regressions for allowed and denied paths. Evidence: [PR #92](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/92), [implementation commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/dc5a585bd58416d4749d0623311545a24ac091ac).

### Sprint 2 - Runtime role-aware entry

Connected the signed-in profile to role-specific entry: student accounts retain the sample student dashboard, while teacher accounts see a separate profile-only workspace that states which domain workflows are unavailable. Direct unauthenticated dashboard access returns to sign-in; profile load errors offer retry. Also fixed a registration checkbox validation handler error found during browser verification. This completes the runtime role-routing gap tracked by [T-02 / #30](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/30) and [T-15 / #61](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/61); it does not implement connection, availability, booking or assignment workflows.

Validation after refreshing from `develop` at `ae1f8dc` on 8 December 2026: `python -m unittest discover -s tests` passed (143 tests), `python scripts/check_sprint2.py`, `node --check src/script.js`, and `git diff --check` passed. Existing headless Chromium registration/login/profile-routing checks for synthetic teacher/student accounts remain applicable; no new browser run was made for this sync. Evidence: [PR #94](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/94), [implementation commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/3c7472c57fd9e3b297c3ac03cb370de6e1f16dd3).

## Toprak Daldal
Student ID: 260201315 · GitHub: [@toprakdaldal](https://github.com/toprakdaldal)
Role: Product. Responsibilities: Backend & frontend; scope and backlog.
Recorded work: student-ID fixes, document separation, proposal, API/backlog/workflow preparation and this concise revision. Incorporated the team's reported 3 November tutor conversation into the proposal; no individual interviewer is attributed here.
Evidence: [Issue #1](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/1), [#3](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/3), [#5](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/5), [#52](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/52); [ID-fix commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/253ca8428f853da3a712d7ebd397558c0d7b0f18); [foundation PR #43](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/43) and [release PR #48](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/48). Latest revision commits are linked from Issue #52.

### Sprint 2 - Requirements preparation

Prepared the detailed SRS, refined the existing backlog and added a stakeholder-validation guide under [Issue #59](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/59). Linked the proposed own-profile behavior through [US-15 / #60](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/60) and [T-15 / #61](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/61). Estimates remain initial; implementation acceptance and new user feedback are not claimed. Evidence: [requirements commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/182354e69448c3bc713e3d6bd80c207d48f29e83), [PR #62](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/62). Structural/API/link checks passed; the reviewed requirements change was merged through PR #62. Implementation acceptance remains separate. The 39 live backlog records were synchronized and verified against the same SRS baseline; implementation acceptance remains open.

### Sprint 2 - Figma completion, 23 November 2026

Added 25 editable entry, recovery and calendar frames in the shared Figma design; connected the new routes, preserved original journeys, exported 29 PNGs and a local Figma backup, and updated the transition and verification records. Used computer assistance on Toprak's account. Actual clicked paths and limits are recorded in the [UI/UX handoff](docs/sprint-2/UI-UX.md). Tracking: [Issue #66](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/66), [PR #69](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/69). This extends Kemal's initial design and does not attribute these additions to Kemal. Latest authored commit is linked in PR #69; Mehmet reviewed and merged the follow-up.

### Sprint 2 - Process and traceability handover

Prepared [Team and Process](docs/sprint-2/Team-and-Process.md) and [Traceability](docs/sprint-2/Traceability.md) on 24 November 2026 under [#81](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/81). Linked all 15 functional and 28 quality requirements to existing artifacts and evidence; updated stale integration notes and navigation. Toprak authored this handed-over documentation with computer assistance. No work or approval is attributed to an unavailable teammate. This does not reassign future implementation Issues. Berke approved the latest push and PR #82 was merged into develop at 14974d7. Final release gates remain separate. Evidence: [authored commit 76d93b9](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/76d93b994ccfa3784e61f5e793f04f49041dd16f), [PR #82](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/82).

### Sprint 2 - Final delivery preparation

Refreshed integrated run instructions and release evidence under [Issue #83](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/83), aligned the architecture booking-state term with the existing API/SRS, and recorded Toprak's explicit planned-target and Sprint 3 scope decisions of 24 November 2026. No unexecuted user study, hosted deployment, coverage or teammate approval is claimed. Evidence: [PR #87](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/87), [authored commit 8e44cff](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/8e44cffe12c3ea8561e87a5baf93a1a5a261fb5a). Independent review and release integration remain pending.

### Sprint 2 - Final QA fixture correction

Under [Issue #89](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/89), reproduced a local connection reset in the eight-client registration race and increased only the temporary QA server's accept backlog from five to 32. The application and all outcome assertions are unchanged. Three isolated race repeats, the 23-test QA suite and all 42 tests passed after correction. Updated final access verification: Figma source/launcher opened unsigned-in; evaluator Read invitations sent with Toprak's explicit authorization, acceptance pending. The new correction requires independent review before release.

### Sprint 3 - Invitations and initial delivery plan

Implemented teacher-created, email-bound invitations, atomic single-use acceptance and role-scoped
connection lists. Shared registration/invitation email validation and added SQLite schema tables.
Prepared the December 14 delivery plan from the Teams announcement and semester specification.
Added 11 HTTP/SQLite integration tests and two validation unit tests; the full local suite passed
55 tests on macOS / Python 3.14.5. UI integration and measured unit coverage remain pending.

Evidence: [task #31](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/31),
[task #32](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/32),
[implementation commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/242c47a),
[PR #95](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/95).
Status: open for peer review; not yet merged into develop. This work is credited to Toprak.

Follow-up: independently reviewed Berke's [PR #98](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/98)
with 49 passing local tests, approved its final head and merged it. Integrated develop into
PR #95, resolved shared session/routing/schema conflicts while retaining Berke's authored
history, and extended the HTTP journey to exercise invitations and availability together.
The combined suite passed 62 tests. This is integration/review work, not authorship of
Berke's availability feature; unit coverage is still below the Sprint 3 target.

On 2 December, explicitly closed auth database handles after transaction completion and
added two isolated lifecycle tests following Kemal's Windows integration-cleanup report.
The local suite passed 64 tests; Windows re-verification remains pending. The change is
part of PR #95 and preserves the transaction and authentication rules.

On 8 December added 12 isolated invitation/connection decision tests, retained the earlier
session helper name as a compatibility guard, and made auth lifecycle test doubles ready
for the login limiter. The own-branch suite passed 76 tests. Reviewed #91/#92/#94/#101 and
recorded the scoped-login product decision and remaining owner actions in the
[delivery audit](docs/sprint-3/Delivery-Audit-2026-12-08.md). The 163-test / 63.05% combined
result is local-only and includes an explicit test-fixture patch for Berke; no teammate's
implementation or final MVP acceptance is credited to Toprak by that result. After merging
reviewed QA PR #101 through develop into #95, the own-branch suite passed 143 tests.

### Sprint 3 - Final integration, 11 December 2026

Combined the existing team branches with merge commits, preserved original author history,
resolved API and workspace conflicts, retained Kemal's English workspace, and joined the
unit coverage, Windows smoke and independent QA checks. The integration report distinguishes
Kemal's Windows browser results from Toprak's checks on this candidate. No teammate's
implementation is claimed as Toprak's work. The integration PR requires teammate review
before release; see [integration status](docs/sprint-3/Integration-and-Submission.md).

## Berat Erdem Yalçın
Student ID: 220201052 · GitHub: [@SunsetEva](https://github.com/SunsetEva)
Role: Quality. Responsibilities: Backend & testing; QA and acceptance criteria.
Recorded work: Reviewed the API response codes against backlog stories US-10, US-13 and US-14. Added a consistency note covering booking conflicts, unauthorized assignment access, oversized files and unsupported file types. This was a document review; application behavior was not tested.
Evidence: [Issue #44](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/44), [Pull Request #54](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/54), [API review commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/2286df1).

### Sprint 2 - Quality, NFR and verification

Authored the [NFR and quality measures](docs/sprint-2/NFR-and-Quality-Measures.md) and the [review and test plan](docs/sprint-2/Review-and-Test-Plan.md), added a repeatable auth API test suite ([tests/test_auth_quality.py](tests/test_auth_quality.py)) and a latency baseline script ([scripts/measure_auth_latency.py](scripts/measure_auth_latency.py)). Performance, usability, brute-force and recovery thresholds are QA proposals that the team has not accepted.

Actual local checks on 23 November 2026 against `develop` at `ec696e3`: 23 auth tests (22 pass, 1 expected failure for a known defect); an exploratory run of 77 checks (66 pass, 1 fail, 10 observations); and a re-test showing that 14 of the 15 checks that failed on the PR #58 snapshot now pass. These are local API checks, plus a headless Chromium run (Playwright) of the login and registration pages, dashboards, Tab order and focus; the browser scripts are not committed. They are not results from a real desktop browser, a screen reader, the live Figma file, an end-to-end run or coverage, and the connection, lesson and assignment cases are planned only. The browser run confirmed that a teacher and a student land on the same student dashboard (role routing, #61) and that form errors are not announced (#75), and it passed the login-message re-test, so Issue #74 was closed. Defects and findings recorded: [Issue #71](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/71) (Content-Length handling), [#74](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/74) (login password message), [#75](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/75) (proposals for a team decision), [#76](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/76) (Figma exports) and a [QA note on #61](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/61#issuecomment-7111192118) about role routing. The Figma review used the repository's PNG exports (10 of 37 viewed, all hash-compared) and the text strings of the local `.fig` backup; the live Figma file was not opened. Tracking: [Issue #72](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/72). Evidence: [PR #73](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/73) and its [authored commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/4d06c3f). PR #73 was approved by Mehmet Ali Demircioğlu and merged into `develop` by him on 23 November 2026 (merge commit [67e3ebf](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/67e3ebf67cbad5d3579907e5521328e9f137bb99)). Reviews requested from Toprak Daldal and Osman Berke Özdemir have not been recorded. Follow-up documentation update: [PR #77](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/77), approved and merged by Mehmet Ali Demircioğlu (merge commit [b604669](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/b604669650a299a733f0ccde58d96318229961b7)). After PR #79 fixed #71, QA repeated the checks at `7fccc47`: 23 auth tests all pass, the 77 exploratory checks give 67 pass and 0 fail, and the CI log of that commit ([Sprint 2 validation run 45250755596](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/45250755596), commit [7fccc47](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/7fccc473ad1647a880125de14c4a5c01b19e2f04)) lists all 23 QA tests as passing; Issue #71 was re-tested and closed. A further documentation update, [PR #80](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/80), records these re-test results; Toprak reviewed its final push and it was merged at 1897f24.

### Sprint 3 - Unit tests and independent verification

Under [Issue #100](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/100), added 67 unit tests in `tests/unit` (request parsing and routing, session and role decisions, availability create/delete decisions and interval boundaries, account input limits, login behavior) with in-memory IO, a fixed clock and a scripted database double; no HTTP listener or SQLite is used. Expected values follow the SRS and OpenAPI. A mutation check (33 injected defects, 32 caught; the survivor is an equivalent change) is described in [the report](docs/sprint-3/Independent-Verification.md). Measured locally on 8 December 2026 with the `.coveragerc` of open PR #97 (statement coverage of `src/server.py`; Osman Berke owns the CI and coverage configuration and it is not changed here): `develop` alone 2 unit tests and 21.25%; with this branch 69 unit tests and 87.18%; a local simulation with #97 gives 78 unit tests and 95.24%. The 50% gate is met on those measured commits only; no CI coverage artifact is claimed yet. The 116-test whole suite includes integration and tooling tests and is not unit coverage. I also reviewed the open heads of PRs #91, #92, #93, #94, #95 and #97 with their authors' suites, independent API probes and headless-Chromium checks (probe scripts not committed) and recorded the findings and decisions for Toprak in the report. This is not an approval or merge of anyone's PR; no screen reader, real desktop browser, user study or performance run was done. The 13 tests of PR #95 (11 HTTP/SQLite and 2 e-mail unit tests) are Toprak's and are not counted here. Commits: [3644fc7](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/3644fc79a998fbc7a042965c024b394594f781cc), [a69008a](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/a69008aeff9e97c8ca66a3d74932532daebfb566), [2864525](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/2864525bbf21fa48774870c648a003419aa1cc37), [e9a3121](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/e9a31215501c9f90648d26f87e3f1829a7385e80) and [35b8382](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/35b83822b5b0768ed2577fd65322c1ee9f00dcd3). Pull request: [PR #101](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/101), approved by Toprak Daldal and merged into `develop` by him on 8 December 2026 (merge commit [ff32d02](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/ff32d02fb7d18b3090535f1197a249b3f0d2edaa)); Osman Berke Ozdemir did not review it. The [report](docs/sprint-3/Independent-Verification.md) now has a status update (section 5a) with the later team decisions. Findings are posted as comments on [#93](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/93#issuecomment-7513766192), [#95](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/95#issuecomment-7513767030) and [#97](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/97#issuecomment-7513767828), and the Windows smoke-script defect is tracked in [Issue #102](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/102).

## Osman Berke Özdemir
Student ID: 220205017 · GitHub: [@makucheez](https://github.com/makucheez)
Role: DevOps. Responsibilities: Backend; repository workflow and deployment plan.
Recorded work: release review, [PR #48 approval](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/48#pullrequestreview-5783969155). Reviewed the main and develop branch protection settings and added a status note to Git-Flow-Workflow.md. This was a settings and document review; no settings were changed.
Evidence: [Issue #45](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/45), [Pull Request #55](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/55), [branch protection commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/b2f7482).


### Sprint 3 - Unit coverage pipeline

Configured a unit-only production coverage job with an enforced 50% minimum and XML, HTML and text reports. Added the initial password-helper unit cases. The [initial CI run](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/46656604341) for [implementation commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/51567ab7feabc65e22aed65c5487ff695646cedb) measured 23.63% of production Python statements, failed the gate and uploaded the reports. Application integration remains a separate check. See [reproduction instructions](docs/sprint-3/Unit-Coverage.md), [Issue #96](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/96) and [PR #97](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/97).

After PR #98 merged, synced the coverage branch with develop and added seven isolated account-handler unit tests. Local Python 3.12 verification measured 65.20% (178 of 273 production statements) from 11 unit tests. See [PR #97 checks](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/97/checks) for the candidate's independent CI evidence.

### Sprint 2 - DevOps and delivery preparation

Authored the English local-development runbook, deployment/recovery handoff, submission gates and prepared release description; added Sprint 2 structural/hygiene CI, isolated auth environment smoke and exact-commit local packaging tooling. Preserved the existing Sprint 1 checks context and branch protections. Removed an empty tracked .env and documented that the prototype reads no environment settings.

Historical 19 November local checks: 15 PR #58 reference environment/auth checks passed; two additional input acceptance probes failed (invalid email and null name). Synthetic SQLite backup/restore rehearsal passed. These are not full browser, product acceptance or coverage results. No independent teammate reproduction, release merge/tag or final submission is claimed. Details: [verification report](docs/sprint-2/Verification-Report.md). Tracking: [Issue #63](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/63). Published evidence: [implementation commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/7b5cea90befd2336eaac6358c2eae4a07f1fb0e8), [PR #64](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/64), [Sprint 1 CI](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/44579543261), [Sprint 2 CI](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/44579543410). These runs tested that implementation SHA; the CI reference auth source is explicitly the unmerged PR #58 SHA. Historical review state is preserved; the later CI/delivery evidence update was reviewed and merged through PR #78.

### Sprint 2 - CI and delivery evidence refresh, 23 November 2026

Updated the CI step label to reflect auth API, QA and delivery tooling discovery. Verified the [develop CI log](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/45244237148/job/137936712817): 42 cases ran, with 41 passes and one expected failure tied to [#71](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/71). Updated the [submission checklist](docs/sprint-2/Submission-Checklist.md) and [verification report](docs/sprint-2/Verification-Report.md) with merged artifact evidence, pending reviews and delivery decisions. Tracking: [#63](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/63).

### Sprint 3 - Teacher availability

Implemented teacher availability publishing and removal with UTC normalization, transactional overlap checks and a deletion guard for pending/approved bookings. Added two pure unit cases and five HTTP/SQLite integration cases. The [availability source and schema handoff](docs/sprint-3/Availability-Integration.md) describes the booking dependency and the temporary booking fixture. The full 49-test suite and 15-check auth smoke passed in [CI](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/46657031516) for [implementation commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/b4969fe93b993dae52f22a94f1e5be9a89d434c9). Tasks [#34](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/34) and [#36](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/36), [PR #98](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/98). Cancellation [#40](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/40) depends on the shared booking status handler and schema.

## Kemal Efe Bilgisiçok
Student ID: 230201066 · GitHub: [@kbilgisicok](https://github.com/kbilgisicok)
Role: Implementation. Responsibilities: Frontend & testing; integration and assignment screens.
Assigned work: diagram and user-flow review, [Issue #46](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/46).

### Sprint 2 - Teacher and student UI/UX

Created the [Figma design](https://www.figma.com/design/sUCAuJ5j1WEXdGBJKSc8QJ) and clickable teacher/student prototype, authored the [UI/UX handoff](docs/sprint-2/UI-UX.md), and documented [screen transitions](docs/sprint-2/ui-ux/Screen-Flows.md). Tracking: [Issue #66](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/66). Initial delivery: [PR #67](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/67), [handoff commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/f735d3a0ae26a13a0baf00b3f6ab5192042f8d3f) and [transitions and export commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/19c31c9b9b8c1b8efff2a15c51ca71eba3a908e5). The follow-up adds invitation, lesson and homework decision diagrams, seven Figma PNGs and an updated review handoff. Mehmet approved the initial PR snapshot. Toprak authored the completion in PR #69; independent review and merge are recorded there.

### Sprint 3 - Assignment sharing and workspace

Implemented assignment upload, list, details and protected download for [#41](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/41) and [#42](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/42), and a profile-aware workspace that calls the connection, assignment and lesson APIs. See [PR #99](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/99), API commit `7e52c6c` and workspace commit `bb892d7`.

Addressed review findings with bounded PNG scanline validation, a shared session guard on the combined candidate and exact workspace asset routes. The temporary candidate with [#95](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/95) and [#92](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/92) passed real HTTP invitation-to-download and public asset checks. Both dependencies remain separate. Lesson browser flows and coverage were not measured.

### Sprint 3 - Lesson workspace and browser verification

Added booking controls and the dated combined-candidate browser evidence in
[PR #108](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/108).
The final record at [299c3ed](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/299c3ed12920dd20053fe5273b0da2e70fc03f5c)
reports both-role lesson decisions and cancellation, browser download hash matching,
start-time cancellation rejection, competing actions and refresh failure recovery on
local candidate `f558e6e`. This is Kemal's reported Windows run, not a claim that the
same run was independently repeated by every reviewer.

## Arda Demir
Student ID: 230201033 · GitHub: [@ardmr26](https://github.com/ardmr26)
Role: Process. Responsibilities: Frontend; sprint tracking and contribution records.
Assigned work: RACI and backlog readiness, [Issue #47](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/47). Completed authored-work evidence is not linked yet.

Each member adds their own actual work and links before submission. Review contributions and authored work are recorded separately.
