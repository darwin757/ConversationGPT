"""Exercise binding rules and both inputs to the naming check."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from check_identifiers import findings

CHECK = Path(__file__).with_name("check_identifiers.py").resolve()


class IdentifierTests(unittest.TestCase):
    def test_rejects_each_kind_of_short_binding(self) -> None:
        for source in (
            "def send(*, x): pass",
            "lambda x: x",
            "for (label, x) in pairs: pass",
            "first, *x = values",
            "import x.module",
            "from http import client as x",
            "def x(): pass",
            "class Room:\n    async def x(self): pass",
            "class x: pass",
            "self.x = response",
            "try: pass\nexcept Exception as x: pass",
            "match payload:\n    case {'key': x}: pass",
            "match payload:\n    case [*x]: pass",
            "match payload:\n    case {**x}: pass",
            "type Items[x] = list[x]",
        ):
            with self.subTest(source=source):
                self.assertEqual(
                    list(findings("room.py", source)),
                    [
                        f"room.py:{len(source.splitlines())}: use a descriptive name for 'x'"
                    ],
                )

    def test_accepts_external_fields_and_explicit_aliases(self) -> None:
        source = """from external import x as horizontal
from stubs import *
def describe(point):
    return {"x": point.x, "y": point.y}
"""
        self.assertEqual(list(findings("coordinates.py", source)), [])

    def test_checks_index_paths_and_reports_every_offense(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / "room.py").write_text("x = 1\ny = 2")
            (root / "room types.pyi").write_text("def send(p: str) -> None: ...")
            (root / "local.py").write_text("q = 4")
            (root / "link.py").symlink_to("local.py")
            subprocess.run(
                ["git", "add", "room.py", "room types.pyi", "link.py"],
                cwd=root,
                check=True,
            )
            result = subprocess.run(
                [sys.executable, CHECK], cwd=root, capture_output=True, text=True
            )
            self.assertEqual(result.returncode, 1)
            self.assertEqual(len(result.stdout.splitlines()), 3)
            for location in ("room.py:1", "room.py:2", "room types.pyi:1"):
                self.assertIn(location, result.stdout)

    def test_compose_checks_python_without_execution(self) -> None:
        for source, expected in (("x = 1", 1), ("raise RuntimeError()", 0)):
            services = {
                "api": {"healthcheck": {"test": ["CMD", "python", "-c", source]}},
                "db": {"healthcheck": {"test": ["CMD", "pg_isready"]}},
                "web": {},
            }
            result = subprocess.run(
                [sys.executable, CHECK, "--compose"],
                input=json.dumps({"services": services}),
                text=True,
                capture_output=True,
            )
            self.assertEqual(result.returncode, expected, result.stderr)
            self.assertEqual(
                "compose.yaml:api.healthcheck:1" in result.stdout, bool(expected)
            )
