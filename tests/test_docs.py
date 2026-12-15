"""Check links, heading anchors and the skill tables in current documentation."""

from html import unescape
from html.entities import html5
import importlib.util
import re
import unicodedata
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "sync_project_configs", ROOT / "scripts" / "sync_project_configs.py")
_sync = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_sync)
REPORTING_LINKS = (
    "CONTRIBUTING.md#issues-and-pull-requests",
    "SECURITY.md#report-privately",
)
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
CODE_SPAN = re.compile(r"(?<![`\\])(`+)(?!`)(?:[^\n]|\n(?![ \t]*\n))*?(?<!`)\1(?!`)")
LABEL_CHAR = r"(?:[^\[\]\n]|\n(?![ \t]*\n))"
LINK = re.compile(
    rf"(?<![!\\])\[(?P<label>(?:{LABEL_CHAR}|\[{LABEL_CHAR}*\])*)\]\(\s*"
    r"(?:<(?P<angled>[^<>]+)>|(?P<plain>(?:[^\s()<>]|\([^()\s]*\))+))"
    r"""(?:\s+(?:"[^"]*"|'[^']*'|\([^)]*\)))?\s*\)"""
)
UNCHECKED_LINK_MARKUP = re.compile(
    # A footnote definition ([^1]: text) is not a link definition.
    r"^ {0,3}\[(?!\^)(?:[^\[\]\\\n]|\\[^\n])+\]:|\bhref\s*=",
    re.MULTILINE | re.IGNORECASE,
)
ATX_HEADING = re.compile(r"^ {0,3}#{1,6}[ \t]+(.+)$", re.MULTILINE)
FRONT_MATTER = re.compile(r"\A---[ \t]*\n.*?^(?:---|\.\.\.)[ \t]*$", re.MULTILINE | re.DOTALL)
COMMENT_BLOCK = re.compile(r"^ {0,3}<!--.*?(?:-->[^\n]*|\Z)", re.MULTILINE | re.DOTALL)
UNDERSCORE_EMPHASIS = r"(?<![\\\w])(?P<under>_{1,3})(?![\s_])(?P<em>.*?[^\s_])(?P=under)(?!\w)"
INLINE_HTML = (
    r"""(?<!\\)(?P<tag><!--.*?-->|</?[A-Za-z][A-Za-z0-9-]*"""
    r"""(?:[ \t](?:[^<>"'\n]|"[^"\n]*"|'[^'\n]*')*)?/?>)"""
)
CHARACTER_REFERENCE = (
    r"(?<!\\)&(?:(?P<named_ref>[A-Za-z][A-Za-z0-9]*;)|(?P<numeric_ref>#(?:[0-9]{1,7}|[xX][0-9a-fA-F]{1,6});))"
)
# Match code spans first so punctuation and markup inside code stay literal.
HEADING_INLINE = re.compile(
    rf"{CODE_SPAN.pattern}|{LINK.pattern}|{UNDERSCORE_EMPHASIS}|{INLINE_HTML}|{CHARACTER_REFERENCE}"
)
URL_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
REFERENCES = "docs/references.md"
SOURCE_ROW = re.compile(r"^\|[ \t]*\[`([a-z0-9-]+)`\]\(#([^)]+)\)[ \t]*\|")
DISCLOSURES = "docs/skills.md"
DISCLOSURE_HEADING = "## What each skill runs, fetches, sends and writes"
DISCLOSURE_COLUMNS = ["Skill", "Runs", "Fetches", "Sends", "Writes"]
DISCLOSURE_LINK = re.compile(r"\[([a-z0-9-]+)\]\(\.\./skills/\1/SKILL\.md\)")

PROTECTED = {
    "docs/references.md": (
        "## Bundled materials",
        "### Multica's Karpathy-inspired guidelines",
        "### Anthropic frontend-design",
        "### Robert C. Martin's ub-mode",
        "### Fabio Akita's my-skills",
        "### Optional installer catalog",
        "### Manual options",
    ),
    "AGENTS.md": (
        "## Edit only the canonical sources",
        "## Verify before you claim done",
    ),
    "hooks/README.md": (
        "## Installer",
        "## Verification status",
        "#### Opt-in: leave the Git guard to the profile (`--use-profile-git-guard`)",
        "## Scratch registry (Stop)",
    ),
    "docs/verification.md": (
        "### Hooks",
        "### Subagents",
        "## Reproduce the checks",
        "### Local workflow checks",
        "### Hosted workflow runs",
    ),
    "docs/skills.md": (
        "## How a skill starts",
        "## What each skill needs",
        DISCLOSURE_HEADING,
    ),
    "docs/hooks.md": (
        "## Turn hooks off",
        "## Register temporary files",
    ),
    "README.md": (
        "## Install",
        "### What a run changes in your profile",
        "## Update",
        "## Uninstall",
    ),
    "CONTRIBUTING.md": (
        "## Review an upstream update",
        "## Run the checks",
        "## Publish a release",
    ),
}


def doc_files() -> list[Path]:
    paths = [ROOT / "README.md", ROOT / "CONTRIBUTING.md", ROOT / "AGENTS.md",
             ROOT / "SECURITY.md", ROOT / "TEAMS.md", *sorted((ROOT / "docs").glob("*.md")),
             ROOT / "hooks/README.md"]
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


def _blank_lines(match):
    return "\n" * match[0].count("\n")


def _heading_text(title):
    def visible(span):
        inner = span["em"] if span["em"] is not None else span["label"]
        if inner is not None:
            return _heading_text(inner)
        if span["tag"] is not None:
            return ""
        if span["named_ref"] is not None:
            return html5.get(span["named_ref"], span[0])
        if span["numeric_ref"] is not None:
            return unescape(span[0])
        return span[0]

    return HEADING_INLINE.sub(visible, title)


