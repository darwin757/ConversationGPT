"""Shared Git-scoped input for syntax checks."""

import os
import subprocess
from collections.abc import Iterator
from pathlib import Path


def tracked_sources() -> Iterator[tuple[str, bytes]]:
    """Scope the check to Git paths so local environments stay out of the scan."""
    paths = subprocess.check_output(["git", "ls-files", "-z", "--", "*.py", "*.pyi"])
    for raw_path in paths.split(b"\0")[:-1]:
        path = Path(os.fsdecode(raw_path))
        if not path.is_symlink():
            yield path.as_posix(), path.read_bytes()
