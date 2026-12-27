# SonarQube and Technical Debt Report

Status: the follow-up SonarQube analysis of PR source `9c2954ea3664040aaf40d55086ee43b35a385fb1` completed on 26 December 2026 and its quality gate is **OK**. Earlier `6f2349f` and `deb425e5` analyses remain historical records below; their evidence files have not been overwritten.

## Completed JavaScript coverage analysis: 26 December 2026

- Analyzed revision: `9c2954ea3664040aaf40d55086ee43b35a385fb1`; the later evidence commit is not the analyzed SHA. Its application sources match the tested `e68ca642fc0ce0b23f9022b4374a981882669e58` commit.
- SonarQube Community Edition `9.9.8.100196`; SonarScanner CLI `8.5.0.16571`; project key `tutorbridge`. The authenticated scanner ran in its container against a clean clone of the exact revision, with the two generated reports copied into `reports/sonar/`.
- Compute Engine task `AaKz3-3kMfylqWpBzP9P` finished **SUCCESS** at `2026-12-26T19:42:12Z`; analysis `AaKz3_Uw8uml29KXpE2n` reports gate **OK**. [Sanitized server evidence](reports/sonar-analysis-9c2954e.json), [scanner log excerpt](reports/sonar-scanner-9c2954e-excerpt.txt), [LCOV](reports/javascript-coverage-e68ca64.lcov), [Python coverage XML](reports/python-coverage-9c2954e.xml), [local dashboard](http://127.0.0.1:9000/dashboard?id=tutorbridge) and [server task](http://127.0.0.1:9000/api/ce/task?id=AaKz3-3kMfylqWpBzP9P).
- The scanner log states `Sensor JavaScript/TypeScript Coverage [javascript]` and `Analysing [/usr/src/reports/sonar/lcov.info]`; the Python sensor separately parsed `/usr/src/reports/sonar/python-coverage.xml`. Sonar reports `src/workspace.js` line coverage **94.4%** (289/306), corroborating JavaScript coverage import.
- The new-code period remains `PREVIOUS_VERSION`, starting `2026-12-24T15:24:05Z`; it was not changed. Sonar reports **3** new lines to cover, **0** uncovered, all in `src/workspace.js`. The earlier `6f2349f` server result reported 1 new coverable line; these are the separate results returned by the server, not a recalculated historical result.

| New-code metric | Comparator and error threshold | Actual | Result |
| --- | --- | ---: | --- |
| Reliability rating | greater than 1 | 1 | OK |
| Security rating | greater than 1 | 1 | OK |
| Maintainability rating | greater than 1 | 1 | OK |
| Coverage | less than 80% | 100.0% | OK |
| Duplicated lines density | greater than 3% | 0.0% | OK |

Sonar overall coverage is **73.7%**, line coverage **72.7%**, with 1,715 lines to cover and 469 uncovered. Bugs, vulnerabilities and security hotspots are each 0; code smells remain 21 and technical debt is 202 minutes. These Sonar measurements combine its project scope and are distinct from the **74.97% Python unit-only statement coverage**. Findings are tool results, not a substitute for review.

The scanner warned that Python 2 and 3 were both assumed and that Node.js 22 was not recommended by this server's analyzer (which recommends Node.js 16 or 18). It also reported a JGit filesystem timestamp measurement warning. No JavaScript coverage path-resolution warning was reported.

## JavaScript coverage follow-up

[#131](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/131) tracks the new-code gate. The existing Chromium tests can now collect V8 precise coverage using test-only CDP sessions, starting before navigation and collecting across pages and contexts. Only same-origin `src/*.js` files whose browser source matches the checked-out source are converted to LCOV. The converter initializes unreported delta ranges as uncovered, rather than inventing hits. The generated `reports/sonar/lcov.info` is separate from the Python unit-only report and is not committed.

From the repository root, with Python, Node.js and Chromium prerequisites:

```text
python -m pip install -r requirements-e2e.txt
npm ci
python -m playwright install chromium
npm run test:js-coverage
python tests/run_final_tests.py unit integration tooling --output reports/checks
python scripts/final/run_js_coverage.py
python scripts/final/run_sonar_analysis.py --coverage-only
```

The browser command fails if the tests, collection, source matching or conversion fail; it removes a previous LCOV before starting. Python coverage remains unit-only with the existing 50% gate. Both generated reports are under ignored `reports/sonar/`, so the historical evidence below is not overwritten. The manual Sonar workflow runs the same collection before scanning. For a local scan, supply an authorized `SONAR_HOST_URL` and `SONAR_TOKEN`, generate LCOV first, then run `python scripts/final/run_sonar_analysis.py` with `sonar-scanner` on PATH. Wait for the Compute Engine task and inspect its quality gate and the scanner's LCOV import log; producing LCOV alone is not a successful Sonar analysis.

### Follow-up execution: 26 December 2026

The following runs used clean commit `e68ca642fc0ce0b23f9022b4374a981882669e58` (the subsequent evidence commit does not change application or test code). On Windows `PYTHONUTF8=1` was set for the runner output:

- `python tests/run_final_tests.py unit integration tooling e2e --output reports/checks --require-complete`: unit 159, tooling 32 and browser 35 passed; the first integration attempt failed with Windows `ConnectionAbortedError` while the coverage browser suite ran concurrently.
- `python tests/run_final_tests.py integration --output reports/checks --require-complete`: 87 passed on the same clean commit; the runner's combined summary then reported **COMPLETE** for all four suites.
- `npm run test:js-coverage`: 2 passed. `python scripts/final/run_js_coverage.py`: 35 passed against the local process, with actual Chromium coverage. `python scripts/final/run_sonar_analysis.py --coverage-only`: 159 passed, 713/951 statements, **74.97%** Python unit coverage, above the unchanged 50% gate.
- The [captured LCOV](reports/javascript-coverage-e68ca64.lcov) is 10,877 bytes, SHA-256 `87db60b9661ceccc7fe9de162f2b218e213e6ea1ed3149a37060aee524d0e263`. Both `SF` paths exist in the analyzed source: `src/script.js` has 244/458 LCOV lines hit, and `src/workspace.js` has 289/306. `DA:277,3` records execution of the reset callback's `requestSubmit` line. These V8/LCOV figures are not Python coverage or Sonar's new-code calculation.
- During development, the existing clear-filters regression hit line 277; a separate real browser test that did not reset the form reported `DA:277,0`. This checks that the result is not just a default hit.

The first follow-up attempt was blocked by the stopped Docker service and missing authentication. Docker was started and a user-provided token enabled the completed analysis above; its earlier **ERROR** result remains documented below as history.

## Merged-source analysis: 26 December 2026

- Analyzed revision: `6f2349f6b93d6ed2cc48675f308a550b44aeb917`, the `develop` head when the analysis began. The report commit is later than this SHA: it changes documentation and evidence, not the analyzed product code. It is not a new product analysis.
- SonarQube Community Edition `9.9.8.100196`; SonarScanner CLI `8.5.0.16571`; project key `tutorbridge`.
- Compute Engine task `AaKyUfdfoVR5rws4hbXB`: **SUCCESS**, completed `2026-12-26T12:27:34Z`; analysis ID `AaKyUf44vXOisDOKaklq`. The server API reports the revision above.
- [Sanitized API evidence](reports/sonar-analysis-6f2349f.json) contains the task, analysis, gate, measures, issue states and hotspot results. The [server dashboard](http://127.0.0.1:9000/dashboard?id=tutorbridge) and [task](http://127.0.0.1:9000/api/ce/task?id=AaKyUfdfoVR5rws4hbXB) are accessible only on the analysis host while its local server is running.
- Analysis used a clean local Git clone at the revision above, with only the newly generated coverage XML substituted for the scan. The first scanner attempt against a Git worktree failed before upload because the container could not resolve its Windows Git metadata path; the successful scan used the clone's Git metadata.
- Scanner warnings: Python 2 and 3 were assumed because no Python version was configured; Node.js 22 was not recommended by this server's analyzer, which recommends 16 or 18. These can affect analysis precision.

### Quality gate

The default `Sonar way` gate returned **ERROR**. The new-code period is `PREVIOUS_VERSION`, starting at `2026-12-24T15:24:05Z`. These are the conditions actually evaluated by the API:

| New-code metric | Comparator and error threshold | Actual | Result |
| --- | --- | ---: | --- |
| Reliability rating | greater than 1 | 1 | OK |
| Security rating | greater than 1 | 1 | OK |
| Maintainability rating | greater than 1 | 1 | OK |
| Coverage | less than 80% | 0.0% | ERROR |
| Duplicated lines density | greater than 3% | 0.0% | OK |

Sonar reports one new coverable line, uncovered, in `src/workspace.js`. No JavaScript coverage report was imported, so this is not a measured JavaScript test result. The failed gate and remaining findings are tracked in [#131](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/131).

### Coverage and measurements

`python scripts/final/run_sonar_analysis.py --coverage-only` passed on the analyzed revision with Python 3.14.5 and coverage 7.6.12: **159 unit tests**, 951 statements, 713 covered, 238 missed, **74.97%** Python statement coverage. `src/assignments.py` was 100.00% and `src/server.py` 65.95%. The [new coverage XML](reports/coverage-6f2349f.xml) is separate from the historical XML.

Sonar's **48.9%** coverage is for its wider analyzed source scope, including JavaScript for which no coverage was imported; it is not the Python-only unit coverage above. Neither measure represents integration or browser-test coverage.

| Server metric | Result |
| --- | ---: |
| Bugs / vulnerabilities / security hotspots | 0 / 0 / 0 |
| Code smells | 21 |
| Technical debt (`sqale_index`) / debt ratio | 202 minutes / 0.1% |
| Maintainability / reliability / security rating | 1.0 / 1.0 / 1.0 (A) |
| Duplicated lines / blocks / density | 470 / 63 / 8.1% |
| Coverage / line coverage | 48.9% / 48.9% |
| Lines to cover / uncovered lines | 1,457 / 744 |
| Lines of code (`ncloc`) | 5,198 |

These are Sonar tool results, not a substitute for manual security or accessibility review.

### Finding disposition

The API records each of the five historical `Web:TableWithoutCaptionCheck` bugs as **CLOSED / FIXED**: `src/courses.html`, `src/student_main_page.html`, `src/teacher_courses.html`, `src/teacher_materials.html`, and `src/teacher_students.html`. This is the server's actual disposition, not an inference from the source changes.

The API still reports 21 open code smells. Selected higher-priority findings, all at the analyzed revision:

| File and rule | Severity | Assessment |
| --- | --- | --- |
| `src/script.js:76,179,434` — `javascript:S3776` | CRITICAL | Cognitive complexity is 34, 37 and 21 respectively, above 15; split responsibilities with regression tests rather than making mechanical changes. |
| `src/workspace.js:189` — `javascript:S3776` | CRITICAL | Calendar-loading complexity is 31 versus 15; assess extraction carefully around asynchronous updates and errors. |
| `src/assignments.py:99,179` — `python:S3776` | CRITICAL | Complexity is 30 and 21 versus 15; review parsing and request handling before refactoring. |
| `src/server.py:311,408` — `python:S3776` | CRITICAL | Complexity is 23 and 18 versus 15; simplify with behavioral tests. |
| `src/server.py:314,416` — `python:S1192` | CRITICAL | Repeated SQL and message literals are flagged; assess shared constants without changing query or user-facing behavior. |
| `src/student_main_page.html:70,158` — `Web:S5255` | MAJOR | Two landmarks lack the accessible labels requested by the rule; verify appropriate names and screen-reader behavior. |
| `src/style.css:666,674,1105` — `css:S4666` | MAJOR | Duplicate selectors are flagged; inspect cascade and responsive behavior before consolidating them. |

The API also flags `do_GET` and `do_POST` naming in `src/assignments.py`; these are HTTP handler overrides, so renaming them blindly would break framework dispatch. Review such findings in context rather than treating every rule suggestion as a safe fix. The complete normalized list, including closed findings and rule messages, is in the new API evidence.

## Historical baseline: 24 December 2026

The following measurements and finding locations apply only to `deb425e5cf258ba2d72a6d9b44a9fd3b5223d87a`. The original [API snapshot](reports/sonar-analysis.json), [bug list](reports/sonar-bugs-deb425e5.json), and [coverage XML](reports/coverage.xml) are retained as historical evidence.

### Reproducible setup

- `sonar-project.properties` declares Python and JavaScript sources under `src`, Python tests under `tests`, UTF-8 source encoding and the unit-only coverage XML path.
- `scripts/final/run_sonar_analysis.py` first erases coverage, runs unit tests, generates Cobertura XML and text report, then starts `sonar-scanner` only when both `SONAR_HOST_URL` and `SONAR_TOKEN` are set. This analysis used its `--coverage-only` mode followed by the official SonarScanner container.
- `compose.sonarqube.yml` is an optional, locally bound analysis service on `127.0.0.1:9000`. It does not participate in product startup or Berke's product Compose setup.
- `.github/workflows/final-sonar.yml` is manual-only and requires Sonar secrets. It has not run.

Sonar should be served locally or by an authorized Sonar service; do not expose a private service to CI or publish a token. Community Edition features and quality gates must be confirmed on the server edition rather than assumed.

### Verified coverage execution

The unit-only suite was generated on Python 3.14.5 with coverage 7.6.12.

- Git SHA for the 24 December rerun: `deb425e5cf258ba2d72a6d9b44a9fd3b5223d87a`
- Command: `python scripts/final/run_sonar_analysis.py --coverage-only` (runs unit discovery and generates the XML).
- Tests: 96 passed
- Total statements: 937
- Executed: 499
- Missed: 438
- Statement coverage: 53.26%
- `src/server.py`: 67.15%
- `src/assignments.py`: 15.48%

The assignment HTTP integration tests are not counted in unit coverage. JavaScript coverage was not measured. Tests and test support are excluded from production source scope.

### Completed Sonar analysis

- Analyzed Git SHA: `deb425e5cf258ba2d72a6d9b44a9fd3b5223d87a`. The generated coverage XML differed from that commit only in its timestamp. The subsequent evidence commit is not the analyzed SHA.
- SonarQube Community Edition: `9.9.8.100196`; SonarScanner CLI: `8.5.0.16571`; project key: `tutorbridge`.
- Analysis ID: `AaKop3UKDTzE_SGEVMfF`.
- Compute Engine report task: `AaKop2_lQW8MODCwJYAM`, **SUCCESS**, completed `2026-12-24T15:24:41Z`.
- Quality gate: **OK**, default `Sonar way`. The API returned no evaluated conditions or new-code periods for this initial analysis; this is not evidence that a coverage threshold or individual gate conditions passed.
- Server dashboard, available only on this machine: `http://127.0.0.1:9000/dashboard?id=tutorbridge`.
- The scanner used a temporary local token, which was revoked after the upload. The manual GitHub Actions workflow was not run.

The scanner imported the regenerated Python coverage XML. Its warnings state that Python 2 and 3 were both assumed and that the scanner's Node.js 22 is not recommended by this server's analyzer (which recommends Node.js 16 or 18). These limitations may affect analysis precision.

#### Measurements

| Server metric | Result |
| --- | ---: |
| Technical debt (`sqale_index`) | 202 minutes |
| Technical debt ratio (`sqale_debt_ratio`) | 0.1% |
| Maintainability rating (`sqale_rating`) | 1.0 (A) |
| Code smells | 21 |
| Bugs | 5 |
| Vulnerabilities | 0 |
| Security hotspots | 0 |
| Duplicated lines | 8.1% |
| Sonar coverage / line coverage | 34.6% / 34.6% |
| Lines to cover / uncovered lines | 1,444 / 945 |
| Lines of code (`ncloc`) | 5,187 |

Sonar's 34.6% covers its analyzed project scope, including JavaScript without a JavaScript coverage report; it is not directly comparable to the Python-only 53.26% unit coverage above. Sonar findings and ratings are tool results, not a substitute for security review.

### Known review risks

- Assignment file parsing and BLOB delivery still need manual security review.
- The process-local login limiter does not provide distributed throttling.
- The standard-library HTTP server has no TLS/HTTPS in the application.
- SQLite data and the assignment BLOB share the database volume and need controlled backup/restore.
- Unit coverage remains above the existing report's 50% fail threshold but does not prove integration or browser behavior.

The historical baseline did not evaluate an 80% condition. The later analysis above did evaluate an 80% new-code coverage condition and failed it.

### Bug findings at the historical revision

The historical API reported five `MINOR` bugs for that revision. All were instances of `Web:TableWithoutCaptionCheck`, involving tables without accessible captions. At the time, they were assessed as real defects requiring fixes; the newer server dispositions are documented above. The normalized historical finding list is in [reports/sonar-bugs-deb425e5.json](reports/sonar-bugs-deb425e5.json); its descriptions summarize the accessibility issue rather than quote the API message verbatim. Locations refer to the analyzed `deb425e5` source, not a later merged revision.

| Rule | Severity | Location | Finding and disposition |
|---|---|---|---|
| `Web:TableWithoutCaptionCheck` | MINOR | `src/courses.html:84` | Add a `<caption>` element describing the course table. Real accessibility bug; fix required. |
| `Web:TableWithoutCaptionCheck` | MINOR | `src/student_main_page.html:145` | Add a `<caption>` element describing the student's course table. Real accessibility bug; fix required. |
| `Web:TableWithoutCaptionCheck` | MINOR | `src/teacher_courses.html:54` | Add a `<caption>` element describing the teacher's course table. Real accessibility bug; fix required. |
| `Web:TableWithoutCaptionCheck` | MINOR | `src/teacher_materials.html:49` | Add a `<caption>` element describing the shared materials table. Real accessibility bug; fix required. |
| `Web:TableWithoutCaptionCheck` | MINOR | `src/teacher_students.html:49` | Add a `<caption>` element describing the student list table. Real accessibility bug; fix required. |
