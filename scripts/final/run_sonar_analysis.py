"""Generate unit coverage and optionally run SonarScanner against a configured server."""

import os
import shutil
import subprocess
import sys
import argparse
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORT = PROJECT_ROOT / "reports" / "sonar" / "python-coverage.xml"


def run(command):
    print("+", " ".join(str(part) for part in command), flush=True)
    subprocess.run([str(part) for part in command], cwd=PROJECT_ROOT, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--coverage-only", action="store_true")
    args = parser.parse_args()

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    python = sys.executable
    run([
        python,
        "-m",
        "coverage",
        "erase",
    ])
    run([
        python,
        "-m",
        "coverage",
        "run",
        "-m",
        "unittest",
        "discover",
        "-s",
        "tests/unit",
        "-t",
        "tests",
        "-v",
    ])
    run([
        python,
        "-m",
        "coverage",
        "xml",
        "-o",
        str(REPORT),
    ])
    run([
        python,
        "-m",
        "coverage",
        "report",
    ])

    if args.coverage_only:
        return 0

    host_url = os.environ.get("SONAR_HOST_URL")
    token = os.environ.get("SONAR_TOKEN")
    scanner = shutil.which("sonar-scanner")
    if not host_url or not token:
        print("Sonar analysis not started: SONAR_HOST_URL and SONAR_TOKEN are required.")
        return 2
    if scanner is None:
        print("Sonar analysis not started: sonar-scanner is not on PATH.")
        return 2
    javascript_report = PROJECT_ROOT / "reports" / "sonar" / "lcov.info"
    if not javascript_report.is_file() or javascript_report.stat().st_size == 0:
        print("Sonar analysis not started: generate JavaScript LCOV with scripts/final/run_js_coverage.py.")
        return 2

    run([
        scanner,
        "-Dsonar.host.url=" + host_url,
        "-Dsonar.working.directory=.scannerwork",
    ],)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
