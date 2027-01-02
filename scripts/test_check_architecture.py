"""Show the dependency boundary holds even inside nested handler code."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from check_architecture import findings

CHECK = Path(__file__).with_name("check_architecture.py").resolve()


class ArchitectureTests(unittest.TestCase):
    def test_composition_injects_a_callable_and_handlers_use_services(self) -> None:
        examples = {
            "api/application/__init__.py": (
                "from .postgres import probe_database\n"
                "from .services import ReadinessService\n"
                "readiness = ReadinessService(probe_database)"
            ),
            "api/application/services.py": "async def run(self): return await self.probe_database()",
            "api/application/postgres.py": "import psycopg\ncursor.execute('SELECT 1')",
            "api/main.py": (
                "from application import readiness as service\n"
                "async def ready(): return await service.is_ready()"
            ),
            "chatgpt_conversation/app.py": (
                "from local_chat import reply_to_prompt\n"
                "reply_to_prompt('Select a room')"
            ),
        }
        for path, source in examples.items():
            with self.subTest(path=path):
                self.assertEqual(list(findings(path, source.encode())), [])

    def test_rejects_forbidden_edges_at_the_original_location(self) -> None:
        for path, statement in (
            ("api/main.py", "import psycopg as driver"),
            (
                "api/main.py",
                "from application import readiness, probe_database as probe",
            ),
            ("api/main.py", "from application import *"),
            ("api/main.py", "import application as wiring"),
            ("api/main.py", "from application.postgres import probe_database"),
            ("api/main.py", "from openai import OpenAI"),
            ("chatgpt_conversation/app.py", "import anthropic"),
            ("api/application/services.py", "from fastapi import Request"),
            ("api/application/services.py", "from . import postgres as storage"),
            ("api/application/services.py", "from ..postgres import probe_database"),
            ("chatgpt_conversation/local_chat.py", "import flask"),
            ("api/application/postgres.py", "import os, fastapi"),
        ):
            with self.subTest(statement=statement):
                source = f"def helper():\n    if enabled:\n        {statement}"
                messages = list(findings(path, source.encode()))
                self.assertEqual(len(messages), 1)
                self.assertIn(f"{path}:3: forbidden import", messages[0])

    def test_rejects_driver_calls_and_provider_shortcuts_without_imports(self) -> None:
        for expression, reason in (
            ("__import__('psycopg')", "dynamic import"),
            ("import_module('openai')", "dynamic import"),
            ("connection.execute(statement)", "direct database operation"),
            ("driver.connect()", "direct database operation"),
            ("readiness.probe_database()", "direct adapter or model call"),
            ("client.chat.completions.create()", "direct adapter or model call"),
            ("client.models.generate_content()", "direct adapter or model call"),
            ("'  SeLeCt 1'", "inline SQL"),
            ("f'SELECT {column} FROM rooms'", "inline SQL"),
            ("'DELETE FROM rooms'", "inline SQL"),
        ):
            with self.subTest(expression=expression):
                source = f"def handle(): return {expression}"
                self.assertIn(
                    f"api/main.py:1: {reason}",
                    list(findings("api/main.py", source.encode())),
                )

    def test_new_modules_require_review_and_test_doubles_are_out_of_scope(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / "api").mkdir()
            (root / "api/test_routes.py").write_text("import psycopg")
            (root / "api/routes.py").write_text("import psycopg")
            (root / "api/main.py").write_text("import psycopg")
            subprocess.run(["git", "add", "api"], cwd=root, check=True)
            result = subprocess.run(
                [sys.executable, CHECK], cwd=root, text=True, capture_output=True
            )
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(
                result.stdout.splitlines(),
                [
                    "api/main.py:1: forbidden import psycopg",
                    "api/routes.py: assign this module an import policy",
                ],
            )
