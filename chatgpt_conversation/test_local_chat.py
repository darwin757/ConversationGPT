"""Cover chat behavior independently of Flask's request parsing."""

import unittest

from local_chat import InvalidPromptError, reply_to_prompt


class LocalChatTests(unittest.TestCase):
    def test_multiline_prompt_is_preserved(self) -> None:
        self.assertEqual(
            reply_to_prompt("  First\nSecond  "), "Local demo:   First\nSecond  "
        )

    def test_invalid_prompts_are_rejected_without_coercion(self) -> None:
        for prompt in (
            None,
            False,
            0,
            ["private"],
            {"message": "private"},
            "",
            " \n\t",
            "\u2003",
        ):
            with self.subTest(prompt=prompt), self.assertRaises(InvalidPromptError):
                reply_to_prompt(prompt)