def heading_anchors(text: str) -> set[str]:
    """Approximate GitHub anchors for headings that start with hashes.

    Setext headings are outside this check. Padded code spans, reference links,
    images and raw HTML blocks other than comments are processed as source text.
    A fence marker inside an HTML comment can hide headings that follow it.
    The anchor keeps letters, marks, decimal digits, connector punctuation
    and hyphens, and turns spaces into hyphens. GitHub's treatment of dropped
    letter numbers such as U+2163 is unverified here.
    """
    numbers = {}
    prose = _without_fenced_code(FRONT_MATTER.sub(_blank_lines, text, count=1))
    for match in ATX_HEADING.finditer(COMMENT_BLOCK.sub(_blank_lines, prose)):
        title = re.sub(r"(?:^|[ \t]+)#+[ \t]*$", "", match[1]).strip()
        kept = []
        for char in _heading_text(title).lower():
            category = unicodedata.category(char)
            if category[0] in "LM" or category in ("Nd", "Pc") or char in "- ":
                kept.append(char)
        base = "".join(kept).replace(" ", "-")
        anchor = base
        while anchor in numbers:
            numbers[base] += 1
            anchor = f"{base}-{numbers[base]}"
        numbers[anchor] = 0
    return set(numbers)


def _without_code(text: str) -> str:
    return CODE_SPAN.sub(lambda match: " " + "\n" * match[0].count("\n"), _without_fenced_code(text))


def relative_links(text: str) -> list[tuple[int, str]]:
    return _relative_links(_without_code(text))


def _relative_links(prose: str) -> list[tuple[int, str]]:
    links = []
    for match in LINK.finditer(prose):
        target = match["angled"] or match["plain"]
        if not URL_SCHEME.match(target):
            line_number = prose.count("\n", 0, match.start()) + 1
            links.append((line_number, target))
    return links


def relative_link_problems(paths: list[Path], root: Path) -> list[str]:
    """Check targets of inline Markdown links outside code spans and fences.

    Skip images, targets with a URL scheme and links immediately preceded
    by a backslash. The check handles at most one level of nesting in labels
    and skips escaped brackets in labels and escaped quotes in titles.
    Absolute paths resolve on the local file system. Compare fragments as
    written on .md files only. Flag single-line reference labels at the start
    of a prose line and HTML href assignments.
    """
    anchors, broken = {}, []
    for path in paths:
        prose = _without_code(path.read_text(encoding="utf-8"))
        for match in UNCHECKED_LINK_MARKUP.finditer(prose):
            line = prose.count("\n", 0, match.start()) + 1
            broken.append(f"{path.relative_to(root)}:{line} -> use inline Markdown links "
                          "or put syntax examples in code spans or fences")
        for line, target in _relative_links(prose):
            filename, _, fragment = target.partition("#")
            linked = (path.parent / (filename or path.name)).resolve()
            valid = linked.exists()
            if valid and fragment and linked.suffix.lower() == ".md" and linked.is_file():
                if linked not in anchors:
                    anchors[linked] = heading_anchors(linked.read_text(encoding="utf-8"))
                valid = fragment in anchors[linked]
            if not valid:
                broken.append(f"{path.relative_to(root)}:{line} -> {target}")
    return broken


def reference_problem(line, rule):
    return f"{REFERENCES}:{line}:1: {rule}"


def source_row_problems(section, start, folders, anchors):
    seen, problems = set(), []
    for line, row in enumerate(section.split("\n"), start):
        if not row.startswith("|") or row.startswith("| Skill |") or not row.strip("|:- \t"):
            continue
        match = SOURCE_ROW.match(row)
        if not match:
            problems.append(reference_problem(line, "invalid skill source row"))
            continue
        skill, anchor = match.groups()
        if skill in seen:
            problems.append(reference_problem(line, f"duplicate source row for {skill}"))
        if skill not in folders:
            problems.append(reference_problem(line, f"source row has no skill folder for {skill}"))
        if anchor not in anchors:
            problems.append(reference_problem(line, "source row anchor must match a heading"))
        seen.add(skill)
    return problems + [reference_problem(start - 1, f"missing source row for {skill}")
                       for skill in sorted(folders - seen)]


def reference_catalog_problems(text, folders):
    prose = _without_fenced_code(text)
    catalog = re.search(r"^## Bundled materials\n(.*?)(?=^### )", prose, re.MULTILINE | re.DOTALL)
    if not catalog:
        return [reference_problem(1, "expected a Bundled materials section before the first subheading")]
    heading = prose.count("\n", 0, catalog.start()) + 1
    section = catalog[1]
    count = re.search(r"^This clone includes ([0-9]+) skills\b", section, re.MULTILINE)
    problems = []
    if not count or int(count[1]) != len(folders):
        line = heading + 1 + section.count("\n", 0, count.start()) if count else heading
        problems.append(reference_problem(line, "stated skill count must equal the folder count"))
    problems.extend(source_row_problems(section, heading + 1, folders, heading_anchors(text)))
    links = {target for _, target in relative_links(text)}
    problems.extend(reference_problem(heading, f"missing local SKILL.md link for {skill}")
                    for skill in sorted(folders) if f"../skills/{skill}/SKILL.md" not in links)
    return problems


def disclosure_problem(line, rule):
    return f"{DISCLOSURES}:{line}:1: {rule}"


