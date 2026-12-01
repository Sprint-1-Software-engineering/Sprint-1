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
