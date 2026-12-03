import os
from pathlib import Path
import re
import shlex
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
PROJECT_SKILL_DIRS = (".claude/skills", ".agents/skills", ".kiro/skills")
BODY_LIMIT = 24000
BLOCK_SCALARS = (">", ">-", ">+", "|", "|-", "|+")
LINK = re.compile(r"\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")


def parse_frontmatter(data):
    """Split SKILL.md bytes into (top-level frontmatter dict, body bytes).

    Stdlib-only subset of YAML: top-level `key: value` pairs, quoted
    scalars and folded/literal block scalars. Indented lines under a key
    (nested maps, block text) belong to that key and are joined.
    """
    if not data.startswith(b"---\n"):
        raise ValueError("frontmatter must start with '---' on the first line")
    front, separator, body = data[4:].partition(b"\n---\n")
    if not separator:
        raise ValueError("frontmatter has no closing '---' line")
    fields, key = {}, None
    for line in front.decode("utf-8").split("\n"):
        if line[:1] in (" ", "\t") or not line.strip():
            if key is not None and line.strip():
                fields[key] = (fields[key] + " " + line.strip()).strip()
            continue
        key, sep, value = line.partition(":")
        if not sep or key in fields:
            raise ValueError(f"bad or duplicate frontmatter line: {line!r}")
        value = value.strip()
        fields[key] = "" if value in BLOCK_SCALARS else value.strip("\"'")
    return fields, body


def relative_links(markdown):
    """Yield link targets that point at local files, outside fenced code."""
    in_fence = None
    for line in markdown.split("\n"):
        fence = FENCE.match(line)
        if fence:
            marker = fence.group(1)[0]
            in_fence = None if in_fence == marker else (in_fence or marker)
            continue
        if in_fence:
            continue
        for target in LINK.findall(re.sub(r"`[^`]*`", "", line)):
            if not target.startswith("#") and not SCHEME.match(target):
                yield target.split("#", 1)[0]


def implicit_invocation_allowed(openai_yaml):
    match = re.search(r"^\s+allow_implicit_invocation:\s*(\w+)", openai_yaml, re.M)
    return not (match and match.group(1).lower() == "false")


def skill_problems(skill_dir):
    try:
        fields, body = parse_frontmatter((skill_dir / "SKILL.md").read_bytes())
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        return [f"frontmatter: {exc}"]
    problems = []
    if fields.get("name") != skill_dir.name:
        problems.append(f"name {fields.get('name')!r} != folder {skill_dir.name!r}")
    if not fields.get("description"):
        problems.append("description is empty")
    if len(body) > BODY_LIMIT:
        problems.append(f"body is {len(body)} bytes (> {BODY_LIMIT})")
    base = skill_dir.resolve()
    for target in relative_links(body.decode("utf-8")):
        resolved = (skill_dir / target).resolve()
        if base not in resolved.parents or not resolved.is_file():
            problems.append(f"broken link: {target}")
    openai = skill_dir / "agents" / "openai.yaml"
    if openai.is_file():
        disabled = fields.get("disable-model-invocation", "").lower() == "true"
        if disabled == implicit_invocation_allowed(openai.read_text(encoding="utf-8")):
            problems.append("disable-model-invocation and allow_implicit_invocation disagree")
    return problems


def setup_excluded_skills():
    text = (ROOT / "setup.sh").read_text(encoding="utf-8")
    match = re.search(r"^EXCLUDE_SKILLS=\(([^)]*)\)", text, re.M)
    return set(shlex.split(match.group(1))) if match else set()


