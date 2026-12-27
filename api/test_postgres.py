"""Verify PostgreSQL readiness through the driver's async interface."""

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import psycopg

from application.postgres import probe_database


class DatabaseProbeTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.password_file = Path(self.enterContext(TemporaryDirectory())) / "password"
        self.enterContext(
            patch.dict(os.environ, POSTGRES_PASSWORD_FILE=str(self.password_file))
        )
        self.connect = self.enterContext(patch("psycopg.AsyncConnection.connect"))
        self.connection = self.connect.return_value.__aenter__.return_value

    async def test_missing_or_unusable_password_skips_the_connection(self) -> None:
        self.assertFalse(await probe_database())
        for contents in (b"", b"\n", b" \t\r\n", b"illegal\x00byte", b"\xff"):
            with self.subTest(contents=contents):
                self.password_file.write_bytes(contents)
                self.assertFalse(await probe_database())
        del os.environ["POSTGRES_PASSWORD_FILE"]
        self.assertFalse(await probe_database())
        self.connect.assert_not_called()

    async def test_query_checks_the_result_and_preserves_password_spaces(self) -> None:
        fixture = " test-only "
        self.password_file.write_text(f"{fixture}\r\n", encoding="utf-8")
        cursor = self.connection.execute.return_value
        cursor.fetchone.side_effect = [(1,), None]

        self.assertTrue(await probe_database())
        self.connect.assert_awaited_once_with(
            password=fixture, connect_timeout=2, autocommit=True
        )
        self.connection.execute.assert_awaited_once_with("SELECT 1")
        self.connect.return_value.__aexit__.assert_awaited_once()
        self.assertFalse(await probe_database())

    async def test_failed_queries_release_the_connection(self) -> None:
        self.password_file.write_text("test-only", encoding="utf-8")
        for failure in (TimeoutError("private"), psycopg.OperationalError("private")):
            with self.subTest(failure=failure):
                self.connection.execute.side_effect = failure
                self.assertFalse(await probe_database())
                self.connect.return_value.__aexit__.assert_awaited_once()
                self.connect.return_value.__aexit__.reset_mock()
