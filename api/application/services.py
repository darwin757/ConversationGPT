"""Application behavior independent of HTTP and database drivers."""

from asyncio import timeout
from collections.abc import Awaitable, Callable


def local_reply(prompt: str) -> str:
    """Echo a validated prompt verbatim without sending it to a model."""
    return "Local demo: " + prompt


class ReadinessService:
    """Give each readiness request a fresh probe and a bounded time budget."""

    def __init__(self, probe_database: Callable[[], Awaitable[bool]]) -> None:
        self.probe_database = probe_database

    async def is_ready(self) -> bool:
        """Bound the entire probe, including name resolution and the SQL query."""
        try:
            async with timeout(3):
                return await self.probe_database()
        except TimeoutError:
            return False
