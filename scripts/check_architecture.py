"""Enforce the demo's service boundaries without importing application code."""

import ast
import re
import sys
from collections.abc import Iterator
from pathlib import PurePosixPath

from python_sources import tracked_sources

API = "api/main.py"
FLASK = "chatgpt_conversation/app.py"
WIRING = "api/application/__init__.py"
ADAPTER = "api/application/postgres.py"

# Review each new production module's dependencies before it joins the graph.
# The colon distinguishes importing an exported name from importing a module.
IMPORTS = {
    API: {
        "typing:Literal",
        "fastapi:FastAPI",
        "fastapi:Request",
        "fastapi:Response",
        "fastapi.exceptions:RequestValidationError",
        "fastapi.responses:JSONResponse",
        "pydantic:BaseModel",
        "pydantic:Field",
        "application:local_reply",
        "application:readiness",
    },
    FLASK: {
        "flask:Flask",
        "flask:Response",
        "flask:jsonify",
        "flask:request",
        "local_chat:InvalidPromptError",
        "local_chat:reply_to_prompt",
    },
    WIRING: {
        ".postgres:probe_database",
        ".services:ReadinessService",
        ".services:local_reply",
    },
    "api/application/services.py": {
        "asyncio:timeout",
        "collections.abc:Awaitable",
        "collections.abc:Callable",
    },
    "chatgpt_conversation/local_chat.py": set(),
    ADAPTER: {"asyncio", "os", "pathlib:Path", "psycopg"},
}

DATABASE_OPERATIONS = {
    "connect",
    "cursor",
    "execute",
    "executemany",
    "executescript",
    "fetchone",
    "fetchall",
    "query",
    "commit",
    "rollback",
}
# Require a recognizable statement shape so ordinary messages like
# "Select a room" can still be served by an HTTP handler.
SQL = re.compile(
    r"^\s*(?:select\s+(?:[\d*?]|\w+\s*\(|.+?\s+from\b)|insert\s+into\b|"
    r"update\s+\S+\s+set\b|delete\s+from\b|(?:create|alter|drop)\s+table\b|"
    r"with\s+\w+\s+as\s*\()",
    re.IGNORECASE | re.DOTALL,
)


def dependencies(node: ast.Import | ast.ImportFrom) -> Iterator[str]:
    """Use original import targets, including relative levels and nested aliases."""
    prefix = ""
    if isinstance(node, ast.ImportFrom):
        prefix = "." * node.level + (node.module or "") + ":"
    for alias in node.names:
        yield prefix + alias.name


def bypasses_service(node: ast.Attribute) -> bool:
    """Recognize model client calls without banning an ordinary service.create."""
    if node.attr in {"probe_database", "generate_content", "invoke"}:
        return True
    return (
        node.attr == "create"
        and isinstance(node.value, ast.Attribute)
        and node.value.attr in {"responses", "completions", "messages"}
    )


def shortcut(path: str, node: ast.AST) -> str | None:
    """Check direct use, including handles supplied by another function."""
    if isinstance(node, ast.Name) and node.id in {"__import__", "import_module"}:
        return "dynamic import"
    if path == ADAPTER:
        return None
    if (
        isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and SQL.match(node.value)
    ):
        return "inline SQL"
    if isinstance(node, ast.JoinedStr) and SQL.match(
        "".join(
            str(part.value) if isinstance(part, ast.Constant) else "?"
            for part in node.values
        )
    ):
        return "inline SQL"
    if isinstance(node, ast.Attribute):
        if node.attr in DATABASE_OPERATIONS:
            return "direct database operation"
        if path in (API, FLASK) and bypasses_service(node):
            return "direct adapter or model call"
    return None


def findings(path: str, source: bytes) -> Iterator[str]:
    """Report forbidden edges with locations, without printing application data."""
    if path not in IMPORTS:
        yield f"{path}: assign this module an import policy"
        return
    for node in ast.walk(ast.parse(source, filename=path)):
        if isinstance(node, ast.Import | ast.ImportFrom):
            for target in dependencies(node):
                if target not in IMPORTS[path]:
                    yield f"{path}:{node.lineno}: forbidden import {target}"
        elif reason := shortcut(path, node):
            yield f"{path}:{getattr(node, 'lineno', 1)}: {reason}"


def main() -> int:
    """Scan both application trees. Tests may exercise the concrete adapters."""
    failed = False
    for path, source in tracked_sources():
        relative = PurePosixPath(path)
        if relative.parts[0] not in {
            "api",
            "chatgpt_conversation",
        } or relative.name.startswith("test_"):
            continue
        for message in findings(path, source):
            print(message)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
