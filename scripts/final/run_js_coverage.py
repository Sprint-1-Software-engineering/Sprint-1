"""Run the existing Chromium tests and convert their real JavaScript coverage to LCOV."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = ROOT / "reports" / "sonar"
RAW = REPORT_DIR / "chromium-coverage.json"
LCOV = REPORT_DIR / "lcov.info"


def main():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    RAW.unlink(missing_ok=True)
    LCOV.unlink(missing_ok=True)
    subprocess.run([sys.executable, "-m", "pytest", "tests/e2e", f"--js-coverage-raw={RAW}"],
                   cwd=ROOT, check=True)
    try:
        subprocess.run(["node", str(ROOT / "scripts" / "final" / "v8_to_lcov.cjs"), str(RAW), str(LCOV)],
                       cwd=ROOT, check=True)
    except subprocess.CalledProcessError:
        LCOV.unlink(missing_ok=True)
        raise


if __name__ == "__main__":
    main()
