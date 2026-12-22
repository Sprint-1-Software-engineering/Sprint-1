"""Run the final test suites and write one JUnit report plus one metadata file per suite.

    python tests/run_final_tests.py unit integration tooling e2e [--output reports] [--base-url URL]

The suites are kept apart on purpose; their counts are never added together:

* unit         tests/unit, no sockets or database files. Runs the CI coverage gate (unittest discovery under
               coverage, fails below 50 %) and, separately, the same tests under pytest for JUnit.
* integration  real HTTP against an in-process server and a temporary SQLite database (list below).
* tooling      the delivery-script checks (not HTTP, not unit).
* e2e          a real browser against a running app (BASE_URL / --base-url) or a throw-away local app.

Every suite writes <output>/<suite>/junit.xml and <output>/<suite>/metadata.json (command, environment,
start and end time, commit, result, counts). The exit code is non-zero if any selected suite failed.
No credentials are read, printed or written.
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
TOOLING_MODULES = ["tests/test_delivery_tools.py"]


def now():
    return datetime.now(timezone.utc)


def git(*arguments):
    done = subprocess.run(["git", *arguments], cwd=ROOT, capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else ""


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
            "exitCode": done.returncode, "log": str(Path(log).relative_to(ROOT)) if Path(log).is_relative_to(ROOT) else str(log)}


def pytest_command(paths, junit, *extra):
    return [sys.executable, "-m", "pytest", *paths, f"--junitxml={junit}", "-p", "no:cacheprovider", "-q", *extra]


def run_suite(name, output, base_url):
    folder = output / name
    folder.mkdir(parents=True, exist_ok=True)
    junit = folder / "junit.xml"
    steps = []
    environment = dict(os.environ)
    if name == "unit":
        steps.append(run([sys.executable, "-m", "coverage", "run", "-m", "unittest", "discover", "-s", "tests/unit",
                          "-t", "tests", "-v"], folder / "unittest-under-coverage.log"))
        steps[-1]["role"] = "coverage gate input (unittest discovery, as in sprint3-unit-coverage.yml)"
        gate = run([sys.executable, "-m", "coverage", "report"], folder / "coverage-report.log")
        gate["role"] = "coverage gate (fails below fail_under in .coveragerc)"
        steps.append(gate)
        run([sys.executable, "-m", "coverage", "xml", "--fail-under=0", "-o", str(folder / "coverage.xml")],
            folder / "coverage-xml.log")
        total = subprocess.run([sys.executable, "-m", "coverage", "report", "--format=total", "--fail-under=0"],
                               cwd=ROOT, capture_output=True, text=True).stdout.strip()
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
        "commit": git("rev-parse", "HEAD"),
        "workingTreeClean": git("status", "--porcelain") == "",
        "pullRequestHead": os.environ.get("PR_HEAD_SHA") or None,
        "python": platform.python_version(),
        "platform": platform.platform(),
        **extra,
    }
    (folder / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("suites", nargs="+", choices=["unit", "integration", "tooling", "e2e"])
    parser.add_argument("--output", default="reports", help="directory for reports (default: reports)")
    parser.add_argument("--base-url", default=None, help="running app for the e2e suite (default: BASE_URL or a local app)")
    arguments = parser.parse_args()
    output = (ROOT / arguments.output).resolve()
    for name in arguments.suites:
        run_suite(name, output, arguments.base_url)
    # The summary lists every suite that has a report in the output folder, so separate runs add up to one table.
    reports = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(output.glob("*/metadata.json"))]
    lines = ["suite        result   tests  passed  failed  errors  skipped"]
    for item in reports:
        c = item["counts"]
        lines.append(f"{item['suite']:<12} {item['result']:<8} {c['tests']:>5} {c['passed']:>7} {c['failures']:>7} "
                     f"{c['errors']:>7} {c['skipped']:>8}")
    lines.append(f"commit {reports[0]['commit']} (suites are reported separately and are not added together)")
    print("\n" + "\n".join(lines))
    (output / "summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    selected = [item for item in reports if item["suite"] in arguments.suites]
    return 0 if all(item["result"] == "passed" for item in selected) else 1


if __name__ == "__main__":
    sys.exit(main())
