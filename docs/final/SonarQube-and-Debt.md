# SonarQube and Technical Debt Report

Status: coverage report generated locally; Sonar server analysis and debt API export were not available in this environment. This report deliberately does not claim an actual Sonar result.

## Reproducible setup

- `sonar-project.properties` declares Python and JavaScript sources under `src`, Python tests under `tests`, UTF-8 source encoding and the unit-only coverage XML path.
- `scripts/final/run_sonar_analysis.py` first erases coverage, runs unit tests, generates Cobertura XML and text report, then starts `sonar-scanner` only when both `SONAR_HOST_URL` and `SONAR_TOKEN` are set.
- `compose.sonarqube.yml` is an optional, locally bound analysis service on `127.0.0.1:9000`. It does not participate in product startup or Berke's product Compose setup.
- `.github/workflows/final-sonar.yml` is manual-only and requires Sonar secrets. It has not run.

Sonar should be served locally or by an authorized Sonar service; do not expose a private service to CI or publish a token. Community Edition features and quality gates must be confirmed on the server edition rather than assumed.

## Verified coverage execution

The unit-only suite was generated on Python 3.14.5 with coverage 7.6.12.

- Baseline/development SHA for this local run: `9513ef24a969ae9017b74c41456ca709af447ddf`
- Command: `python -m coverage run -m unittest discover -s tests/unit -t tests -v`
- XML command: `python -m coverage xml -o docs/final/reports/coverage.xml`
- Tests: 96 passed
- Total statements: 937
- Executed: 499
- Missed: 438
- Statement coverage: 53.26%
- `src/server.py`: 67.15%
- `src/assignments.py`: 15.48%

The assignment HTTP integration tests are not counted in unit coverage. JavaScript coverage was not measured. Tests and test support are excluded from production source scope.

## Sonar result status

Not performed. The environment has Java 8, but no Docker executable or SonarScanner binary, and no Sonar host/token. Therefore no bugs, vulnerabilities, code smells, hotspots, duplication, quality-gate status or technical-debt minutes are fabricated.

Before final release, run:

```powershell
python -m venv .venv
.\\.venv\\Scripts\\python.exe -m pip install -r requirements-tests.txt
$env:SONAR_HOST_URL = "http://127.0.0.1:9000"
$env:SONAR_TOKEN = "<local-token>"
sonar-scanner -Dsonar.host.url=$env:SONAR_HOST_URL -Dsonar.token=$env:SONAR_TOKEN
```

The coverage step is already available through `python scripts/final/run_sonar_analysis.py`, but SonarScanner must be installed and a host/token supplied. Use `sonar-project.properties` as the project configuration.

## Known review risks

- Assignment file parsing and BLOB delivery need Sonar and manual security review.
- The process-local login limiter does not provide distributed throttling.
- The standard-library HTTP server has no TLS/HTTPS in the application.
- SQLite data and the assignment BLOB share the database volume and need controlled backup/restore.
- Unit coverage remains above the existing report's 50% fail threshold but does not prove integration or browser behavior.

No Sonar quality gate, debt value or 80% coverage threshold is claimed. Small remediation must be measured against a later exact SHA and a real Sonar export.