def disclosure_row_problems(rows, heading, folders):
    seen, problems = set(), []
    for line, cells in rows:
        if len(cells) != len(DISCLOSURE_COLUMNS):
            problems.append(disclosure_problem(line, "disclosure row must have five cells"))
            continue
        # A link inside a code span or an HTML comment is not shown as a link.
        if not all(cell == "None" or LINK.search(re.sub(r"<!--.*?-->", " ", CODE_SPAN.sub(" ", cell)))
                   for cell in cells[1:]):
            problems.append(disclosure_problem(line, "disclosure cell must be None or link to its source"))
            continue
        match = DISCLOSURE_LINK.fullmatch(cells[0])
        if not match:
            problems.append(disclosure_problem(line, "disclosure row must link to its skill's SKILL.md"))
            continue
        skill = match[1]
        if skill in seen:
            problems.append(disclosure_problem(line, f"duplicate disclosure row for {skill}"))
        if skill not in folders:
            problems.append(disclosure_problem(line, f"disclosure row has no skill folder for {skill}"))
        seen.add(skill)
    return problems + [disclosure_problem(heading, f"missing disclosure row for {skill}")
                       for skill in sorted(folders - seen)]


def disclosure_cells(row):
    row = row.strip().removeprefix("|").removesuffix("|")
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", row)]


def is_table_delimiter(cells, column_count):
    return len(cells) == column_count and all(re.fullmatch(r":?-+:?", cell) for cell in cells)


def extra_disclosure_problems(lines):
    problems = []
    previous_cells = []
    for line, row in lines:
        cells = disclosure_cells(row) if "|" in row else []
        if previous_cells and is_table_delimiter(cells, len(previous_cells)):
            problems.append(disclosure_problem(line - 1, "second table in disclosure section"))
        if cells and DISCLOSURE_LINK.fullmatch(cells[0]):
            problems.append(disclosure_problem(line, "disclosure row outside the table"))
        previous_cells = cells
    return problems


def skill_disclosure_problems(text, folders):
    """Check the table under the disclosure heading.

    Fenced code and HTML comments are removed first. A table inside another
    raw HTML block, such as lines that directly follow ``<div>``, is read as
    a table although GitHub shows it as text.
    """
    prose = COMMENT_BLOCK.sub(_blank_lines, _without_fenced_code(text))
    sections = list(re.finditer(rf"^{re.escape(DISCLOSURE_HEADING)}(?:\n|\Z)(.*?)(?=^## |\Z)",
                                prose, re.MULTILINE | re.DOTALL))
    if not sections:
        return [disclosure_problem(1, "missing skill disclosure section")]
    # GitHub renders these forms as the same heading: closing hashes, leading or trailing spaces.
    repeated = re.findall(rf"^ {{0,3}}##[ \t]+{re.escape(DISCLOSURE_HEADING[3:])}(?:[ \t]+#+)?[ \t]*$",
                          prose, re.MULTILINE)
    if len(sections) > 1 or len(repeated) > 1:
        return [disclosure_problem(1, "skill disclosure section appears more than once")]
    section = sections[0]
    heading = prose.count("\n", 0, section.start()) + 1
    rows, after = [], []
    lines = enumerate(section[1].splitlines(), heading + 1)
    for line, row in lines:
        if re.match(r" {0,3}\|", row):
            rows.append((line, disclosure_cells(row)))
        elif rows:
            if row.strip() and not ATX_HEADING.match(row):
                after.append(disclosure_problem(line, "disclosure table must be followed by a blank line"))
            break
    if (len(rows) < 2 or rows[0][1] != DISCLOSURE_COLUMNS
            or not is_table_delimiter(rows[1][1], len(DISCLOSURE_COLUMNS))):
        return [disclosure_problem(heading, "expected a table with Skill, Runs, Fetches, Sends and Writes")]
    return disclosure_row_problems(rows[2:], heading, folders) + after + extra_disclosure_problems(lines)


def _rule_entry_problems(target: str, globs: list[str], items: list[str]) -> list[str]:
    matched = [item for item in items
               if target in {url for _, url in relative_links(item)}]
    if len(matched) != 1:
        return [f"{target}: expected 1 index entry in Root-file rules, found {len(matched)}"]
    prefix, sep, suffix = matched[0].partition("→")
    if not sep or target not in {url for _, url in relative_links(suffix)}:
        return [f"{target}: index entry must list patterns before '→' and link to {target} after it"]
    observed = set(re.findall(r"`([^`]+)`", prefix))
    expected = set(globs)
    problems = []
    if expected - observed:
        problems.append(f"{target}: missing pattern(s): {', '.join(sorted(expected - observed))}")
    if observed - expected:
        problems.append(f"{target}: unexpected pattern(s): {', '.join(sorted(observed - expected))}")
    return problems


def rule_index_problems(text: str, rules: dict[str, list[str]]) -> list[str]:
    prose = _without_fenced_code(text)
    parts = re.split(r"(?m)^## Root-file rules\b[^\n]*\n?", prose, maxsplit=1)
    if len(parts) < 2:
        return ["AGENTS.md: missing '## Root-file rules' section"]
    section = re.split(r"(?m)^## ", parts[1], maxsplit=1)[0]
    items = [item.split("\n\n", 1)[0] for item in re.split(r"(?m)^- ", section)[1:]]
    problems = []
    for target, globs in sorted(rules.items()):
        problems.extend(_rule_entry_problems(target, globs, items))
    links = {url for _, url in relative_links(text)}
    for required in REPORTING_LINKS:
        if required not in links:
            problems.append(f"AGENTS.md: missing reporting link {required}")
    return problems


