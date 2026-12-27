"""Check root guides against the PR merge base using committed Git objects only."""

import argparse
import posixpath
import re
import subprocess
import sys
from collections.abc import Iterator
from functools import cache
from urllib.parse import unquote, urlsplit

GUIDES = ("README.md", "CONTRIBUTING.md", "ARCHITECTURE.md")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
INLINE_CODE = re.compile(r"(`+).*?\1")
# Inline links, images and reference definitions, with optional angle brackets.
LINK = re.compile(
    r"(?:\]\(|^ {0,3}\[[^\]]+\]:)\s*(?:<([^>]+)>|((?:[^\s()]|\([^()]*\))+))"
)


def git(*arguments: str) -> bytes:
    """Never run a command or fetch a URL supplied by a document."""
    return subprocess.run(["git", *arguments], check=True, capture_output=True).stdout


def tree_at(commit: str) -> dict[str, str]:
    """Map regular files to blob IDs and directories to empty markers."""
    entries = {".": ""}
    for record in git("ls-tree", "-rtz", commit).split(b"\0")[:-1]:
        metadata, path = record.split(b"\t", 1)
        mode, kind, object_id = metadata.split()
        if mode.startswith(b"100") or kind == b"tree":
            entries[path.decode(errors="surrogateescape")] = (
                object_id.decode() if kind == b"blob" else ""
            )
    return entries


@cache
def markdown(blob: str) -> str:
    """Read only the selected revision, even for links outside the root guides."""
    return git("cat-file", "blob", blob).decode() if blob else ""


def prose(document: str) -> Iterator[str]:
    """Skip example blocks delimited by backticks or tildes."""
    fence = ""
    for line in document.splitlines():
        if fence:
            if line.strip().startswith(fence) and not line.strip().strip(fence[0]):
                fence = ""
        elif marker := FENCE.match(line):
            fence = marker.group(1)
        else:
            yield line
            continue
        yield ""  # Preserve source line numbers for findings.


@cache
def anchors(blob: str) -> set[str]:
    """Resolve common GitHub heading fragments, including repeated headings."""
    identifiers: set[str] = set()
    for line in prose(markdown(blob)):
        identifiers.update(re.findall(r"""<a\s+(?:name|id)=["']([^"']+)["']""", line))
        if heading := re.match(r"^ {0,3}#{1,6}\s+(.+)", line):
            title = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", heading.group(1))
            slug = re.sub(r"[^\w -]", "", title.lower()).strip().replace(" ", "-")
            identifier = slug
            suffix = 1
            while identifier in identifiers:
                identifier = f"{slug}-{suffix}"
                suffix += 1
            identifiers.add(identifier)
    return identifiers


def link_exists(guide: str, link: str, entries: dict[str, str]) -> bool:
    """Check repository paths and Markdown headings without following symlinks."""
    target = urlsplit(link)
    if target.scheme or target.netloc or target.path.startswith("/"):
        return True
    path = posixpath.normpath(unquote(target.path) or guide)
    if path not in entries:
        return False
    if target.fragment and path.lower().endswith(".md"):
        return unquote(target.fragment) in anchors(entries[path])
    return True


def problems(base: str, head: str) -> Iterator[str]:
    """Compare all required guides with the common ancestor, even for docs-only PRs."""
    ancestor = git("merge-base", base, head).decode().strip()
    original = tree_at(ancestor)
    proposed = tree_at(head)
    for guide in GUIDES:
        contents = markdown(proposed.get(guide, ""))
        if not contents.strip():
            yield f"{guide} must exist at the repository root and contain text."
            continue
        previous = markdown(original.get(guide, ""))
        if "".join(previous.split()) == "".join(contents.split()):
            yield f"{guide} needs a substantive update for this pull request."
        for number, line in enumerate(prose(contents), 1):
            for match in LINK.finditer(INLINE_CODE.sub("", line)):
                link = match.group(1) or match.group(2)
                if not link_exists(guide, link, proposed):
                    yield f"{guide}:{number} repair the broken link to {link!r}."


def main() -> int:
    """Exit 1 for documentation findings and 2 when comparison is unavailable."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base")
    parser.add_argument("head")
    revisions = parser.parse_args()
    try:
        findings = list(problems(revisions.base, revisions.head))
    except (OSError, subprocess.CalledProcessError, ValueError):
        print(
            "Cannot check guides. Fetch full Git history and verify both revisions, "
            "UTF-8 documents and link syntax.",
            file=sys.stderr,
        )
        return 2
    for finding in findings:
        print(finding, file=sys.stderr)
    return int(bool(findings))


if __name__ == "__main__":
    sys.exit(main())
