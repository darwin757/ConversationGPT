"""Offline smoke tests for the Flask application and its browser contract."""

import unittest
from unittest.mock import patch

from app import app


class ChatRouteTest(unittest.TestCase):
    @patch("app.get_chatgpt_response", return_value="Hello from a stub")
    def test_chat_accepts_one_prompt(self, respond):
        with app.test_client() as client:
            response = client.post("/chat", json={"prompt": "Hello"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"response": "Hello from a stub"})
        respond.assert_called_once_with("Hello")


if __name__ == "__main__":
    unittest.main()