class ReferenceCatalogCheckerTests(unittest.TestCase):
    def test_reports_stale_count_duplicate_row_missing_heading_and_missing_link(self):
        text = (
            "## Bundled materials\n"
            "This clone includes 1 skills.\n"
            "| Skill | Source | License | Open doubt |\n"
            "| --- | --- | --- | --- |\n"
            "| [`demo`](#a-source) | A | MIT | |\n"
            "| [`demo`](#gone) | B | MIT | |\n"
            "### A source\n"
            "[Local skill](../skills/demo/SKILL.md)\n"
        )
        self.assertEqual(reference_catalog_problems(text, {"demo", "second"}), [
            "docs/references.md:2:1: stated skill count must equal the folder count",
            "docs/references.md:6:1: duplicate source row for demo",
            "docs/references.md:6:1: source row anchor must match a heading",
            "docs/references.md:1:1: missing source row for second",
            "docs/references.md:1:1: missing local SKILL.md link for second",
        ])

    def test_reports_ghost_and_malformed_source_rows(self):
        text = (
            "## Bundled materials\n"
            "This clone includes 1 skills.\n"
            "| [`demo`](#a-source) | A | MIT | |\n"
            "| [`ghost`](#a-source) | B | MIT | |\n"
            "| `malformed` | C | MIT | |\n"
            "### A source\n"
            "[Local skill](../skills/demo/SKILL.md)\n"
        )
        self.assertEqual(reference_catalog_problems(text, {"demo"}), [
            "docs/references.md:4:1: source row has no skill folder for ghost",
            "docs/references.md:5:1: invalid skill source row",
        ])


class SkillDisclosureCheckerTests(unittest.TestCase):
    table = (
        "## What each skill runs, fetches, sends and writes\n"
        "The table covers the bundled skills.\n"
        "| Skill | Runs | Fetches | Sends | Writes |\n"
        "|---|---|---|---|---|\n"
        "| [demo](../skills/demo/SKILL.md) | None | None | None | None |\n"
    )

    def test_accepts_a_complete_table_and_ignores_other_sections(self):
        text = (
            "## Other section\n"
            "| [ghost](../skills/ghost/SKILL.md) | None | None | None | None |\n"
            + self.table
            + "\n## Following section\n"
            "| [demo](../skills/demo/SKILL.md) | None | None | None | None |\n"
        )
        self.assertEqual(skill_disclosure_problems(text, {"demo"}), [])

    def test_reports_duplicate_ghost_and_missing_rows(self):
        text = self.table + (
            "| [demo](../skills/demo/SKILL.md) | None | None | None | None |\n"
            "| [ghost](../skills/ghost/SKILL.md) | None | None | None | None |\n"
        )
        self.assertEqual(skill_disclosure_problems(text, {"demo", "second"}), [
            "docs/skills.md:6:1: duplicate disclosure row for demo",
            "docs/skills.md:7:1: disclosure row has no skill folder for ghost",
            "docs/skills.md:1:1: missing disclosure row for second",
        ])

    def test_reports_bad_cell_count_empty_cell_and_mismatched_link(self):
        text = self.table + (
            "| [short](../skills/short/SKILL.md) | None | None | None |\n"
            "| [long](../skills/long/SKILL.md) | None | None | None | None | None |\n"
            "| [empty](../skills/empty/SKILL.md) | None |   | None | None |\n"
            "| [wrong](../skills/demo/SKILL.md) | None | None | None | None |\n"
        )
        self.assertEqual(skill_disclosure_problems(text, {"demo"}), [
            "docs/skills.md:6:1: disclosure row must have five cells",
            "docs/skills.md:7:1: disclosure row must have five cells",
            "docs/skills.md:8:1: disclosure cell must be None or link to its source",
            "docs/skills.md:9:1: disclosure row must link to its skill's SKILL.md",
        ])

    def test_requires_a_source_link_in_content_cells(self):
        for cell in ("-", "TODO", "&nbsp;", "<!-- -->", "\u200b", "`[source](../skills/demo/SKILL.md)`",
                     "<!-- [source](../skills/demo/SKILL.md) -->", "none", "None yet"):
            with self.subTest(cell=cell):
                text = self.table.replace("| None | None |", f"| {cell} | None |", 1)
                self.assertEqual(skill_disclosure_problems(text, {"demo"}), [
                    "docs/skills.md:5:1: disclosure cell must be None or link to its source",
                    "docs/skills.md:1:1: missing disclosure row for demo",
                ])

    def test_requires_a_table_with_the_disclosure_columns(self):
        text = self.table.replace("| Skill | Runs |", "| Skill | Commands |")
        self.assertEqual(skill_disclosure_problems(text, {"demo"}), [
            "docs/skills.md:1:1: expected a table with Skill, Runs, Fetches, Sends and Writes",
        ])

    def test_requires_the_disclosure_section(self):
        text = self.table.replace(DISCLOSURE_HEADING, "## Other section")
        self.assertEqual(skill_disclosure_problems(text, {"demo"}), [
            "docs/skills.md:1:1: missing skill disclosure section",
        ])

    def test_reports_duplicate_disclosure_sections(self):
        for second in (self.table.replace("demo", "ghost"), DISCLOSURE_HEADING,
                       DISCLOSURE_HEADING + " ##\n", " " + DISCLOSURE_HEADING + " \n"):
            with self.subTest(second=second):
                self.assertEqual(skill_disclosure_problems(self.table + "\n" + second, {"demo"}), [
                    "docs/skills.md:1:1: skill disclosure section appears more than once",
                ])

    def test_rejects_a_table_in_a_comment_or_indented_code(self):
        heading, table = self.table.split("\n", 1)
        indented = "\n".join("    " + line for line in table.splitlines())
        for hidden in (f"<!--\n{table}\n-->", indented):
            with self.subTest(hidden=hidden):
                self.assertEqual(skill_disclosure_problems(f"{heading}\n\n{hidden}", {"demo"}), [
                    "docs/skills.md:1:1: expected a table with Skill, Runs, Fetches, Sends and Writes",
                ])

    def test_requires_a_valid_delimiter_row(self):
        for delimiter in ("|---|---|---|---|", "|---|---|---|---|Writes|"):
            with self.subTest(delimiter=delimiter):
                text = "# Skills\n\n" + self.table.replace("|---|---|---|---|---|", delimiter)
                self.assertEqual(skill_disclosure_problems(text, {"demo"}), [
                    "docs/skills.md:3:1: expected a table with Skill, Runs, Fetches, Sends and Writes",
                ])

    def test_does_not_count_a_row_separated_from_the_table(self):
        text = self.table.replace("\n| [demo]", "\n\n| [demo]")
        self.assertEqual(skill_disclosure_problems(text, {"demo"}), [
            "docs/skills.md:1:1: missing disclosure row for demo",
            "docs/skills.md:6:1: disclosure row outside the table",
        ])

    def test_reports_text_that_would_extend_the_table(self):
        for text in (
            "See the notes below.\n",
            "[ghost](../skills/ghost/SKILL.md) | None | None | None | None\n",
            "#hashtag\n",
        ):
            with self.subTest(text=text):
                self.assertEqual(skill_disclosure_problems(self.table + text, {"demo"}), [
                    "docs/skills.md:6:1: disclosure table must be followed by a blank line",
                ])

    def test_accepts_a_heading_after_the_table(self):
        self.assertEqual(skill_disclosure_problems(self.table + "### Details\n", {"demo"}), [])

    def test_reports_a_stray_row_even_when_the_table_is_complete(self):
        text = "# Skills\n\n" + self.table + (
            "\n### Details\n\n"
            "| [demo](../skills/demo/SKILL.md) | None | None | None | None |\n"
        )
        self.assertEqual(skill_disclosure_problems(text, {"demo"}), [
            "docs/skills.md:11:1: disclosure row outside the table",
        ])

    def test_accepts_detail_note_lines_that_start_with_a_link_and_contain_a_pipe(self):
        for link in ("[`run.sh`](../skills/demo/run.sh)", "[demo](../skills/demo/SKILL.md)"):
            with self.subTest(link=link):
                text = self.table + f"\n### Details\n\n{link} runs `a | b`.\n"
                self.assertEqual(skill_disclosure_problems(text, {"demo"}), [])

    def test_reports_a_second_table_even_without_disclosure_rows(self):
        for second in ("| Label | Detail |\n|---|---|\n", "Label | Detail\n--- | ---\n"):
            with self.subTest(second=second):
                self.assertEqual(skill_disclosure_problems(self.table + "\n" + second, {"demo"}), [
                    "docs/skills.md:7:1: second table in disclosure section",
                ])

    def test_pins_cell_and_row_boundaries(self):
        row = "| [ghost](../skills/ghost/SKILL.md) | None | None | None | None |\n"
        for text in (
            self.table.replace("| None | None |", "| `a \\| b` [source](x.md) | None |", 1),
            self.table.replace("|---|---|---|---|---|", "|:---|---:|:---:|---|---|"),
            self.table.replace("\n|", "\n  |"),
            self.table.replace("\n|", "\n   |"),
            self.table + "\n### Details\n\nSee [x](y) for `a | b`.\n",
            self.table + "\n```\n" + row + "```\n",
        ):
            with self.subTest(text=text):
                self.assertEqual(skill_disclosure_problems(text, {"demo"}), [])
        self.assertEqual(skill_disclosure_problems(self.table.replace("SKILL.md) |", "SKILL.md) x |"), {"demo"}), [
            "docs/skills.md:5:1: disclosure row must link to its skill's SKILL.md",
            "docs/skills.md:1:1: missing disclosure row for demo",
        ])
        self.assertEqual(skill_disclosure_problems(self.table.replace("|---|---|---|---|---|", "||||||"), {"demo"}), [
            "docs/skills.md:1:1: expected a table with Skill, Runs, Fetches, Sends and Writes",
        ])


