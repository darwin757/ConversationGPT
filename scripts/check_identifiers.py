"""Check local Python names without importing applications or running inline code."""

import argparse
import ast
import json
import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path


def bound_name(node: ast.AST) -> str | None:
    """Inspect declarations and writes. Leave external field reads and keys alone."""
    match node:
        case (
            ast.Name(id=name, ctx=ast.Store())
            | ast.Attribute(attr=name, ctx=ast.Store())
        ):
            return name
        case ast.arg(arg=name):
            return name
        case ast.alias(name=module, asname=alias):
            return alias or module.partition(".")[0]
        case ast.FunctionDef() | ast.AsyncFunctionDef() | ast.ClassDef():
            return node.name
        case ast.TypeVar() | ast.ParamSpec() | ast.TypeVarTuple():
            return node.name
        case ast.ExceptHandler() | ast.MatchAs() | ast.MatchStar():
            return node.name
        case ast.MatchMapping():
            return node.rest
    return None


def findings(path: str, source: bytes | str) -> Iterator[str]:
    """Report every short binding, including captures nested in a pattern."""
    for node in ast.walk(ast.parse(source, filename=path)):
        name = bound_name(node)
        if name and len(name.strip("_")) == 1 and name != "*":
            line = getattr(node, "lineno", 1)
            yield f"{path}:{line}: use a descriptive name for {name!r}"


def tracked_sources() -> Iterator[tuple[str, bytes]]:
    """Scope the check to Git paths so local environments stay out of the scan."""
    paths = subprocess.check_output(["git", "ls-files", "-z", "--", "*.py", "*.pyi"])
    for raw_path in paths.split(b"\0")[:-1]:
        path = Path(os.fsdecode(raw_path))
        if not path.is_symlink():
            yield str(path), path.read_bytes()


def health_checks() -> Iterator[tuple[str, str]]:
    """Read exec-form Python health checks from the rendered Compose model."""
    for service, config in json.load(sys.stdin)["services"].items():
        command = config.get("healthcheck", {}).get("test", [])
        match command:
            case ["CMD", "python" | "python3", "-c", source, *_]:
                yield f"compose.yaml:{service}.healthcheck", source


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--compose", action="store_true", help="read Compose JSON from stdin"
    )
    sources = health_checks() if parser.parse_args().compose else tracked_sources()
    failed = False
    for path, source in sources:
        for message in findings(path, source):
            print(message)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
