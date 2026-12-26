# Berat Erdem Yalçın (SunsetEva) — Final contribution

[Issue #123](https://github.com/Sprint-1-Software-engineering/Sprint-1/issues/123) ·
[PR #124](https://github.com/Sprint-1-Software-engineering/Sprint-1/pull/124) ·
[Implementation commit](https://github.com/Sprint-1-Software-engineering/Sprint-1/commit/a6567987ee5142edcfe9fb5d90ac37fee763c619)

Role: QA and independent verification. For the final I wrote the automated integration and browser
end-to-end test layer and the focused unit tests for the assignment module.

- `tests/e2e/`: 31 Playwright (Chromium) tests and 4 fixture checks against a real server and database, including a journey from the
  registration form to a hash-checked file download, and risk-based failure cases (third-party access, expired
  session and invitation, invalid files, overlaps, start-time limit, double actions, list-refresh recovery).
- `tests/run_final_tests.py`: runs unit, integration, tooling and browser suites separately and writes JUnit plus a
  metadata file (command, environment, commit, result) for each. Its summary covers one commit only: reports of another commit or from a dirty tree are listed as not evidence, and `--require-complete` fails unless all four suites passed at this commit. Checked by `tests/test_final_runner.py` (18 checks).
- `tests/unit/test_assignment_decisions.py`: 63 unit tests; `src/assignments.py` unit coverage went from 15.48% to
  100.00% and the unit-only total from 52.58% to 74.97% in the CI run of the commit above.
- `requirements-e2e.txt`, `tests/e2e/run_docker.sh`, `tests/e2e/compose.e2e.yaml` and
  [docs/final/Test-Report.md](../Test-Report.md).

Checked earlier in a [pull request run](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/51150819669) (all four suites, one commit, summary COMPLETE): 159 unit, 87 integration, 32 tooling and 34 browser tests passed, the browser tests against the Docker app in a disposable Compose project. Deliberately broken application code made the matching tests fail (local check). Berke's review of the Docker contract found one isolation bug (a host database path taking precedence over the Compose project), fixed in `d56060e`. After the merge of #124 (approved by Berke, merged by Toprak) the four suites were checked on the final candidate, merged `develop` `6f2349f` (after #130), in [Final tests run 51940042664](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/51940042664): artifact read, all four suites at that one SHA, summary COMPLETE; unit 159, integration 87, tooling 32 and Docker browser E2E 35 (31 browser tests + 4 fixture checks) passed, unit-only coverage 74.97%. The Docker startup, persistence and restore check by Berke passed on the same SHA in [run 51940042246](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/51940042246). Earlier results are kept as history in the [test report](../Test-Report.md). I did not do manual acceptance or a jury rehearsal. A re-run is needed only if #107 is merged or another commit is tagged.
