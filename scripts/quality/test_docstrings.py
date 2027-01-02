"""Exercise public method documentation against the repository's Ruff rules."""

import subprocess
import sys
import unittest


class DocumentationTests(unittest.TestCase):
    def test_public_service_method_requires_a_docstring(self) -> None:
        for comment, expected in (
            ("# Check the room.", "D102"),
            ('"""   """', "D419"),
            ('"""Return True when the room accepts more seats."""', None),
        ):
            with self.subTest(comment=comment):
                source = f'''"""Room capacity rules."""

class Room:
    """Keep a fixed number of seats."""

    def has_space(self) -> bool:
        {comment}
        return True
'''
                result = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "ruff",
                        "check",
                        "--stdin-filename",
                        "api/application/services.py",
                        "-",
                    ],
                    input=source,
                    text=True,
                    capture_output=True,
                )
                if expected:
                    self.assertEqual(result.returncode, 1, result.stderr)
                    self.assertIn(expected, result.stdout)
                else:
                    self.assertEqual(
                        result.returncode, 0, result.stdout + result.stderr
                    )
