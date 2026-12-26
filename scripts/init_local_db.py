"""Create the local Compose secret once, preserving access to an existing volume."""

import os
import secrets
from pathlib import Path


def main():
    directory = Path(__file__).resolve().parents[1] / ".secrets"
    directory.mkdir(mode=0o700, exist_ok=True)
    if os.name == "posix" and directory.stat().st_mode & 0o077:
        raise SystemExit("Make .secrets private with chmod 700 .secrets before continuing.")
    password = directory / "db_password"
    try:
        with password.open("x", encoding="ascii") as output:
            output.write(secrets.token_hex(32) + "\n")
    except FileExistsError:
        if not password.is_file() or not password.stat().st_size:
            raise SystemExit("Check .secrets/db_password before starting the database.")
        print("Keeping the existing database password.")
        return

    # Compose bind-mounts the file under two different container UIDs.
    # Only the owner can traverse its parent directory on the host.
    password.chmod(0o444)
    print("Created the local database password in .secrets/db_password.")


if __name__ == "__main__":
    main()