class SkillDisclosureTests(unittest.TestCase):
    def test_ub_mode_discloses_explicit_git_authorization(self):
        text = (ROOT / DISCLOSURES).read_text(encoding="utf-8")
        section = text.split(DISCLOSURE_HEADING, 1)[1].split("\n## ", 1)[0]
        row = next(line for line in section.splitlines()
                   if line.startswith("| [ub-mode](../skills/ub-mode/SKILL.md) |"))
        _, runs, _, sends, writes = disclosure_cells(row.lower())
        self.assertRegex(runs, r"commit only (?:on explicit request|when the user explicitly asks)")
        self.assertRegex(runs, r"push only with explicit (?:authorization|permission) covering the push")
        self.assertRegex(sends, r"pushes\b[^.]*only with explicit (?:authorization|permission) covering the push")
        self.assertRegex(sends, r"including explicit (?:permission|authorization|request)[^.]*default branch")
        self.assertRegex(writes, r"commits locally only (?:on explicit request|when the user explicitly asks)")

    def test_disclosures_list_one_row_per_skill(self):
        text = (ROOT / DISCLOSURES).read_text(encoding="utf-8")
        folders = {path.name for path in (ROOT / "skills").iterdir() if path.is_dir()}
        self.assertEqual(skill_disclosure_problems(text, folders), [])


