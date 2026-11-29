"""Tests for scripts/badge_spec.py (the README badge lines CI publishes)."""
import importlib.util
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("badge_spec", ROOT / "scripts" / "badge_spec.py")
badge_spec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(badge_spec)

OK_LOG = "Ran 12 tests in 0.5s\n\nOK\nnoise\nRan 300 tests in 11.2s\n\nOK (skipped=7)\n"
BAD_LOG = "Ran 10 tests in 0.1s\n\nFAILED (failures=2, errors=1, skipped=1)\n"


class CountTests(unittest.TestCase):
    def test_sums_every_summary_and_leaves_out_skipped(self):
        self.assertEqual(badge_spec.count_tests(OK_LOG), (305, 0))

    def test_failures_and_errors_count_as_failed(self):
        self.assertEqual(badge_spec.count_tests(BAD_LOG), (6, 3))

    def test_no_summary(self):
        self.assertEqual(badge_spec.count_tests("nothing ran"), (0, 0))


class Lines(unittest.TestCase):
    def repo(self, skills=2, license_text="MIT License\n\nCopyright\n"):
        root = pathlib.Path(tempfile.mkdtemp())
        for i in range(skills):
            (root / "skills" / f"s{i}").mkdir(parents=True)
            (root / "skills" / f"s{i}" / "SKILL.md").write_text("x")
        if license_text is not None:
            (root / "LICENSE").write_text(license_text)
        return root

    def test_order_and_values_without_a_tag(self):
        got = badge_spec.lines("success", OK_LOG, self.repo())
        self.assertEqual(got, [
            "version|version|unreleased|lightgrey",
            "skills|skills|2|blue",
            "check|check|passing|brightgreen|githubactions",
            "tests|tests|305 passed|brightgreen",
            "license|license|MIT|blue",
        ])

    def test_failure(self):
        got = badge_spec.lines("failure", BAD_LOG, self.repo())
        self.assertIn("check|check|failing|red|githubactions", got)
        self.assertIn("tests|tests|3 failed|red", got)

    def test_other_status_and_no_log_and_no_license(self):
        got = badge_spec.lines("cancelled", "", self.repo(license_text=None))
        self.assertIn("check|check|cancelled|lightgrey|githubactions", got)
        self.assertFalse([line for line in got if line.startswith(("tests|", "license|"))])

    def test_every_line_has_four_or_five_safe_fields(self):
        for line in badge_spec.lines("we|ird\nstatus", OK_LOG, self.repo()):
            self.assertRegex(line, r"^[a-z0-9-]+\|[^|\n]+\|[^|\n]+\|[#A-Za-z0-9]+(\|[a-z0-9]+)?$")


if __name__ == "__main__":
    unittest.main()
