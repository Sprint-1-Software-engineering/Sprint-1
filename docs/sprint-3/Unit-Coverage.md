# Sprint 3 unit coverage

The Sprint 3 workflow measures statements in all Python files under `src/`. Unit discovery
runs only `tests/unit/`. Keep unit tests independent of HTTP, a listening server and SQLite.
The existing Sprint 2 workflow still discovers the full `tests/` tree, including HTTP and
database integration tests. Browser results are tracked separately.

Run from a clean checkout with Python 3.12 (activate the virtual environment before running
the remaining commands):

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-tests.txt
python -m coverage run -m unittest discover -s tests/unit -t tests -v
mkdir -p coverage-report
python -m coverage xml --fail-under=0 -o coverage-report/coverage.xml
python -m coverage html --fail-under=0 -d coverage-report/html
python -m coverage report
```

For PowerShell activation use `.venv\Scripts\Activate.ps1`. The final report command enforces
the 50% minimum from `.coveragerc`. XML and HTML generation run before the gate so that
reviewers can inspect low-coverage runs. Actions archives the report, an annotated text
summary and the checkout SHA and Python version. Pull-request runs also identify the PR head
because the tested checkout is the candidate merge commit.

The initial password-helper tests are a small baseline. The 50% target requires additional
unit tests from feature owners and QA. Integration test counts do not satisfy this gate.
To check the full suite separately, use `python -m unittest discover -s tests -v`.

## Baseline evidence

The 1 December 2026 [PR run](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/46656604341)
used Python 3.12.16 and checkout `efdd3bc742ff71ca43f8d3bb49bd167c47158493`.
The two unit cases passed. Unit coverage from `src/server.py` was 43 of 182 statements
(23.63%). The 50% gate failed. The run saved
[coverage.xml, HTML and the environment/summary files](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/46656604341/artifacts/15492532666).
The separate [existing test workflow](https://github.com/Sprint-1-Software-engineering/Sprint-1/actions/runs/46656604235)
succeeded.

## Follow-up after availability integration

After syncing with develop at `e39dd94` (PR #98), the unit suite includes
seven new account-handler tests. These use in-memory request and response
streams and mock the database connection. They cover input rejection,
registration normalization and conflicts, login results and profile
responses without a database or server.

The local Python 3.12 unit run passed 11 tests and covered 178 of 273
production statements (65.20%). The 50% gate passed. The PR checks link
the separate GitHub Actions result and artifacts for the candidate under review.
