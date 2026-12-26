# Product-owner acceptance record — 26 December 2026

Owner/account: Toprak Daldal / `toprakdaldal`, computer-assisted execution. Tracking: [#114](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/114), [#128](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/128). Record generated: 2026-12-26T11:06:37+00:00.

## Sources and environment

- Initial manual and HTTP source: `57a16383765e5f6863ac1bad46b6c5a008456c0c` (PR #127 merged).
- Calendar correction and complete local test source: `80773005b661fe565f78d4ae50c408be5af70846`. The later documentation commit is not a claim that this earlier run used its SHA.
- macOS host; Python 3.14.5. Local process bound only to `127.0.0.1:18765`, with a disposable SQLite file outside the repository. **Docker was not installed on this host.** No local container or image ID is claimed.
- Manual browser interaction used Computer Use in the in-app browser. Teacher used `127.0.0.1`, student used `localhost` so their same-origin localStorage sessions remained separate. Both names reached the same local server/database. Only synthetic `example.test` accounts/files were used.
- Start: `TUTORBRIDGE_HOST=127.0.0.1 TUTORBRIDGE_PORT=18765 TUTORBRIDGE_DATABASE_PATH=/private/tmp/tutorbridge-final-acceptance/acceptance.sqlite3 python -u src/server.py`. Manual session began at 2026-12-26T10:52Z.

## Observed manual journeys

| Check | Observed result |
| --- | --- |
| Teacher and student registration through the real forms | Both created; registration redirected to sign-in. |
| Role boundary and ordinary sign-in | A teacher choosing student was refused; correct role opened the teacher workspace. Student ordinary sign-in opened student controls. |
| Invitation and relationship | Teacher generated a code for the student; student accepted it. Both connection lists showed the intended counterpart. Reusing the code was refused. Codes are not reproduced in this report. |
| Availability and requests | Teacher published two future non-overlapping slots. Student saw their local displayed times, requested both, and each Request lesson button disappeared after its successful request. |
| Decisions and calendars | Teacher approved one request and rejected the other; student saw approved/rejected. Student cancelled the approved future lesson; both calendars showed cancelled/rejected afterwards. |
| Empty filters | A pending filter with no pending bookings showed No lessons match these filters. |
| Clear filters | Failed on 57a1638: controls reset but the old filtered result remained. Fixed and retested through Computer Use: one Clear filters click restored the cancelled/rejected rows without Apply filters. |
| Assignment | Teacher shared a generated 69-byte PNG with a title/instructions; student saw the item and correct detail and downloaded it through the real browser. |
| File integrity | Source and browser-saved file SHA-256 both `973bd932dd5d4b16546af684fabb647fdde1333c3abea8d10257905b6266c020`. |
| Browser errors | No error-level browser console entries were observed in either role's final workspace inspection. This is not a network/accessibility audit. |

## Independent HTTP boundaries

Eleven real HTTP checks passed on the same disposable application/database: an unrelated authenticated student received 403 for both private detail and file; an anonymous caller received 401 for both; the unrelated student's list omitted the assignment. GET and HEAD each returned 404 for `/server.py`, `/assignments.py` and a database traversal target. Forbidden response bodies did not contain the assignment title. See [sanitized results](reports/acceptance-http-57a1638.json). Account setup for the outsider used the real API; it was not a third manual registration claim.

## Automated results and exact scope

On clean source `80773005b661fe565f78d4ae50c408be5af70846`, `python tests/run_final_tests.py unit integration tooling e2e --require-complete --output reports` passed all four suites:

| Suite | Passed | Scope |
| --- | ---: | --- |
| Unit | 159 | Python production modules only; 74.97% statement coverage. |
| Integration | 87 | Real HTTP, temporary databases. |
| Tooling | 32 | Delivery scripts and report-isolation checks. |
| E2E group | 35 | 31 Chromium browser tests plus 4 fixture checks; local Python target, not Docker. |

See [machine-readable summary](reports/acceptance-suite-summary.json). The new clear-filter regression failed on the original implementation because the empty-calendar message remained, and passed after deferring requestSubmit until native reset defaults had applied. Both date and status filters are covered. The change does not add a backend/test endpoint or replay a booking write.

Independent checks before this JS correction also passed 159 unit tests and 276 unittest-discovery tests. These overlapping totals are not added to the four suites above.

## Existing same-baseline Docker evidence

For source `57a1638`, [Final tests run 51937014561](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/51937014561) has JUnit/metadata for unit 159, integration 87, tooling 32, and E2E group 34 (30 browser + 4 fixture checks). Its four metadata files all identify the same full source revision, and its summary is COMPLETE. Docker Compose v5.1.3 used a disposable project and host port 50877. [Docker startup/persistence/recovery run 51937014565](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/51937014565) also passed.

[Berke's two-port acceptance](Docker-Port-Acceptance.md) records his actual Chrome/Docker run at its own runtime SHA. It is not relabeled as Toprak's local Docker/manual run. CI must verify the new correction on the PR and reviewed release candidate; historical Docker evidence does not by itself verify changed JS.

## Limits and remaining gates

- The full Docker walkthrough was not performed locally by Toprak. Docker browser CI and Berke's separate port/persistence report are separate evidence.
- Started-lesson, double-operation, session expiry, invalid file/type/size and refresh-failure boundaries are supported by the actual automated suites; they were not all repeated manually in this session.
- This record does not mark all 55 AC IDs as individually manually accepted. See the per-case scope in the [checklist](Acceptance-Checklist.md).
- Sonar's old `deb425e5` measurements remain historical. A new scan must cover the reviewed final source, including captions and this JS correction. No zero-bug/debt or gate result is inferred.
- No jury rehearsal, user study, performance/RPO/RTO measurement or public deployment was performed here. No final release/tag or Teams package is claimed ready by this run.
- Peer review of this correction, final CI, refreshed Sonar, final main/tag/package and the real team's rehearsal/defense remain release gates.