class LinkExtractionTests(unittest.TestCase):
    def test_finds_relative_links_and_skips_code_and_external_urls(self):
        text = (
            "[a](docs/a.md#x) `[b](nope.md)` [c](https://e.org) [d](#top)\n"
            "```\n"
            "[e](nope2.md)\n"
            "```\n"
            "[f](../f.md) [g](mailto:x@e.org) [h](/abs/setup.sh:31)\n"
        )
        self.assertEqual(
            relative_links(text),
            [(1, "docs/a.md#x"), (1, "#top"), (5, "../f.md"), (5, "/abs/setup.sh:31")],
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


class HeadingAnchorTests(unittest.TestCase):
    def test_uses_visible_heading_text(self):
        text = (
            "### Step 4: Apply the result\n"
            "### Step 4 — Preview the diff\n"
            "  ## Café_42 + 标题! ##\n"
            "## Run `setup.sh` with `--all`\n"
            "## Read [the guide](target.md#heading)\n"
            "## Write `[label](target.md)`\n"
        )
        self.assertEqual(heading_anchors(text), {
            "step-4-apply-the-result", "step-4--preview-the-diff", "café_42--标题",
            "run-setupsh-with---all", "read-the-guide", "write-labeltargetmd",
        })

    def test_strips_underscore_emphasis_at_word_boundaries(self):
        text = (
            "### What does _not_ qualify\n"
            "## __init__.py\n"
            "## snake_case_name `_x_` пристаням_стремятся_\n"
            "## Read [the _guide_](target.md)\n"
            "## Keep \\_literal_\n"
        )
        self.assertEqual(heading_anchors(text), {
            "what-does-not-qualify", "initpy", "snake_case_name-_x_-пристаням_стремятся_",
            "read-the-guide", "keep-_literal_",
        })

    def test_uses_unicode_letters_marks_decimal_digits_and_connectors(self):
        text = "## x² rule\n## Cafe\u0301\n## हिन्दी\n## A‿٢\n"
        self.assertEqual(heading_anchors(text), {"x-rule", "cafe\u0301", "हिन्दी", "a‿٢"})

    def test_reduces_inline_html_and_character_references(self):
        text = (
            "## Fish &amp; chips\n"
            "## Run <code>setup</code> now\n"
            '## <a id="a>b"></a>Foo <sup>&#50;</sup>\n'
            "## `&amp; <em>`\n"
            "## &notaref; and &#x41;\n"
            "## Inline<!-- hidden text --> comment\n"
        )
        self.assertEqual(heading_anchors(text), {
            "fish--chips", "run-setup-now", "foo-2", "amp-em", "notaref-and-a", "inline-comment",
        })

    def test_skips_front_matter_and_html_comments(self):
        text = (
            "---\n"
            "# Front matter comment\n"
            "---\n"
            "<!--\n"
            "## Commented out\n"
            "-->\n"
            "## Visible\n"
            "```\n"
            "<!--\n"
            "```\n"
            "## Also visible\n"
            "<!-- Unclosed comment\n"
            "## Hidden at the end\n"
        )
        self.assertEqual(heading_anchors(text), {"visible", "also-visible"})

    def test_follows_atx_syntax_and_preserves_hyphens(self):
        text = (
            "## A-1\n## A\n## A\n"
            "## § URL\n## URL §\n"
            "    # Indented code\n#hashtag\n####### Seven\n"
            "## Trailing spaces   \n"
        )
        self.assertEqual(heading_anchors(text), {
            "a-1", "a", "a-2", "-url", "url-", "trailing-spaces",
        })

    def test_pins_syntax_boundaries(self):
        text = (
            "--- \t\n# Front\n... \t\n"
            "##\tTab\n"
            "    <!--\n## Shown\n"
            "## _foo_bar baz\n"
            "## \\<b> and \\&amp;\n"
        )
        self.assertEqual(heading_anchors(text), {"tab", "shown", "_foo_bar-baz", "b-and-amp"})

    def test_numbers_duplicate_headings_and_skips_fenced_code(self):
        text = (
            "# Repeat\n"
            "~~~markdown\n"
            "# Hidden\n"
            "# Repeat\n"
            "~~~\n"
            "# repeat\n"
            "```markdown\n"
            "# Also hidden\n"
            "```\n"
            "## Repeat\n"
            "## Repeat-1\n"
        )
        self.assertEqual(heading_anchors(text), {"repeat", "repeat-1", "repeat-2", "repeat-1-1"})


class DocsLinkTests(unittest.TestCase):
    def test_reports_only_missing_targets_and_fragments(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            page = root / "source.md"
            page.write_text(
                "# Local heading\n"
                "[known](target.MD#intro)\n"
                "[duplicate](target.MD#intro-1)\n"
                "[dead](target.MD#missing)\n"
                "[fenced](target.MD#hidden)\n"
                "[same page](#local-heading)\n"
                "[dead on same page](#missing-here)\n"
                "[another file type](code.txt#line-1)\n"
                "[missing file](absent.md#intro)\n"
                "[case differs](target.MD#Intro)\n"
                "[past the duplicates](target.MD#intro-2)\n"
                "[percent-encoded](target.MD#%69ntro)\n"
                "[no headings](plain.md#intro)\n"
                "[folder](folder.md#intro)\n",
                encoding="utf-8",
            )
            (root / "target.MD").write_text(
                "# Intro\n## Intro\n```md\n# Hidden\n```\n", encoding="utf-8"
            )
            (root / "code.txt").write_text("example\n", encoding="utf-8")
            (root / "plain.md").write_text("No headings here.\n", encoding="utf-8")
            (root / "folder.md").mkdir()
            self.assertEqual(relative_link_problems([page], root), [
                "source.md:4 -> target.MD#missing",
                "source.md:5 -> target.MD#hidden",
                "source.md:7 -> #missing-here",
                "source.md:9 -> absent.md#intro",
                "source.md:10 -> target.MD#Intro",
                "source.md:11 -> target.MD#intro-2",
                "source.md:12 -> target.MD#%69ntro",
                "source.md:13 -> plain.md#intro",
            ])

    def test_requires_inline_links_outside_code(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            page = root / "source.md"
            page.write_text(
                "Use `href=` in a code example.\n"
                "````html\n"
                '<a href="fenced.md">\n'
                "[fenced]: fenced.md\n"
                "````\n"
                "`Code spans can wrap.\n"
                '[inside-span]: hidden.md <a href="hidden.md">`\n'
                "\n"
                "   [ref]: missing.md#here\n"
                "[literal \\]]: missing.md\n"
                '<a HREF =\n'
                '  "missing.md#here">\n'
                "\n"
                "    [indented-code]: missing.md\n"
                "\n"
                "[^1]: A footnote.\n",
                encoding="utf-8",
            )
            message = "use inline Markdown links or put syntax examples in code spans or fences"
            self.assertEqual(relative_link_problems([page], root), [
                f"source.md:9 -> {message}",
                f"source.md:10 -> {message}",
                f"source.md:11 -> {message}",
            ])

    def test_relative_links_resolve(self):
        paths = doc_files()
        self.assertIn(ROOT / "README.md", paths)
        self.assertIn(ROOT / "SECURITY.md", paths)
        self.assertEqual(relative_link_problems(paths, ROOT), [])

    def test_all_maintained_markdown(self):
        if __package__:
            from .test_integrity import git_entries
        else:
            from test_integrity import git_entries
        excluded = (".agents/", ".claude/", ".kiro/", ".codex/")
        paths = [ROOT / name for name, mode in git_entries(ROOT)
                 if name.endswith(".md") and mode != "120000"
                 and not name.startswith(excluded)]
        self.assertIn(ROOT / "skills/diagram-design/SKILL.md", paths)
        self.assertIn(ROOT / "skills/diagram-design/references/onboarding.md", paths)
        self.assertIn(ROOT / "rules/docs-parity.md", paths)
        self.assertIn(ROOT / "agents/coding-worker.md", paths)
        for example in (".agents/rules/docs-parity.md", ".claude/rules/docs-parity.md",
                        ".kiro/steering/docs-parity.md"):
            self.assertNotIn(ROOT / example, paths)
        self.assertEqual(relative_link_problems(paths, ROOT), [])

    def test_working_records_stay_local(self):
        if __package__:
            from .test_integrity import git_entries
        else:
            from test_integrity import git_entries
        local = ("docs/archive/", "docs/research/", "docs/superpowers/")
        self.assertEqual([name for name, _mode in git_entries(ROOT)
                          if name.startswith(local)], [])
        ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        for folder in ("/docs/archive/", "/docs/research/",
                       "/docs/superpowers/plans/", "/docs/superpowers/specs/"):
            self.assertIn(folder, ignored)

    def test_fragment_punctuation(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            page = root / "nested.md"
            page.write_text("## 2×2\n## \u00a7 URL\n## \u00a7 URL\n"
                            "[a](#22) [b](#-url) [c](#-url-1)\n"
                            "`[example](#skip)`\n[bad](#url)\n", encoding="utf-8")
            self.assertEqual(relative_link_problems([page], root),
                             ["nested.md:6 -> #url"])


class UsageGuideTests(unittest.TestCase):
    def test_verification_omits_manual_checklists_and_pilot_scorecards(self):
        page = (ROOT / "docs/verification.md").read_text(encoding="utf-8")
        for old_heading in ("## Pending checks", "## Support matrix"):
            with self.subTest(heading=old_heading):
                self.assertNotIn(old_heading, page.splitlines())
        table_headers = [line.lower() for line in page.splitlines() if line.startswith("|")]
        self.assertFalse(any("outcome and supporting observation" in row for row in table_headers))

    def test_plugins_guide_keeps_the_gate_tool_warnings(self):
        page = (ROOT / "docs/plugins.md").read_text(encoding="utf-8")
        section = " ".join(page.split("\n## Suggested, not installed\n", 1)[1].split())
        for fact in ("`pip install dryer`", "`pip install mutator`", "unrelated", "`.venv`", "3.11",
                     "symbolic link", "`--no-coverage`", "`--scan`",
                     "(https://jscpd.dev/start/installation)", "tree-sitter-language-pack==1.29.0",
                     "`--use-existing-coverage`", "`python3` on `PATH`"):
            with self.subTest(fact=fact):
                self.assertIn(fact, section)
        manual = (ROOT / REFERENCES).read_text(encoding="utf-8").split("\n### Manual options\n", 1)[1]
        self.assertIn("[MIT license](https://github.com/kucherenko/jscpd/blob/master/LICENSE)",
                      manual.split("\n## ", 1)[0])

    def test_kiro_chat_examples_use_the_default_engine(self):
        for path in doc_files():
            with self.subTest(page=path.relative_to(ROOT)):
                self.assertNotRegex(path.read_text(encoding="utf-8"), r"\bkiro-cli chat\b[^\n`]*--v3\b")


class ReadmeTests(unittest.TestCase):
    def test_readme_has_at_most_300_lines(self):
        lines = (ROOT / "README.md").read_text(encoding="utf-8").splitlines()
        self.assertLessEqual(len(lines), 300)

    def test_catalog_lists_exactly_the_skill_folders(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        catalog = readme.split("\n## Skills\n", 1)[1].split("\n## ", 1)[0]
        linked = set(re.findall(r"\]\(skills/([a-z0-9-]+)/SKILL\.md\)", catalog))
        folders = {p.name for p in (ROOT / "skills").iterdir() if p.is_dir()}
        self.assertEqual(linked, folders)

    def test_references_list_one_source_per_skill(self):
        references = (ROOT / REFERENCES).read_text(encoding="utf-8")
        folders = {path.name for path in (ROOT / "skills").iterdir() if path.is_dir()}
        self.assertEqual(reference_catalog_problems(references, folders), [])


class ProtectedHeadingTests(unittest.TestCase):
    def test_protected_headings_exist(self):
        missing = [f"{rel}: {heading}" for rel, headings in PROTECTED.items()
                   for heading in headings
                   if heading not in (ROOT / rel).read_text(encoding="utf-8").splitlines()]
        self.assertEqual(missing, [])


class ProjectMapTests(unittest.TestCase):
    def test_rule_index(self):
        rules = {}
        for path in sorted((ROOT / "rules").glob("*.md")):
            _, globs, _ = _sync.parse_rule(path.read_text(encoding="utf-8"))
            rules[path.relative_to(ROOT).as_posix()] = globs
        self.assertTrue(rules)
        text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertEqual(rule_index_problems(text, rules), [])

    def test_required_paths_are_covered_by_rules(self):
        _, docs_globs, _ = _sync.parse_rule(
            (ROOT / "rules/docs-parity.md").read_text(encoding="utf-8"))
        _, skill_globs, _ = _sync.parse_rule(
            (ROOT / "rules/skill-authoring.md").read_text(encoding="utf-8"))
        self.assertTrue({"AGENTS.md", "TEAMS.md"}.issubset(docs_globs))
        self.assertIn("skills/*/agents/openai.yaml", skill_globs)

    def test_rule_index_checker_reports_missing_links_patterns_and_scope(self):
        rules = {
            "rules/docs-parity.md": ["AGENTS.md", "README.md"],
            "rules/skill-authoring.md": ["skills/*/SKILL.md", "skills/*/agents/openai.yaml"],
        }
        incidental = (
            "## Other section\n"
            "- `AGENTS.md`, `README.md` → [Docs](rules/docs-parity.md)\n"
            "## Root-file rules (pointers)\n"
            "- `AGENTS.md`, `README.md` → `rules/docs-parity.md`\n"
            "- `skills/*/SKILL.md`, `extra.md` → [Skills](rules/skill-authoring.md)\n"
            "## Later section\n"
            "- `AGENTS.md`, `README.md` → [Docs](rules/docs-parity.md)\n"
        )
        self.assertEqual(rule_index_problems(incidental, rules), [
            "rules/docs-parity.md: expected 1 index entry in Root-file rules, found 0",
            "rules/skill-authoring.md: missing pattern(s): skills/*/agents/openai.yaml",
            "rules/skill-authoring.md: unexpected pattern(s): extra.md",
            "AGENTS.md: missing reporting link CONTRIBUTING.md#issues-and-pull-requests",
            "AGENTS.md: missing reporting link SECURITY.md#report-privately",
        ])
        reversed_entry = (
            "## Root-file rules\n"
            "- [Docs](rules/docs-parity.md) → `AGENTS.md`, `README.md`\n"
            "[Issues](CONTRIBUTING.md#issues-and-pull-requests)\n"
            "[Private](SECURITY.md#report-privately)\n"
        )
        self.assertEqual(
            rule_index_problems(reversed_entry, {"rules/docs-parity.md": ["AGENTS.md", "README.md"]}),
            ["rules/docs-parity.md: index entry must list patterns before '→' and link to rules/docs-parity.md after it"],
        )

    def test_rule_index_checker_allows_reworded_descriptions_and_trailing_prose(self):
        rules = {
            "rules/docs-parity.md": ["AGENTS.md", "README.md"],
            "rules/guidelines-budget.md": ["guidelines/AGENTS.md"],
        }
        text = (
            "## Verify before you claim done\n"
            "Use [Issues](CONTRIBUTING.md#issues-and-pull-requests) and "
            "[Private](SECURITY.md#report-privately).\n"
            "## Root-file rules (pointers)\n"
            "Read [Docs](rules/docs-parity.md) first.\n\n"
            "- `AGENTS.md`, `README.md` → [Reworded title](rules/docs-parity.md) "
            "(extra notes mentioning `ignored.md` and [ref](docs/skills.md)).\n"
            "- `guidelines/AGENTS.md` → [Budget](rules/guidelines-budget.md) (prose).\n\n"
            "Trailing paragraph mentioning [Docs](rules/docs-parity.md) after a blank line.\n"
        )
        self.assertEqual(rule_index_problems(text, rules), [])


class HostedChecksTests(unittest.TestCase):
    CHECKS = ["tests (macos-latest, 3.x)", "tests (ubuntu-24.04, 3.x)",
              "tests (ubuntu-24.04, 3.9)", "lint", "secrets"]

    def section(self, path, heading):
        text = (ROOT / path).read_text(encoding="utf-8")
        return text.split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0]

    def test_matrix_and_contributing_guide_name_the_same_five_checks(self):
        workflow = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        legs = re.findall(r"- runner: (\S+)\n +python: '([^']+)'", workflow)
        block = workflow.split("\njobs:\n", 1)[1]
        jobs = re.findall(r"(?m)^  ([a-z-]+):$", block)
        # GitHub names a check after the job id unless the job sets a name.
        self.assertIsNone(re.search(r"(?m)^    name:", block))
        include = block.split("\n        include:\n", 1)[1].split("\n    runs-on:", 1)[0]
        self.assertEqual(len(re.findall(r"(?m)^          - ", include)), len(legs), include)
        self.assertEqual([f"{jobs[0]} ({runner}, {python})" for runner, python in legs] + jobs[1:],
                         self.CHECKS)
        guide = " ".join(self.section("CONTRIBUTING.md", "Run the checks").split())
        self.assertEqual(re.findall(r"`(tests \([^`]+\)|lint|secrets)`", guide), self.CHECKS)
        for fact in ("requires five GitHub Actions CI checks by name",
                     "No leg runs Python 3.9 on macOS, an Intel Mac or macOS 15",
                     "Run the suite with `/usr/bin/python3` on macOS to cover Python 3.9"):
            self.assertIn(fact, guide)

    def test_requirements_name_the_platforms(self):
        section = self.section("docs/installer.md", "Requirements")
        self.assertEqual(re.findall(r"(?m)^\*\*([^*\n]+)\.\*\*$", section),
                         ["Required", "Covered by hosted CI", "Not covered by hosted CI"])
        for fact in ("macOS 26 or later, or Linux", "Apple's Command Line Tools", "one lock helper",
                     "its own diagnostic", "The installed hooks call `python3`", "Intel Macs"):
            self.assertIn(fact, " ".join(section.split()))
        install = self.section("README.md", "Install")
        self.assertIn("- macOS 26 or later, or Linux", install)
        self.assertIn("[All requirements](docs/installer.md#requirements)", install)
