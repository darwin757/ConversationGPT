"""Check the Git index for ignored files and common credential signatures."""

import subprocess
import sys

CREDENTIAL_PATTERNS = (
    r"-----BEGIN ([A-Z0-9]+ )*PRIVATE KEY-----",
    r"sk-[a-zA-Z0-9_-]{32,}",
    r"AIza[0-9A-Za-z_-]{35}",
    r"(gh[pousr]_|github_pat_)[a-zA-Z0-9_]{30,}",
)
SCAN_FAILURE = "Cannot scan the Git index. Check Git and the local checkout."


def main() -> int:
    """Return 0 for a clean index, 1 for findings and 2 for an incomplete scan."""
    try:
        ignored_paths = subprocess.check_output(
            [
                "git",
                "ls-files",
                "--cached",
                "--ignored",
                "--exclude-per-directory=.gitignore",
            ],
            stderr=subprocess.PIPE,
        )
        # List paths only, including when a credential occurs in an example file.
        credential_search = subprocess.run(
            [
                "git",
                "grep",
                "--cached",
                "-I",
                "-l",
                "-E",
                "-e",
                "|".join(CREDENTIAL_PATTERNS),
            ],
            capture_output=True,
            check=False,
        )
    except (OSError, subprocess.CalledProcessError):
        print(SCAN_FAILURE, file=sys.stderr)
        return 2

    # Git grep returns 1 for no matches, even when it reports unreadable objects
    # on stderr. Never treat a partial scan as a clean index.
    if credential_search.returncode not in (0, 1) or credential_search.stderr:
        print(SCAN_FAILURE, file=sys.stderr)
        return 2

    if ignored_paths:
        print("Tracked files matching project ignore rules:", file=sys.stderr)
        sys.stderr.buffer.write(ignored_paths)
    if credential_search.returncode == 0:
        print("Possible credentials in tracked files:", file=sys.stderr)
        sys.stderr.buffer.write(credential_search.stdout)

    return int(bool(ignored_paths) or credential_search.returncode == 0)


if __name__ == "__main__":
    sys.exit(main())
