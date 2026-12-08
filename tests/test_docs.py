"""Check links in the repository's current documentation."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
CODE_SPAN = re.compile(r"(?<![`\\])(`+)(?!`)(?:[^\n]|\n(?![ \t]*\n))*?(?<!`)\1(?!`)")
LINK = re.compile(
    r"(?<![!\\])\[[^\[\]]*\]\(\s*"
    r"(?:<(?P<angled>[^<>]+)>|(?P<plain>(?:[^\s()<>]|\([^()\s]*\))+))"
    r"""(?:\s+(?:"[^"]*"|'[^']*'|\([^)]*\)))?\s*\)"""
)
URL_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")


def doc_files() -> list[Path]:
    paths = [ROOT / "README.md", ROOT / "CONTRIBUTING.md",
             *sorted((ROOT / "docs").glob("*.md")), ROOT / "hooks/README.md"]
    return [path for path in paths if path.is_file()]


def _without_fenced_code(text: str) -> str:
    """Leave empty lines in place of fences and their contents."""
    lines = []
    fence = ""
    for line in text.splitlines():
        match = FENCE.match(line)
        if fence:
            if match and match[1].startswith(fence) and not match[2].strip():
                fence = ""
            lines.append("")
        elif match and (match[1][0] == "~" or "`" not in match[2]):
            fence = match[1]
            lines.append("")
        else:
            lines.append(line)
    return "\n".join(lines)


def relative_links(text: str) -> list[tuple[int, str]]:
    prose = _without_fenced_code(text)
    prose = CODE_SPAN.sub(lambda match: " " + "\n" * match[0].count("\n"), prose)
    links = []
    for line_number, line in enumerate(prose.splitlines(), start=1):
        for match in LINK.finditer(line):
            target = match["angled"] or match["plain"]
            if not target.startswith("#") and not URL_SCHEME.match(target):
                links.append((line_number, target))
    return links


class LinkExtractionTests(unittest.TestCase):
    def test_finds_relative_links_and_skips_code_urls_and_anchors(self):
        text = (
            "[a](docs/a.md#x) `[b](nope.md)` [c](https://e.org) [d](#top)\n"
            "```\n"
            "[e](nope2.md)\n"
            "```\n"
            "[f](../f.md) [g](mailto:x@e.org) [h](/abs/setup.sh:31)\n"
        )
        self.assertEqual(
            relative_links(text),
            [(1, "docs/a.md#x"), (5, "../f.md"), (5, "/abs/setup.sh:31")],
        )


class DocsLinkTests(unittest.TestCase):
    def test_relative_links_resolve(self):
        broken = []
        for path in doc_files():
            for line, target in relative_links(path.read_text(encoding="utf-8")):
                if not (path.parent / target.split("#", 1)[0]).exists():
                    broken.append(f"{path.relative_to(ROOT)}:{line} -> {target}")
        self.assertEqual(broken, [])
