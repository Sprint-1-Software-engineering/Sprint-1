"""Run the final test suites and write one JUnit report plus one metadata file per suite.

    python tests/run_final_tests.py unit integration tooling e2e [--output reports] [--base-url URL]
    python tests/run_final_tests.py --require-complete [--output reports]      (summary only)

The suites are kept apart on purpose; their counts are never added together:

* unit         tests/unit, no sockets or database files. Runs the CI coverage gate (unittest discovery under
               coverage, fails below 50 %) and, separately, the same tests under pytest for JUnit.
* integration  real HTTP against an in-process server and a temporary SQLite database (list below).
* tooling      the delivery-script checks and the checks of this runner (not HTTP, not unit).
* e2e          a real browser against a running app (BASE_URL / --base-url) or a throw-away local app.

Every suite writes <output>/<suite>/junit.xml and <output>/<suite>/metadata.json (command, environment,
start and end time, commit, result, counts). The exit code is non-zero if any selected suite failed.

summary.txt covers one commit only: the commit currently checked out. Reports from the same commit that were
produced by separate runs are combined into one table. A report from any other commit, from a dirty working
tree, with a failed result or with no tests is listed as "not evidence" and never counted. With
--require-complete the exit code is also non-zero unless all four suites are present, passed and belong to
this commit. No credentials are read, printed or written.
"""
import argparse
import json
import os
import platform
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUITES = ("unit", "integration", "tooling", "e2e")

INTEGRATION_MODULES = [
    "tests/test_auth_api.py",
    "tests/test_auth_quality.py",
    "tests/test_availability_api.py",
    "tests/test_bookings_api.py",
    "tests/test_connections_api.py",
    "tests/test_assignments_api.py",
    "tests/test_invitation_journey_qa.py",
    "tests/integration_assignments.py",
]
TOOLING_MODULES = ["tests/test_delivery_tools.py", "tests/test_final_runner.py"]


def now():
    return datetime.now(timezone.utc)


def git(*arguments):
    done = subprocess.run(["git", *arguments], cwd=ROOT, capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else ""


def current_commit():
    return git("rev-parse", "HEAD")


def tree_is_clean():
    return git("status", "--porcelain") == ""


def package_version(name):
    try:
        from importlib.metadata import version
        return version(name)
    except Exception:  # noqa: BLE001 - a missing package is simply reported as absent
        return None


def read_counts(junit):
    """Count <testcase> elements. The suite-level "tests" attribute also counts passed unittest subtests
    (pytest 9), which would overstate the number of tests."""
    zero = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0, "passed": 0}
    if not junit.is_file():
        return zero
    total = dict(zero)
    for case in ET.parse(junit).getroot().iter("testcase"):
        total["tests"] += 1
        if case.find("failure") is not None:
            total["failures"] += 1
        elif case.find("error") is not None:
            total["errors"] += 1
        elif case.find("skipped") is not None:
            total["skipped"] += 1
    total["passed"] = total["tests"] - total["failures"] - total["errors"] - total["skipped"]
    return total


def run(command, log, environment=None):
    started = now()
    clock = time.monotonic()
    with open(log, "wb") as handle:
        done = subprocess.run(command, cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT, env=environment)
    sys.stdout.write(Path(log).read_text(encoding="utf-8", errors="replace")[-1500:])
    return {"command": " ".join(command), "started": started.isoformat(timespec="seconds"),
            "finished": now().isoformat(timespec="seconds"), "seconds": round(time.monotonic() - clock, 1),
            "exitCode": done.returncode,
            "log": str(Path(log).relative_to(ROOT)) if Path(log).is_relative_to(ROOT) else str(log)}


def capture(command):
    """Run a command and return (exit code, standard output)."""
    done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    return done.returncode, done.stdout.strip()


def pytest_command(paths, junit, *extra):
    return [sys.executable, "-m", "pytest", *paths, f"--junitxml={junit}", "-p", "no:cacheprovider", "-q", *extra]


