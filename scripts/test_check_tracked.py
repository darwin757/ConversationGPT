"""Exercise the tracked-file check in a disposable Git index."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class TrackedFilesTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        self.git("init", "--quiet")
        for path in (".gitignore", "chatgpt-frontend/.gitignore"):
            self.stage(path, (ROOT / path).read_text(encoding="utf-8"))

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.repo, check=True, capture_output=True)

    def stage(self, name, content):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        self.git("add", "--force", "--", name)
        return path

    def scan(self):
        return subprocess.run(
            [sys.executable, ROOT / "scripts/check_tracked.py"],
            cwd=self.repo, capture_output=True, text=True,
        )

    def test_ignored_files_are_rejected_even_if_force_added(self):
        for name in (
            "chatgpt_conversation/venv/pyvenv.cfg", ".env.local",
            "chatgpt-frontend/build/index.html", "chatgpt-frontend/node_modules/lib/index.js",
            "client.key", "credentials.json", ".secrets/db_password",
        ):
            with self.subTest(path=name):
                self.stage(name, "fixture")
                result = self.scan()
                self.assertEqual(result.returncode, 1)
                self.assertIn(name, result.stderr)
                self.git("rm", "--cached", "--", name)

    def test_clean_template_allowed_but_staged_tokens_rejected_without_printing(self):
        name = ".env.example"
        self.stage(name, "EXAMPLE=placeholder")
        self.assertEqual(self.scan().returncode, 0)
        for token in (
            "sk-proj-" + "x" * 40, "sk-ant-" + "x" * 40, "AIza" + "X" * 35,
            "ghp_" + "a" * 36, "-----BEGIN " + "RSA PRIVATE KEY-----",
        ):
            with self.subTest(prefix=token[:4]):
                path = self.stage(name, "EXAMPLE=" + token)
                path.write_text("clean working copy", encoding="utf-8")
                result = self.scan()
                self.assertEqual(result.returncode, 1)
                self.assertIn(name, result.stderr)
                self.assertNotIn(token, result.stdout + result.stderr)
