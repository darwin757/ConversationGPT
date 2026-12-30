"""Create the local Compose secret once, preserving access to an existing volume."""

import os
import secrets
from pathlib import Path


def validate_existing_password(password_file: Path) -> None:
    """Reject invalid inputs without following links or replacing an existing secret."""
    recovery_message = (
        "Check .secrets/db_password and restore the original password for this volume."
    )
    if password_file.is_symlink() or not password_file.is_file():
        raise SystemExit(recovery_message)
    try:
        password = password_file.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        raise SystemExit(recovery_message) from None
    if not password.strip() or "\x00" in password:
        raise SystemExit(recovery_message)


def initialize_database_password(directory: Path) -> None:
    """Keep the original password when the database volume outlives its containers."""
    if directory.is_symlink():
        raise SystemExit("Use a private directory for .secrets instead of a link.")
    directory.mkdir(mode=0o700, exist_ok=True)
    if os.name == "posix" and directory.stat().st_mode & 0o077:
        raise SystemExit(
            "Make .secrets private with chmod 700 .secrets before continuing."
        )

    password_file = directory / "db_password"
    try:
        with password_file.open("x", encoding="ascii") as output:
            output.write(secrets.token_hex(32) + "\n")
    except FileExistsError:
        validate_existing_password(password_file)
        print("Keeping the existing database password.")
        return

    # Compose bind-mounts the file under two different container UIDs.
    # Only the owner can traverse its parent directory on the host.
    password_file.chmod(0o444)
    print("Created the local database password in .secrets/db_password.")


if __name__ == "__main__":
    initialize_database_password(Path(__file__).resolve().parents[1] / ".secrets")
