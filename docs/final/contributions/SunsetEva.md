# Berat Erdem Yalçın (SunsetEva) — Final contribution

[Issue #123](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/123) ·
[PR #124](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/124) ·
[Implementation commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/a6567987ee5142edcfe9fb5d90ac37fee763c619)

Role: QA and independent verification. For the final I wrote the automated integration and browser
end-to-end test layer and the focused unit tests for the assignment module.

- `tests/e2e/`: 30 Playwright (Chromium) tests against a real server and database, including a journey from the
  registration form to a hash-checked file download, and risk-based failure cases (third-party access, expired
  session and invitation, invalid files, overlaps, start-time limit, double actions, list-refresh recovery).
- `tests/run_final_tests.py`: runs unit, integration, tooling and browser suites separately and writes JUnit plus a
  metadata file (command, environment, commit, result) for each.
- `tests/unit/test_assignment_decisions.py`: 63 unit tests; `src/assignments.py` unit coverage went from 15.48% to
  100.00% and the unit-only total from 52.58% to 74.97% in the CI run of the commit above.
- `requirements-e2e.txt`, `tests/e2e/run_docker.sh`, `tests/e2e/compose.e2e.yaml` and
  [docs/final/Test-Report.md](../Test-Report.md).

Checked: 159 unit, 87 integration, 14 tooling and 30 browser tests passed locally and in the [Final tests run](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/51140689716), where the browser tests ran against the Docker app in a disposable Compose project. Deliberately broken application code made the matching tests fail (local check). The re-run on the release candidate and independent review are still pending; see the [test report](../Test-Report.md).
