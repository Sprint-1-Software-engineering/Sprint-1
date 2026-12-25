"""Checks of tests/run_final_tests.py: a verification summary must describe one commit and must never turn
missing, stale or failed evidence into a success.

These are tooling checks (no HTTP, not unit tests of src/). No real test suite is started: the runner's
command execution is replaced by small fakes, and the reports are written into a temporary directory.
"""
import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location(
    "final_runner_under_test", Path(__file__).resolve().parent / "run_final_tests.py")
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)

OLD, NEW = "a" * 40, "b" * 40
SUITES = ("unit", "integration", "tooling", "e2e")


def report(suite, commit, *, result="passed", clean=True, tests=5):
    return {"suite": suite, "result": result, "commit": commit, "workingTreeClean": clean,
            "counts": {"tests": tests, "passed": tests if result == "passed" else 0,
                       "failures": 0 if result == "passed" else tests, "errors": 0, "skipped": 0}}


class TemporaryReports(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(directory.cleanup)
        self.output = Path(directory.name)

    def write(self, data, suite=None):
        folder = self.output / (suite or data["suite"])
        folder.mkdir(exist_ok=True)
        (folder / "metadata.json").write_text(
            data if isinstance(data, str) else json.dumps(data), encoding="utf-8")

    def write_all(self, commit):
        for suite in SUITES:
            self.write(report(suite, commit))


class SummaryDescribesOneCommitTests(TemporaryReports):
    def test_an_old_e2e_report_is_not_combined_with_a_new_unit_report(self):
        self.write(report("e2e", OLD, tests=30))
        self.write(report("unit", NEW, tests=159))
        text, complete = runner.summarize(self.output, NEW)

        table, _, excluded = text.partition("Not evidence for this commit")
        self.assertIn(f"Verification summary for commit {NEW}", text)
        self.assertNotIn(OLD, table)
        self.assertRegex(table, r"unit\s+passed\s+159")
        self.assertNotIn("e2e", table)                       # no row for the stale browser report
        self.assertIn("e2e: it was produced at commit aaaaaaaa, not bbbbbbbb", excluded)
        self.assertFalse(complete)
        self.assertIn("Status: INCOMPLETE", text)
        self.assertNotIn("COMPLETE, all four", text)

    def test_the_old_commit_is_not_the_heading_when_it_sorts_first(self):
        # The previous bug: the first report found decided the commit shown for every row.
        self.write(report("e2e", OLD))
        self.write(report("integration", NEW))
        self.write(report("tooling", NEW))
        self.write(report("unit", NEW))
        text, complete = runner.summarize(self.output, NEW)
        self.assertTrue(text.startswith(f"Verification summary for commit {NEW}"))
        self.assertFalse(complete)

    def test_reports_of_one_commit_from_separate_runs_are_combined(self):
        self.write_all(NEW)
        text, complete = runner.summarize(self.output, NEW)
        self.assertTrue(complete)
        for suite in SUITES:
            self.assertRegex(text, rf"{suite}\s+passed\s+5")
        self.assertIn("Status: COMPLETE", text)
        self.assertNotIn("Not evidence", text)
        self.assertIn("not added together", text)

    def test_a_missing_suite_makes_the_summary_incomplete(self):
        self.write_all(NEW)
        (self.output / "e2e" / "metadata.json").unlink()
        text, complete = runner.summarize(self.output, NEW)
        self.assertFalse(complete)
        self.assertIn("No report: e2e", text)
        self.assertIn("Status: INCOMPLETE", text)

    def test_reports_that_are_not_valid_evidence_are_listed_and_not_counted(self):
        cases = {
            "failed result": (report("e2e", NEW, result="failed"), "its result is 'failed'"),
            "no tests": (report("e2e", NEW, tests=0), "it contains no tests"),
            "dirty working tree": (report("e2e", NEW, clean=False), "uncommitted changes"),
            "other commit": (report("e2e", OLD), "not bbbbbbbb"),
            "no commit recorded": ({k: v for k, v in report("e2e", NEW).items() if k != "commit"}, "commit unknown"),
        }
        for label, (data, reason) in cases.items():
            with self.subTest(label):
                self.write_all(NEW)
                self.write(data)
                text, complete = runner.summarize(self.output, NEW)
                self.assertFalse(complete)
                table, _, excluded = text.partition("Not evidence for this commit")
                self.assertNotIn("e2e", table)
                self.assertIn(reason, excluded)

    def test_without_a_known_commit_nothing_is_verified(self):
        self.write_all(NEW)
        text, complete = runner.summarize(self.output, "")
        self.assertFalse(complete)
        self.assertIn("the current commit is unknown", text)

    def test_unreadable_or_incomplete_reports_do_not_crash_and_are_not_evidence(self):
        self.write_all(NEW)
        self.write("{not json", "e2e")
        self.write(json.dumps({"suite": "tooling", "commit": NEW}), "tooling")           # no counts
        self.write(json.dumps({"suite": "unknown-suite", "counts": {}}), "integration")  # not a known suite
        text, complete = runner.summarize(self.output, NEW)
        self.assertFalse(complete)
        for name in ("e2e", "tooling", "integration"):
            self.assertIn(f"{name}: the report file is unreadable or incomplete", text)
        self.assertRegex(text, r"unit\s+passed")

    def test_an_empty_folder_is_incomplete(self):
        text, complete = runner.summarize(self.output, NEW)
        self.assertFalse(complete)
        self.assertIn("(no report belongs to this commit)", text)


class MainExitCodeTests(TemporaryReports):
    def main(self, *arguments):
        with patch.object(runner, "current_commit", return_value=NEW), patch("builtins.print"):
            return runner.main([*arguments, "--output", str(self.output)])

    def test_require_complete_fails_on_stale_evidence_and_passes_on_full_evidence(self):
        self.write_all(NEW)
        self.write(report("e2e", OLD))                       # an older browser report replaced the current one
        self.assertEqual(self.main("--require-complete"), 1)
        self.assertIn("Status: INCOMPLETE", (self.output / "summary.txt").read_text(encoding="utf-8"))
        self.assertEqual(self.main(), 0)                     # a plain summary does not fail the run

        self.write_all(NEW)
        self.assertEqual(self.main("--require-complete"), 0)
        self.assertIn("Status: COMPLETE", (self.output / "summary.txt").read_text(encoding="utf-8"))

    def test_unknown_suite_names_are_rejected(self):
        with patch.object(runner, "current_commit", return_value=NEW), self.assertRaises(SystemExit), \
                contextlib.redirect_stderr(io.StringIO()):
            runner.main(["nonsense", "--output", str(self.output)])

    def test_a_failed_selected_suite_fails_the_run(self):
        self.write_all(NEW)
        with patch.object(runner, "run_suite", return_value=report("tooling", NEW, result="failed")):
            with patch.object(runner, "current_commit", return_value=NEW), patch("builtins.print"):
                self.assertEqual(runner.main(["tooling", "--output", str(self.output)]), 1)


class SuiteResultTests(TemporaryReports):
    """run_suite must report `failed` whenever any step or report file is missing or failed."""

    def run_unit(self, *, xml_exit=0, write_xml=True, total=(0, "74.97"), junit_tests=3):
        def fake_run(command, log, environment=None):
            exit_code = xml_exit if "xml" in command else 0
            for argument in command:
                if argument.startswith("--junitxml=") and junit_tests:
                    cases = "".join(f'<testcase name="t{i}"/>' for i in range(junit_tests))
                    Path(argument.split("=", 1)[1]).write_text(f"<testsuite>{cases}</testsuite>", encoding="utf-8")
            if "xml" in command and write_xml and exit_code == 0:
                Path(command[command.index("-o") + 1]).write_text("<coverage/>", encoding="utf-8")
            return {"command": " ".join(command), "exitCode": exit_code}

        with patch.object(runner, "run", fake_run), patch.object(runner, "capture", return_value=total), \
                patch.object(runner, "current_commit", return_value=NEW), \
                patch.object(runner, "tree_is_clean", return_value=True):
            return runner.run_suite("unit", self.output, None)

    def test_a_complete_unit_run_passes_and_records_the_commit(self):
        result = self.run_unit()
        self.assertEqual((result["result"], result["commit"], result["counts"]["tests"]), ("passed", NEW, 3))
        self.assertEqual(result["statementCoveragePercent"], "74.97")
        written = json.loads((self.output / "unit" / "metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(written["result"], "passed")

    def test_a_failing_coverage_xml_step_is_a_failed_verification(self):
        self.assertEqual(self.run_unit(xml_exit=2)["result"], "failed")

    def test_a_coverage_xml_that_was_not_written_is_a_failed_verification(self):
        self.assertEqual(self.run_unit(write_xml=False)["result"], "failed")

    def test_a_missing_coverage_figure_is_a_failed_verification(self):
        self.assertEqual(self.run_unit(total=(0, ""))["result"], "failed")
        self.assertEqual(self.run_unit(total=(1, "74.97"))["result"], "failed")

    def test_a_run_without_a_junit_report_is_failed_even_if_old_files_exist(self):
        (self.output / "unit").mkdir()
        (self.output / "unit" / "junit.xml").write_text("<testsuite><testcase name='old'/></testsuite>", encoding="utf-8")
        (self.output / "unit" / "metadata.json").write_text(json.dumps(report("unit", OLD)), encoding="utf-8")
        result = self.run_unit(junit_tests=0)
        self.assertEqual((result["result"], result["counts"]["tests"]), ("failed", 0))
        self.assertEqual(json.loads((self.output / "unit" / "metadata.json").read_text(encoding="utf-8"))["commit"], NEW)

    def test_a_dirty_working_tree_is_recorded_so_the_summary_can_refuse_it(self):
        with patch.object(runner, "tree_is_clean", return_value=False):
            def fake_run(command, log, environment=None):
                for argument in command:
                    if argument.startswith("--junitxml="):
                        Path(argument.split("=", 1)[1]).write_text("<testsuite><testcase name='a'/></testsuite>",
                                                                   encoding="utf-8")
                return {"command": "x", "exitCode": 0}
            with patch.object(runner, "run", fake_run), patch.object(runner, "current_commit", return_value=NEW):
                result = runner.run_suite("tooling", self.output, None)
        self.assertFalse(result["workingTreeClean"])
        self.assertIn("uncommitted changes", runner.judge(result, NEW))


class CountingTests(TemporaryReports):
    def test_passed_subtests_do_not_inflate_the_number_of_tests(self):
        junit = self.output / "junit.xml"
        junit.write_text('<testsuites><testsuite tests="9"><testcase name="a"/><testcase name="b"><failure/>'
                         '</testcase><testcase name="c"><skipped/></testcase></testsuite></testsuites>', encoding="utf-8")
        self.assertEqual(runner.read_counts(junit),
                         {"tests": 3, "failures": 1, "errors": 0, "skipped": 1, "passed": 1})


if __name__ == "__main__":
    unittest.main()
