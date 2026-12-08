"""Check links in the repository's current documentation."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
CODE_SPAN = re.compile(r"(?<![`\\])(`+)(?!`)(?:[^\n]|\n(?![ \t]*\n))*?(?<!`)\1(?!`)")
LABEL_CHAR = r"(?:[^\[\]\n]|\n(?![ \t]*\n))"
LINK = re.compile(
    rf"(?<![!\\])\[(?:{LABEL_CHAR}|\[{LABEL_CHAR}*\])*\]\(\s*"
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
    for match in LINK.finditer(prose):
        target = match["angled"] or match["plain"]
        if not target.startswith("#") and not URL_SCHEME.match(target):
            line_number = prose.count("\n", 0, match.start()) + 1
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

    def test_finds_links_whose_text_wraps_and_skips_other_code_forms(self):
        text = (
            "[Verification\n"
            "status](wrapped.md)\n"
            "[see [1]](x.md)\n"
            "~~~markdown\n"
            "[fenced](nope1.md)\n"
            "~~~\n"
            "``[double backticks](nope2.md)`` [after code](same.md)\n"
            "`code across\n"
            "lines hides [this link](nope3.md)`\n"
            "[after multiline code](later.md)\n"
            "[separate\n"
            "\n"
            "paragraphs](nope4.md)\n"
        )
        self.assertEqual(
            relative_links(text),
            [(1, "wrapped.md"), (3, "x.md"), (7, "same.md"), (10, "later.md")],
        )


class DocsLinkTests(unittest.TestCase):
    def test_relative_links_resolve(self):
        paths = doc_files()
        self.assertIn(ROOT / "README.md", paths)
        broken = []
        for path in paths:
            for line, target in relative_links(path.read_text(encoding="utf-8")):
                if not (path.parent / target.split("#", 1)[0]).exists():
                    broken.append(f"{path.relative_to(ROOT)}:{line} -> {target}")
        self.assertEqual(broken, [])
