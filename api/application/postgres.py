"""PostgreSQL readiness adapter for the local Compose stack."""

import asyncio
import os
from pathlib import Path

import psycopg


async def probe_database() -> bool:
    """Verify a real query without propagating database or secret details."""
    try:
        password_file = Path(os.environ["POSTGRES_PASSWORD_FILE"])
        # Keep the readiness deadline responsive even if the mount is slow.
        contents = await asyncio.to_thread(password_file.read_text, encoding="utf-8")
        password = contents.rstrip("\r\n")
        if not password.strip() or "\x00" in password:
            return False

        # libpq reads PGHOST, PGDATABASE and PGUSER from the environment.
        async with await psycopg.AsyncConnection.connect(
            password=password, connect_timeout=2, autocommit=True
        ) as connection:
            cursor = await connection.execute("SELECT 1")
            return await cursor.fetchone() == (1,)
    except (KeyError, OSError, ValueError, psycopg.Error):
        return False