def run_suite(name, output, base_url):
    commit, clean = current_commit(), tree_is_clean()      # taken before anything runs
    folder = output / name
    folder.mkdir(parents=True, exist_ok=True)
    junit = folder / "junit.xml"
    # A run that dies before writing its report must leave no report, not the previous one.
    for leftover in (junit, folder / "metadata.json", folder / "coverage.xml"):
        leftover.unlink(missing_ok=True)
    steps = []
    environment = dict(os.environ)
    if name == "unit":
        steps.append(run([sys.executable, "-m", "coverage", "run", "-m", "unittest", "discover", "-s", "tests/unit",
                          "-t", "tests", "-v"], folder / "unittest-under-coverage.log"))
        steps[-1]["role"] = "coverage gate input (unittest discovery, as in sprint3-unit-coverage.yml)"
        gate = run([sys.executable, "-m", "coverage", "report"], folder / "coverage-report.log")
        gate["role"] = "coverage gate (fails below fail_under in .coveragerc)"
        steps.append(gate)
        xml = run([sys.executable, "-m", "coverage", "xml", "--fail-under=0", "-o", str(folder / "coverage.xml")],
                  folder / "coverage-xml.log")
        xml["role"] = "coverage.xml for the CI artifact"
        steps.append(xml)
        if xml["exitCode"] == 0 and not (folder / "coverage.xml").is_file():
            xml["exitCode"] = 1                              # a report that was not written is a failure too
        command = [sys.executable, "-m", "coverage", "report", "--format=total", "--fail-under=0"]
        code, total = capture(command)
        try:
            float(total)
        except ValueError:
            code, total = code or 1, None
        steps.append({"command": " ".join(command), "exitCode": code, "role": "total coverage figure for the report"})
        step = run(pytest_command(["tests/unit"], junit), folder / "pytest-junit.log")
        step["role"] = "JUnit report of the same unit tests (no coverage)"
        steps.append(step)
        extra = {"statementCoveragePercent": total, "coverageScope": "unit tests only, src/*.py, statement coverage"}
    elif name in ("integration", "tooling"):
        modules = INTEGRATION_MODULES if name == "integration" else TOOLING_MODULES
        steps.append(run(pytest_command(modules, junit), folder / "pytest.log"))
        extra = {"modules": modules}
    elif name == "e2e":
        command = pytest_command(["tests/e2e"], junit, f"--output={folder / 'test-results'}",
                                 f"--app-log={folder / 'app.log'}")
        if base_url:
            environment["BASE_URL"] = base_url
        steps.append(run(command, folder / "pytest.log", environment))
        extra = {"target": base_url or os.environ.get("BASE_URL") or "local process (python src/server.py)",
                 "browser": "chromium", "playwright": package_version("playwright"),
                 "pytestPlaywright": package_version("pytest-playwright"),
                 "artifactsOnFailure": "test-results/ (trace.zip, screenshot), app.log or service logs"}
    else:
        raise SystemExit("unknown suite " + name)
    counts = read_counts(junit)
    failed = any(step["exitCode"] != 0 for step in steps)
    metadata = {
        "suite": name,
        "result": "failed" if failed or counts["tests"] == 0 else "passed",
        "counts": counts,
        "steps": steps,
        "commit": commit,
        "workingTreeClean": clean,
        "pullRequestHead": os.environ.get("PR_HEAD_SHA") or None,
        "python": platform.python_version(),
        "platform": platform.platform(),
        **extra,
    }
    (folder / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    return metadata


def short(commit):
    return commit[:8] if commit else "unknown"


def judge(report, commit):
    """Return None if the report is evidence for `commit`, otherwise the reason it is not."""
    if not commit:
        return "the current commit is unknown"
    if report.get("commit") != commit:
        return f"it was produced at commit {short(report.get('commit'))}, not {short(commit)}"
    if report.get("workingTreeClean") is not True:
        return "it was produced with uncommitted changes"
    if report.get("result") != "passed":
        return f"its result is {report.get('result')!r}"
    if report.get("counts", {}).get("tests", 0) < 1:
        return "it contains no tests"
    return None


def summarize(output, commit):
    """Build the summary for one commit. Returns (text, complete)."""
    reports, unreadable = {}, []
    for path in sorted(output.glob("*/metadata.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if data["suite"] not in SUITES:
                raise KeyError("suite")
            _ = [data["counts"][key] for key in ("tests", "passed", "failures", "errors", "skipped")]
            reports[data["suite"]] = data
        except (OSError, ValueError, KeyError, TypeError):
            unreadable.append(path.parent.name)
    evidence = {suite: item for suite, item in reports.items() if judge(item, commit) is None}
    lines = [f"Verification summary for commit {commit or 'unknown'}",
             "",
             "suite        result   tests  passed  failed  errors  skipped"]
    for suite in SUITES:
        if suite in evidence:
            c = evidence[suite]["counts"]
            lines.append(f"{suite:<12} {'passed':<8} {c['tests']:>5} {c['passed']:>7} {c['failures']:>7} "
                         f"{c['errors']:>7} {c['skipped']:>8}")
    if not evidence:
        lines.append("(no report belongs to this commit)")
    lines.append("Suites are reported separately and are not added together.")
    excluded = [f"  {suite}: {judge(item, commit)}" for suite, item in sorted(reports.items()) if suite not in evidence]
    excluded += [f"  {name}: the report file is unreadable or incomplete" for name in unreadable]
    if excluded:
        lines += ["", "Not evidence for this commit (not counted):", *excluded]
    missing = [suite for suite in SUITES if suite not in reports and suite not in unreadable]
    if missing:
        lines += ["", "No report: " + ", ".join(missing)]
    complete = bool(commit) and all(suite in evidence for suite in SUITES)
    lines += ["", "Status: COMPLETE, all four suites passed at this commit" if complete else
              "Status: INCOMPLETE, this is not a full verification of this commit"]
    return "\n".join(lines) + "\n", complete


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("suites", nargs="*", help="suites to run (unit integration tooling e2e); none = only write the summary")
    parser.add_argument("--output", default="reports", help="directory for reports (default: reports)")
    parser.add_argument("--base-url", default=None, help="running app for the e2e suite (default: BASE_URL or a local app)")
    parser.add_argument("--require-complete", action="store_true",
                        help="exit non-zero unless all four suites passed at the current commit")
    arguments = parser.parse_args(argv)
    unknown = [name for name in arguments.suites if name not in SUITES]
    if unknown:
        parser.error("unknown suite: " + ", ".join(unknown))
    output = (ROOT / arguments.output).resolve()
    ran = [run_suite(name, output, arguments.base_url) for name in arguments.suites]
    text, complete = summarize(output, current_commit())
    print("\n" + text)
    output.mkdir(parents=True, exist_ok=True)
    (output / "summary.txt").write_text(text, encoding="utf-8")
    if any(item["result"] != "passed" for item in ran):
        return 1
    return 1 if arguments.require_complete and not complete else 0


if __name__ == "__main__":
    sys.exit(main())
