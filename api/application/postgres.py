"""PostgreSQL readiness adapter for the local Compose stack."""

import asyncio
import os
from pathlib import Path

import psycopg


async def probe_database() -> bool:
    """Read the mounted credential and check SELECT 1 on a fresh connection.

    The two-second connection timeout is part of the service's overall budget.
    Close the connection on exit. Return False for invalid configuration,
    unreadable credentials or driver failures without exposing their details.
    """
    try:
        password_file = Path(os.environ["POSTGRES_PASSWORD_FILE"])
        # A slow mount must not block the event loop. The worker can still
        # finish reading after the service stops waiting for this probe.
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
