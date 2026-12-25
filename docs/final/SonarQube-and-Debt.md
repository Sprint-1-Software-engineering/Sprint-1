# SonarQube and Technical Debt Report

Status: a real local SonarQube baseline analysis completed on 24 December 2026. The server-side task, analysis revision, quality gate and measurements were verified via the SonarQube API; a sanitized snapshot is in [reports/sonar-analysis.json](reports/sonar-analysis.json). This analysis is for `deb425e5cf258ba2d72a6d9b44a9fd3b5223d87a`, not the final merged release; run Sonar again after the final merge.

## Reproducible setup

- `sonar-project.properties` declares Python and JavaScript sources under `src`, Python tests under `tests`, UTF-8 source encoding and the unit-only coverage XML path.
- `scripts/final/run_sonar_analysis.py` first erases coverage, runs unit tests, generates Cobertura XML and text report, then starts `sonar-scanner` only when both `SONAR_HOST_URL` and `SONAR_TOKEN` are set. This analysis used its `--coverage-only` mode followed by the official SonarScanner container.
- `compose.sonarqube.yml` is an optional, locally bound analysis service on `127.0.0.1:9000`. It does not participate in product startup or Berke's product Compose setup.
- `.github/workflows/final-sonar.yml` is manual-only and requires Sonar secrets. It has not run.

Sonar should be served locally or by an authorized Sonar service; do not expose a private service to CI or publish a token. Community Edition features and quality gates must be confirmed on the server edition rather than assumed.

## Verified coverage execution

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

## Completed Sonar analysis

- Analyzed Git SHA: `deb425e5cf258ba2d72a6d9b44a9fd3b5223d87a`. The generated coverage XML differed from that commit only in its timestamp. The subsequent evidence commit is not the analyzed SHA.
- SonarQube Community Edition: `9.9.8.100196`; SonarScanner CLI: `8.5.0.16571`; project key: `tutorbridge`.
- Analysis ID: `AaKop3UKDTzE_SGEVMfF`.
- Compute Engine report task: `AaKop2_lQW8MODCwJYAM`, **SUCCESS**, completed `2026-12-24T15:24:41Z`.
- Quality gate: **OK**, default `Sonar way`. The API returned no evaluated conditions or new-code periods for this initial analysis; this is not evidence that a coverage threshold or individual gate conditions passed.
- Server dashboard, available only on this machine: `http://127.0.0.1:9000/dashboard?id=tutorbridge`.
- The scanner used a temporary local token, which was revoked after the upload. The manual GitHub Actions workflow was not run.

The scanner imported the regenerated Python coverage XML. Its warnings state that Python 2 and 3 were both assumed and that the scanner's Node.js 22 is not recommended by this server's analyzer (which recommends Node.js 16 or 18). These limitations may affect analysis precision.

### Measurements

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

## Known review risks

- Assignment file parsing and BLOB delivery still need manual security review.
- The process-local login limiter does not provide distributed throttling.
- The standard-library HTTP server has no TLS/HTTPS in the application.
- SQLite data and the assignment BLOB share the database volume and need controlled backup/restore.
- Unit coverage remains above the existing report's 50% fail threshold but does not prove integration or browser behavior.

No 80% coverage threshold is claimed. Any remediation must be measured against a later exact SHA and a fresh Sonar export.

## Bug findings at the analyzed revision

The API reported five `MINOR` bugs for the analyzed revision. All are instances of `Web:TableWithoutCaptionCheck`: each table lacks an accessible caption. They are real accessibility defects, not false positives or justified exceptions. Fix them by adding concise, meaningful `<caption>` text to each table; this is outside the Sonar-evidence changes in this PR, so no finding is marked fixed or accepted. The normalized finding list is in [reports/sonar-bugs-deb425e5.json](reports/sonar-bugs-deb425e5.json); its descriptions summarize the accessibility issue rather than quote the API message verbatim. Locations refer to the analyzed `deb425e5` source, not a later merged revision.

| Rule | Severity | Location | Finding and disposition |
|---|---|---|---|
| `Web:TableWithoutCaptionCheck` | MINOR | `src/courses.html:84` | Add a `<caption>` element describing the course table. Real accessibility bug; fix required. |
| `Web:TableWithoutCaptionCheck` | MINOR | `src/student_main_page.html:145` | Add a `<caption>` element describing the student's course table. Real accessibility bug; fix required. |
| `Web:TableWithoutCaptionCheck` | MINOR | `src/teacher_courses.html:54` | Add a `<caption>` element describing the teacher's course table. Real accessibility bug; fix required. |
| `Web:TableWithoutCaptionCheck` | MINOR | `src/teacher_materials.html:49` | Add a `<caption>` element describing the shared materials table. Real accessibility bug; fix required. |
| `Web:TableWithoutCaptionCheck` | MINOR | `src/teacher_students.html:49` | Add a `<caption>` element describing the student list table. Real accessibility bug; fix required. |
