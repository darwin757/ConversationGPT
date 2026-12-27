"""Exercise the API in process with no network or running database."""

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, patch

import httpx
import psycopg

from main import app


class ApiTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        )
        self.addAsyncCleanup(self.client.aclose)
        self.connect = self.enterContext(patch("psycopg.AsyncConnection.connect"))
        password_file = Path(self.enterContext(TemporaryDirectory())) / "password"
        self.credential_fixture = "test-only"
        password_file.write_text(self.credential_fixture + "\n", encoding="utf-8")
        self.enterContext(
            patch.dict(os.environ, POSTGRES_PASSWORD_FILE=str(password_file))
        )

    async def test_liveness_is_independent_of_postgres(self) -> None:
        result = await self.client.get("/healthz")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json(), {"status": "ok"})
        self.connect.assert_not_called()

    async def test_missing_password_file_prevents_connection(self) -> None:
        Path(os.environ["POSTGRES_PASSWORD_FILE"]).unlink()
        result = await self.client.get("/readyz")
        self.assertEqual(result.status_code, 503)
        self.assertEqual(result.json(), {"status": "unavailable"})
        self.connect.assert_not_called()

    async def test_readiness_recovers_on_the_next_probe(self) -> None:
        connection = AsyncMock()
        connection.__aenter__.return_value = connection
        connection.execute.return_value.fetchone.return_value = (1,)
        self.connect.side_effect = [
            psycopg.OperationalError("private details"),
            connection,
        ]

        failed = await self.client.get("/readyz")
        self.assertEqual(failed.status_code, 503)
        self.assertEqual(failed.json(), {"status": "unavailable"})
        recovered = await self.client.get("/readyz")
        self.assertEqual(recovered.status_code, 200)
        self.assertEqual(recovered.json(), {"status": "ready"})
        self.assertEqual(self.connect.await_count, 2)
        self.connect.assert_awaited_with(
            password=self.credential_fixture, connect_timeout=2, autocommit=True
        )
        connection.execute.assert_awaited_once_with("SELECT 1")
        connection.__aexit__.assert_awaited_once()

    async def test_query_timeout_does_not_report_ready(self) -> None:
        connection = self.connect.return_value.__aenter__.return_value
        connection.execute.side_effect = TimeoutError("private details")
        result = await self.client.get("/readyz")
        self.assertEqual(result.status_code, 503)
        self.assertEqual(result.json(), {"status": "unavailable"})

    async def test_chat_preserves_the_single_prompt_contract(self) -> None:
        result = await self.client.post("/chat", json={"prompt": " Hello! "})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json(), {"response": "Local demo:  Hello! "})
        self.connect.assert_not_called()

    async def test_chat_rejects_empty_or_invalid_prompts_without_echoing_input(
        self,
    ) -> None:
        for body in ({}, {"prompt": ""}, {"prompt": " \t\n"}, {"prompt": ["private"]}):
            with self.subTest(body=body):
                result = await self.client.post("/chat", json=body)
                self.assertEqual(result.status_code, 422)
                self.assertNotIn("private", result.text)
