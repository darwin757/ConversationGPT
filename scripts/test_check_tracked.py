"""Exercise the tracked-file check in a disposable Git index."""

import subprocess
import sys
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from check_tracked import main

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class TrackedFilesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.repository = Path(self.enterContext(TemporaryDirectory()))
        self.run_git("init", "--quiet")
        for name in (".gitignore", "chatgpt-frontend/.gitignore"):
            self.stage_file(name, (PROJECT_ROOT / name).read_text(encoding="utf-8"))

    def run_git(self, *arguments: str) -> None:
        subprocess.run(
            ["git", *arguments], cwd=self.repository, check=True, capture_output=True
        )

    def stage_file(self, name: str, content: str) -> Path:
        path = self.repository / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        self.run_git("add", "--force", "--", name)
        return path

    def scan_index(self) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, PROJECT_ROOT / "scripts/check_tracked.py"],
            cwd=self.repository,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )

    def test_ignored_files_are_rejected_even_if_force_added(self) -> None:
        for name in (
            "chatgpt_conversation/venv/pyvenv.cfg",
            ".env.local",
            "chatgpt-frontend/build/index.html",
            "chatgpt-frontend/node_modules/lib/index.js",
            "client.key",
            "credentials.json",
            ".secrets/db_password",
        ):
            with self.subTest(path=name):
                self.stage_file(name, "fixture")
                result = self.scan_index()
                self.assertEqual(result.returncode, 1)
                self.assertIn(name, result.stderr)
                self.run_git("rm", "--cached", "--", name)

    def test_clean_template_allowed_but_staged_tokens_rejected_without_printing(
        self,
    ) -> None:
        name = ".env.example"
        self.stage_file(name, "EXAMPLE=placeholder")
        self.assertEqual(self.scan_index().returncode, 0)
        for token in (
            "sk-proj-" + "x" * 40,
            "sk-ant-" + "x" * 40,
            "AIza" + "X" * 35,
            "ghp_" + "a" * 36,
            "-----BEGIN " + "RSA PRIVATE KEY-----",
        ):
            with self.subTest(prefix=token[:4]):
                path = self.stage_file(name, "EXAMPLE=" + token)
                path.write_text("clean working copy", encoding="utf-8")
                result = self.scan_index()
                self.assertEqual(result.returncode, 1)
                self.assertIn(name, result.stderr)
                self.assertNotIn(token, result.stdout + result.stderr)

    def test_missing_staged_object_prevents_a_clean_scan(self) -> None:
        # Some Git versions report a missing blob on stderr but still exit 1.
        self.run_git(
            "update-index", "--add", "--cacheinfo", "100644", "1" * 40, "missing.txt"
        )
        result = self.scan_index()
        self.assertEqual(result.returncode, 2)
        self.assertIn("Cannot scan", result.stderr)
        self.assertNotIn("missing.txt", result.stdout + result.stderr)

    def test_unexpected_grep_status_fails_without_disclosing_output(self) -> None:
        failed_search = subprocess.CompletedProcess(
            ["git", "grep"], 128, stdout=b"private output", stderr=b""
        )
        diagnostics = StringIO()
        with (
            patch("subprocess.check_output", return_value=b""),
            patch("subprocess.run", return_value=failed_search),
            redirect_stderr(diagnostics),
        ):
            self.assertEqual(main(), 2)
        self.assertIn("Cannot scan", diagnostics.getvalue())
        self.assertNotIn("private output", diagnostics.getvalue())

    def test_unavailable_git_fails_without_disclosing_errors(self) -> None:
        diagnostics = StringIO()
        with (
            patch("subprocess.check_output", side_effect=OSError("private path")),
            redirect_stderr(diagnostics),
        ):
            self.assertEqual(main(), 2)
        self.assertIn("Cannot scan", diagnostics.getvalue())
        self.assertNotIn("private path", diagnostics.getvalue())
