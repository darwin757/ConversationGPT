"""Verify first run and recovery in temporary folders without a real database."""

import os
import shutil
import stat
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from init_local_db import initialize_database_password


class DatabaseSetupTests(unittest.TestCase):
    def setUp(self) -> None:
        project = Path(self.enterContext(TemporaryDirectory()))
        self.directory = project / ".secrets"
        self.password = self.directory / "db_password"
        self.messages = self.enterContext(redirect_stdout(StringIO()))

    def test_first_run_creates_a_private_directory_and_rerun_keeps_secret(self) -> None:
        initialize_database_password(self.directory)
        stored = self.password.read_text(encoding="utf-8")
        self.assertRegex(stored, r"^[0-9a-f]{64}\n$")
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(self.directory.stat().st_mode), 0o700)
            self.assertEqual(stat.S_IMODE(self.password.stat().st_mode), 0o444)

        initialize_database_password(self.directory)
        self.assertNotIn(stored.strip(), self.messages.getvalue())
        self.assertEqual(self.password.read_text(encoding="utf-8"), stored)

    def test_existing_password_bytes_and_permissions_are_preserved(self) -> None:
        self.directory.mkdir(mode=0o700)
        original = b"  private fixture with spaces  \r\n"
        self.password.write_bytes(original)
        self.password.chmod(0o600)
        permissions = self.password.stat().st_mode

        initialize_database_password(self.directory)

        self.assertNotIn("private fixture", self.messages.getvalue())
        self.assertEqual(self.password.read_bytes(), original)
        self.assertEqual(self.password.stat().st_mode, permissions)

    def test_invalid_password_is_rejected_without_overwriting_it(self) -> None:
        self.directory.mkdir(mode=0o700)
        for contents in (
            b"",
            b"\n",
            b"\r\n",
            b"  \t\n",
            b"private\x00value",
            b"private\xff",
        ):
            with self.subTest(contents=contents):
                self.password.write_bytes(contents)
                with self.assertRaises(SystemExit) as failure:
                    initialize_database_password(self.directory)
                self.assertIn(".secrets/db_password", str(failure.exception))
                self.assertNotIn(
                    "private", str(failure.exception) + self.messages.getvalue()
                )
                self.assertEqual(self.password.read_bytes(), contents)

    def test_directory_in_place_of_password_is_rejected(self) -> None:
        self.directory.mkdir(mode=0o700)
        self.password.mkdir()
        with self.assertRaisesRegex(SystemExit, "db_password"):
            initialize_database_password(self.directory)
        self.assertTrue(self.password.is_dir())

    @unittest.skipUnless(os.name == "posix", "POSIX directory modes required")
    def test_shared_directory_is_rejected_before_password_creation(self) -> None:
        self.directory.mkdir()
        self.directory.chmod(0o750)
        with self.assertRaisesRegex(SystemExit, "chmod 700"):
            initialize_database_password(self.directory)
        self.assertFalse(self.password.exists())

    @unittest.skipUnless(os.name == "posix", "Symlink permissions vary on Windows")
    def test_symlinks_cannot_redirect_password_setup(self) -> None:
        other = self.directory.parent / "other"
        other.mkdir(mode=0o700)
        self.directory.symlink_to(other, target_is_directory=True)
        with self.assertRaises(SystemExit):
            initialize_database_password(self.directory)
        self.assertEqual(list(other.iterdir()), [])

        self.directory.unlink()
        self.directory.mkdir(mode=0o700)
        target = other / "password"
        target.write_text("private fixture", encoding="utf-8")
        self.password.symlink_to(target)
        with self.assertRaises(SystemExit):
            initialize_database_password(self.directory)
        self.assertEqual(target.read_text(encoding="utf-8"), "private fixture")

    def test_command_reports_recovery_on_stderr_without_disclosing_input(self) -> None:
        script = self.directory.parent / "scripts" / "init_local_db.py"
        script.parent.mkdir()
        shutil.copyfile(Path(__file__).with_name(script.name), script)
        self.directory.mkdir(mode=0o700)
        self.password.write_bytes(b"private\xff")

        result = subprocess.run(
            [sys.executable, script],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("restore the original password", result.stderr)
        self.assertNotIn("private", result.stderr + result.stdout)
        self.assertNotIn("Traceback", result.stderr)
