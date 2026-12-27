"""Verify the Flask compatibility endpoint with no provider or network access."""

import unittest
from unittest.mock import patch

from app import app


class ChatRouteTest(unittest.TestCase):
    def setUp(self) -> None:
        self.enterContext(patch.dict(app.config, TESTING=True))
        self.client = app.test_client()
        for operation in ("socket.getaddrinfo", "socket.socket.connect"):
            network_call = self.enterContext(
                patch(
                    operation, side_effect=AssertionError("Unexpected network access")
                )
            )
            self.addCleanup(network_call.assert_not_called)

    def test_chat_preserves_the_original_prompt_in_the_local_reply(self) -> None:
        response = self.client.post("/chat", json={"prompt": "  Hello, 世界!  "})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json(), {"response": "Local demo:   Hello, 世界!  "}
        )

    def test_invalid_prompts_fail_without_disclosing_the_input(self) -> None:
        for payload in (
            {},
            ["private"],
            {"prompt": None},
            {"prompt": 42},
            {"prompt": ["private"]},
            {"prompt": ""},
            {"prompt": " \t\n"},
        ):
            with self.subTest(payload=payload):
                response = self.client.post("/chat", json=payload)
                self.assertEqual(response.status_code, 422)
                self.assertEqual(
                    response.get_json(), {"detail": "Provide a nonblank string prompt."}
                )

    def test_malformed_json_and_unsupported_media_types_are_redacted(self) -> None:
        for body, content_type in (
            ('{"prompt": "private"', "application/json"),
            ("private", "text/plain"),
        ):
            with self.subTest(content_type=content_type):
                response = self.client.post(
                    "/chat", data=body, content_type=content_type
                )
                self.assertEqual(response.status_code, 422)
                self.assertEqual(
                    response.get_json(), {"detail": "Provide a nonblank string prompt."}
                )
