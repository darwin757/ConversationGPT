"""Verify the documentation guard against disposable Git history."""

import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import check_documentation

CHECKER = Path(check_documentation.__file__).resolve()
GUIDES = ("README.md", "CONTRIBUTING.md", "ARCHITECTURE.md")


class DocumentationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repository = Path(self.enterContext(TemporaryDirectory()))
        self.run_git("init", "--quiet")
        self.run_git("config", "user.name", "Documentation tests")
        self.run_git("config", "user.email", "tests@example.invalid")
        for guide in GUIDES:
            self.write(guide, "# Original\n")
        self.base = self.commit()
        for guide in GUIDES:
            self.write(guide, "# Updated guide\n")

    def write(self, name: str, contents: str) -> None:
        path = self.repository / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(contents, encoding="utf-8")

    def run_git(self, *arguments: str) -> str:
        return subprocess.run(
            ["git", *arguments],
            cwd=self.repository,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    def commit(self) -> str:
        self.run_git("add", "--all")
        self.run_git("commit", "--no-gpg-sign", "--quiet", "-m", "Fixture")
        return self.run_git("rev-parse", "HEAD")

    def check(self, head: str, expected_exit: int = 1) -> str:
        result = subprocess.run(
            [sys.executable, CHECKER, self.base, head],
            cwd=self.repository,
            check=False,
            timeout=10,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, expected_exit, result.stderr)
        return result.stderr

    def test_docs_only_change_with_local_links_and_code_examples(self) -> None:
        self.write("docs/My guide.md", "## Quick start!\n## Quick start!\n")
        self.write(
            "README.md",
            """# Updated guide
[section](#updated-guide)
<a id="custom-target"></a>
[jump](#custom-target)
[run](./docs/My%20guide.md?plain=1#quick-start "Go")
[again](<docs/My guide.md#quick-start-1>)
[folder](docs/)
[remote](https://example.invalid/missing)
[other](//example.invalid/file)
[contact](mailto:test@example.invalid)
`[example](absent.md)`
```md
[missing](absent.md)
```
~~~
[missing](absent.md)
~~~
[guide]: CONTRIBUTING.md#updated-guide
""",
        )
        self.check(self.commit(), expected_exit=0)

    def test_check_uses_merge_base_and_ignores_uncommitted_edits(self) -> None:
        self.write("CONTRIBUTING.md", "# Original\n")
        feature = self.commit()
        self.run_git("switch", "--detach", self.base)
        self.write("CONTRIBUTING.md", "# Another change on the base branch\n")
        self.base = self.commit()
        messages = self.check(feature)
        self.assertIn("CONTRIBUTING.md", messages)
        self.assertNotIn("README.md", messages)

    def test_empty_renamed_or_whitespace_only_changes_fail(self) -> None:
        self.write("README.md", " \n\t\n")
        self.write("CONTRIBUTING.md", "  #   Original  \n\n")
        (self.repository / "ARCHITECTURE.md").rename(self.repository / "DESIGN.md")
        messages = self.check(self.commit())
        for guide in GUIDES:
            self.assertIn(guide, messages)

    def test_reports_missing_paths_and_fragments_at_the_head_revision(self) -> None:
        self.write(
            "README.md",
            """# Updated guide
![image](absent.png)
[location](CONTRIBUTING.md#removed)
[fragment](#gone)
[id]: ../outside.md
""",
        )
        head = self.commit()
        self.write("absent.png", "untracked")
        self.write("CONTRIBUTING.md", "# Removed")
        messages = self.check(head)
        for target in ("absent.png", "#removed", "#gone", "../outside.md"):
            self.assertIn(target, messages)
        self.assertIn("README.md", messages)

    @unittest.skipUnless(os.name == "posix", "Symlink permissions vary on Windows")
    def test_symlink_cannot_substitute_for_a_guide(self) -> None:
        guide = self.repository / "README.md"
        guide.unlink()
        guide.symlink_to("CONTRIBUTING.md")
        self.assertIn("README.md", self.check(self.commit()))

    def test_missing_history_is_a_check_failure(self) -> None:
        messages = self.check("1" * 40, expected_exit=2)
        self.assertIn("history", messages)
        self.assertNotIn("Traceback", messages)
