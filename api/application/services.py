"""Application behavior independent of HTTP and database drivers."""

from asyncio import timeout
from collections.abc import Awaitable, Callable


def local_reply(prompt: str) -> str:
    """Prefix one validated prompt with the demo label, preserving every character."""
    return "Local demo: " + prompt


class ReadinessService:
    """Give each readiness request a fresh probe and a bounded time budget."""

    def __init__(self, probe_database: Callable[[], Awaitable[bool]]) -> None:
        """Accept an async probe that returns False for expected storage failures."""
        self.probe_database = probe_database

    async def is_ready(self) -> bool:
        """Run one fresh probe with a three-second budget for all its I/O.

        A timeout reports False. Caller cancellation and unexpected probe
        errors propagate so the service cannot hide a programming fault.
        """
        try:
            async with timeout(3):
                return await self.probe_database()
        except TimeoutError:
            return False
