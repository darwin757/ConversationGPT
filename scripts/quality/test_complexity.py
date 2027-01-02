"""Check the effective project limit with the pinned Ruff executable."""

import subprocess
import sys
import unittest


def lint_decisions(count: int) -> subprocess.CompletedProcess[str]:
    """One entry path plus one decision for each distinct status."""
    branches = "".join(
        f"    if status == {number}:\n        return {number}\n"
        for number in range(count)
    )
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "ruff",
            "check",
            "--output-format",
            "concise",
            "--stdin-filename",
            "api/sample.py",
            "-",
        ],
        input=(
            '"""Status classification fixture."""\n\n'
            "def classify(status):\n"
            '    """Return the matching status or None for an unknown value."""\n'
            f"{branches}    return None\n"
        ),
        text=True,
        capture_output=True,
    )


class ComplexityTests(unittest.TestCase):
    def test_accepts_ten_paths(self) -> None:
        result = lint_decisions(9)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_rejects_eleven_paths(self) -> None:
        result = lint_decisions(10)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("C901", result.stdout)
        self.assertIn("(11 > 10)", result.stdout)