class SkillPayloadTests(unittest.TestCase):
    def test_every_skill_payload_is_valid(self):
        skills = sorted(path.parent for path in SKILLS.glob("*/SKILL.md"))
        self.assertEqual(len(skills), len([p for p in SKILLS.iterdir() if p.is_dir()]))
        for skill in skills:
            with self.subTest(skill=skill.name):
                self.assertEqual(skill_problems(skill), [])

    def test_project_skill_symlinks_mirror_skills(self):
        excluded = setup_excluded_skills()
        self.assertIn("reflect", excluded)
        wanted = {p.parent.name for p in SKILLS.glob("*/SKILL.md")} - excluded
        for rel in PROJECT_SKILL_DIRS:
            with self.subTest(dir=rel):
                entries = {p.name for p in (ROOT / rel).iterdir()}
                self.assertEqual(entries, wanted)
                for name in wanted:
                    link = ROOT / rel / name
                    self.assertTrue(link.is_symlink(), link)
                    self.assertEqual(os.readlink(link), f"../../skills/{name}")


class SkillCheckerTests(unittest.TestCase):
    """The checker must catch each defect class, not just pass on the repo."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.skill = Path(self.tmp.name) / "demo"
        (self.skill / "references").mkdir(parents=True)
        (self.skill / "references" / "ok.md").write_text("ok\n")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, front, body="Body.\n", openai=None):
        (self.skill / "SKILL.md").write_text(f"---\n{front}---\n{body}", encoding="utf-8")
        if openai is not None:
            (self.skill / "agents").mkdir(exist_ok=True)
            (self.skill / "agents" / "openai.yaml").write_text(openai)

    def test_valid_skill_with_folded_description_and_ignored_links(self):
        body = ("See [ok](references/ok.md#top), [site](https://x.y), [anchor](#a).\n"
                "```\n[fenced](references/missing.md)\n```\n"
                "Inline `[code](nope.md)` too.\n")
        self.write("name: demo\ndescription: >\n  Folded\n  text.\nmetadata:\n  v: 1\n", body)
        self.assertEqual(skill_problems(self.skill), [])
        fields, _ = parse_frontmatter((self.skill / "SKILL.md").read_bytes())
        self.assertEqual(fields["description"], "Folded text.")

    def test_reports_each_defect(self):
        cases = {
            "name": ("name: other\ndescription: d\n", "Body.\n", None),
            "description is empty": ("name: demo\ndescription:\n", "Body.\n", None),
            "body is": ("name: demo\ndescription: d\n", "x" * (BODY_LIMIT + 1), None),
            "broken link: references/missing.md":
                ("name: demo\ndescription: d\n", "[m](references/missing.md)\n", None),
            "broken link: ../escape.md": ("name: demo\ndescription: d\n", "[e](../escape.md)\n", None),
            "disagree": ("name: demo\ndescription: d\ndisable-model-invocation: true\n",
                         "Body.\n", "interface:\n  display_name: Demo\n"),
            "disagree ": ("name: demo\ndescription: d\n", "Body.\n",
                          "policy:\n  allow_implicit_invocation: false\n"),
        }
        (self.skill.parent / "escape.md").write_text("outside\n")
        for expected, (front, body, openai) in cases.items():
            with self.subTest(expected=expected):
                if (self.skill / "agents").exists():
                    (self.skill / "agents" / "openai.yaml").unlink()
                self.write(front, body, openai)
                problems = skill_problems(self.skill)
                self.assertEqual(len(problems), 1, problems)
                self.assertIn(expected.strip(), problems[0])

    def test_body_at_limit_is_accepted(self):
        self.write("name: demo\ndescription: d\n", "x" * BODY_LIMIT)
        self.assertEqual(skill_problems(self.skill), [])

    def test_rejects_malformed_frontmatter(self):
        for label, text in {"no opener": "name: demo\n---\n", "no closer": "---\nname: demo\n",
                            "duplicate": "---\nname: demo\nname: x\n---\n"}.items():
            with self.subTest(label=label):
                (self.skill / "SKILL.md").write_text(text)
                self.assertTrue(skill_problems(self.skill)[0].startswith("frontmatter:"))


if __name__ == "__main__":
    unittest.main()
