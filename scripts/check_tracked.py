"""Check the Git index for ignored files and common credential signatures."""

import subprocess
import sys


def main():
    ignored = subprocess.check_output(
        ["git", "ls-files", "--cached", "--ignored", "--exclude-per-directory=.gitignore"]
    )
    if ignored:
        print("Tracked files matching project ignore rules:", file=sys.stderr)
        sys.stderr.buffer.write(ignored)

    # Report only filenames, including when a credential occurs in an example file.
    patterns = [
        r"-----BEGIN ([A-Z0-9]+ )*PRIVATE KEY-----",
        r"sk-[a-zA-Z0-9_-]{32,}",
        r"AIza[0-9A-Za-z_-]{35}",
        r"(gh[pousr]_|github_pat_)[a-zA-Z0-9_]{30,}",
    ]
    result = subprocess.run(
        ["git", "grep", "--cached", "-I", "-l", "-E", "-e", "|".join(patterns)],
        stdout=subprocess.PIPE,
    )
    if result.returncode == 0:
        print("Possible credentials in tracked files:", file=sys.stderr)
        sys.stderr.buffer.write(result.stdout)
    elif result.returncode != 1:  # Git grep returns 1 for no matches.
        result.check_returncode()

    return int(bool(ignored) or result.returncode == 0)


if __name__ == "__main__":
    sys.exit(main())
