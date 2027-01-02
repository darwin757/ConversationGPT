"""Unit tests for local services without HTTP or a database."""

import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from application.services import ReadinessService, local_reply


class ServiceTests(unittest.IsolatedAsyncioTestCase):
    def test_local_reply_preserves_each_character(self) -> None:
        self.assertEqual(local_reply(" \nHello!\t"), "Local demo:  \nHello!\t")

    async def test_each_call_rechecks_the_database(self) -> None:
        probe = AsyncMock(side_effect=[False, True])
        service = ReadinessService(probe)

        self.assertFalse(await service.is_ready())
        self.assertTrue(await service.is_ready())
        self.assertEqual(probe.await_count, 2)

    async def test_caller_cancellation_and_unexpected_errors_propagate(self) -> None:
        for failure in (asyncio.CancelledError(), RuntimeError("probe bug")):
            with self.subTest(failure=type(failure).__name__):
                service = ReadinessService(AsyncMock(side_effect=failure))
                with self.assertRaises(type(failure)) as raised:
                    await service.is_ready()
                self.assertIs(raised.exception, failure)

    async def test_stalled_query_is_cancelled_at_three_seconds(self) -> None:
        released = asyncio.Event()

        async def stalled_probe() -> bool:
            try:
                await asyncio.Event().wait()
                return True
            finally:
                released.set()

        service = ReadinessService(stalled_probe)
        # Keep the real asyncio cancellation machinery, but expire the timer
        # on the next loop iteration. The outer guard bounds a broken test.
        with patch(
            "application.services.timeout", return_value=asyncio.timeout(0)
        ) as budget:
            async with asyncio.timeout(1):
                self.assertFalse(await service.is_ready())

        budget.assert_called_once_with(3)
        self.assertTrue(released.is_set())
