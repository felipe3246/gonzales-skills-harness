import importlib.util
import math
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
PROJECT_SKILL_DIRS = (".claude/skills", ".agents/skills", ".kiro/skills")
BODY_LIMIT = 24000
# Claude Code keeps ~5,000 tokens per invoked skill after compaction; warn early.
TOKEN_WARNING = 4500
# Phase 4 per-skill body budgets (bytes) for the skills it trimmed.
SKILL_BODY_BUDGETS = {"diagram-design": 14000, "drawio": 12000, "skill-creator": 14000}
DESCRIPTION_BUDGET = 320
BLOCK_SCALARS = (">", ">-", ">+", "|", "|-", "|+")
# allowed-tools and hooks change what a skill can do without a prompt.
# Adding any key here requires an explicit review.
SKILL_FIELDS = {"name", "description", "license", "metadata", "argument-hint",
                "disable-model-invocation"}
INLINE_LINK = re.compile(
    r"\]\(\s*(?:<([^>\n]*)>|([^)\s]+))(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)")
REFERENCE_LINK = re.compile(r"^ {0,3}\[[^\]]+\]:\s*(?:<([^>\n]*)>|(\S+))")
REFERENCE_LABEL_ONLY = re.compile(r"^ {0,3}\[[^\]]+\]:\s*$")
REFERENCE_DEST = re.compile(r"^\s*(?:<([^>\n]*)>|(\S+))")
SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")

_spec = importlib.util.spec_from_file_location(
    "sync_project_configs", ROOT / "scripts" / "sync_project_configs.py")
_sync = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_sync)


def parse_scalar(raw):
    """Shared strict YAML scalar decoding (scripts/sync_project_configs.py)."""
    try:
        return _sync.parse_scalar(raw)
    except _sync.SyncError as exc:
        raise ValueError(str(exc)) from None


def split_frontmatter(data):
    if not data.startswith(b"---\n"):
        raise ValueError("frontmatter must start with '---' on the first line")
    front, separator, body = data[4:].partition(b"\n---\n")
    if not separator:
        raise ValueError("frontmatter has no closing '---' line")
    lines = front.decode("utf-8").split("\n")
    for number, line in enumerate(lines, 2):
        if any(line_break in line for line_break in "\r\u0085\u2028\u2029"):
            raise FrontmatterSyntaxError(number, "only LF line breaks are allowed")
    return lines, body


class FrontmatterSyntaxError(ValueError):
    def __init__(self, line, rule):
        super().__init__(rule)
        self.line = line


def parse_fields(lines, allowed_keys=None):
    """Decode top-level YAML pairs, joining indented lines into their key's value."""
    fields, key = {}, None
    for number, line in enumerate(lines, 2):
        if line[:1] in (" ", "\t") or not line.strip():
            if key is not None and line.strip():
                fields[key] = (fields[key] + " " + line.strip()).strip()
            continue
        key, sep, value = line.partition(":")
        if not sep or key in fields:
            raise FrontmatterSyntaxError(number, "bad or duplicate frontmatter line")
        if allowed_keys is not None and key not in allowed_keys:
            key = None
            continue
        value = value.strip()
        try:
            fields[key] = "" if value in BLOCK_SCALARS else parse_scalar(value)
        except ValueError:
            raise FrontmatterSyntaxError(number, "invalid scalar") from None
    return fields


def parse_frontmatter(data):
    """Split SKILL.md bytes into (top-level frontmatter dict, body bytes).

    Stdlib-only subset of YAML: top-level `key: value` pairs with plain,
    single- or double-quoted scalars, and folded/literal block scalars.
    Indented lines under a key (nested maps, block text) are joined into
    that key's value. Duplicate keys and unclosed quotes raise ValueError.
    """
    lines, body = split_frontmatter(data)
    return parse_fields(lines), body


def skill_problem(path, rule, line=1):
    return f"{path}:{line}:1: {rule}"


def frontmatter_key_problems(path, lines):
    problems = []
    for number, line in enumerate(lines, 2):
        key, separator, _ = line.partition(":")
        if separator and line[:1] not in (" ", "\t") and key not in SKILL_FIELDS:
            problems.append(skill_problem(path, f"unsupported frontmatter key {key!r}", number))
    return problems


def outside_fences(markdown):
    """Yield lines that are not inside fenced code blocks (CommonMark fences)."""
    fence = None
    for line in markdown.split("\n"):
        match = FENCE.match(line)
        if fence is None and match and not (match.group(1)[0] == "`" and "`" in match.group(2)):
            fence = match.group(1)
        elif fence is not None:
            if (match and match.group(1)[0] == fence[0]
                    and len(match.group(1)) >= len(fence) and not match.group(2).strip()):
                fence = None
        else:
            yield line


def relative_links(markdown):
    """Yield inline and reference-definition targets that point at local files."""
    pending_ref = False
    for line in outside_fences(markdown):
        clean = re.sub(r"`[^`]*`", "", line)
        found = INLINE_LINK.findall(clean)
        if pending_ref:
            pending_ref = False
            match = REFERENCE_DEST.match(clean)
            if match:
                found.append(match.groups())
        if REFERENCE_LABEL_ONLY.match(clean):
            pending_ref = True
        else:
            found.extend(REFERENCE_LINK.findall(clean))
        for target in (angle or bare for angle, bare in found):
            if target and not target.startswith("#") and not SCHEME.match(target):
                yield target.split("#", 1)[0]


def strip_inline_comment(value):
    """Remove an unquoted trailing YAML comment (space + #...) from a flow value."""
    value = value.strip()
    if value.startswith(('"', "'")):
        return value
    comment = value.find(" #")
    return value[:comment].rstrip() if comment != -1 else value


def implicit_invocation_allowed(openai_yaml):
    """Read direct policy.allow_implicit_invocation (default true) from agents/openai.yaml."""
    section, child_indent = None, None
    for line in openai_yaml.split("\n"):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        if indent == 0:
            section, child_indent = stripped.partition(":")[0].strip(), None
            continue
        if section != "policy":
            continue
        if child_indent is None:
            child_indent = indent
        if indent != child_indent:
            continue
        key, sep, value = stripped.partition(":")
        if sep and key.strip() == "allow_implicit_invocation":
            return parse_scalar(strip_inline_comment(value)).lower() != "false"
    return True


def estimate_body_tokens(body):
    """Deterministic rough estimate: ceil(UTF-8 characters / 4)."""
    return math.ceil(len(body.decode("utf-8", errors="replace")) / 4)


def over_token_warning(body):
    return estimate_body_tokens(body) > TOKEN_WARNING


def invocation_problems(skill_dir, fields):
    disabled = fields.get("disable-model-invocation", "").lower() == "true"
    openai = skill_dir / "agents" / "openai.yaml"
    if not openai.is_file():
        return ["disable-model-invocation: true needs agents/openai.yaml"] if disabled else []
    if disabled == implicit_invocation_allowed(openai.read_text(encoding="utf-8")):
        return ["disable-model-invocation and policy.allow_implicit_invocation disagree"]
    return []


def link_problems(skill_dir, text):
    base, problems = skill_dir.resolve(), []
    for target in relative_links(text):
        resolved = (skill_dir / target).resolve()
        if base not in resolved.parents or not resolved.is_file():
            problems.append(f"broken link: {target}")
    return problems


def skill_problems(skill_dir):
    path = skill_dir / "SKILL.md"
    problems = []
    try:
        lines, body = split_frontmatter(path.read_bytes())
        problems.extend(frontmatter_key_problems(path, lines))
        fields = parse_fields(lines, SKILL_FIELDS)
        text = body.decode("utf-8")
    except UnicodeDecodeError:
        return problems + [skill_problem(path, "not valid UTF-8")]
    except FrontmatterSyntaxError as exc:
        return problems + [skill_problem(path, f"frontmatter: {exc}", exc.line)]
    except (OSError, ValueError) as exc:
        return problems + [skill_problem(path, f"frontmatter: {exc}")]
    if fields.get("name") != skill_dir.name:
        problems.append(skill_problem(path, f"name {fields.get('name')!r} != folder {skill_dir.name!r}"))
    if not fields.get("description"):
        problems.append(skill_problem(path, "description is empty"))
    if len(body) > BODY_LIMIT:
        problems.append(skill_problem(path, f"body is {len(body)} bytes (> {BODY_LIMIT})"))
    problems.extend(skill_problem(path, rule) for rule in
                    link_problems(skill_dir, text) + invocation_problems(skill_dir, fields))
    return problems


class SkillPayloadTests(unittest.TestCase):
    def test_every_skill_payload_is_valid(self):
        skills = sorted(path.parent for path in SKILLS.glob("*/SKILL.md"))
        self.assertEqual(len(skills), len([p for p in SKILLS.iterdir() if p.is_dir()]))
        for skill in skills:
            with self.subTest(skill=skill.name):
                self.assertEqual(skill_problems(skill), [])

    def test_no_new_skill_exceeds_the_token_warning(self):
        over = {}
        for path in sorted(SKILLS.glob("*/SKILL.md")):
            _, body = parse_frontmatter(path.read_bytes())
            if over_token_warning(body):
                over[path.parent.name] = estimate_body_tokens(body)
        if over:
            print(f"\nskills over ~{TOKEN_WARNING} estimated tokens: "
                  + ", ".join(f"{name}={tokens}" for name, tokens in over.items()),
                  file=sys.stderr)
        self.assertEqual(over, {})

    def test_trimmed_skills_stay_inside_their_phase_4_budgets(self):
        for name, budget in SKILL_BODY_BUDGETS.items():
            with self.subTest(skill=name):
                _, body = parse_frontmatter((SKILLS / name / "SKILL.md").read_bytes())
                self.assertLessEqual(len(body), budget)

    def test_diagram_descriptions_are_short_and_keep_the_format_boundary(self):
        boundary = {"diagram-design": ("HTML", "SVG", "drawio"),
                    "drawio": (".drawio", "AWS", "HTML/SVG")}
        for name, words in boundary.items():
            with self.subTest(skill=name):
                fields, _ = parse_frontmatter((SKILLS / name / "SKILL.md").read_bytes())
                self.assertLessEqual(len(fields["description"]), DESCRIPTION_BUDGET)
                for word in words:
                    self.assertIn(word, fields["description"])

    def test_aws_style_reference_links_to_the_packaged_validator(self):
        drawio = SKILLS / "drawio"
        guide = drawio / "references" / "aws-styles.md"
        targets = [(guide.parent / link).resolve()
                   for link in relative_links(guide.read_text(encoding="utf-8"))]
        validator = drawio / "scripts" / "validate-drawio.sh"
        self.assertIn(validator.resolve(), targets)
        self.assertTrue(validator.is_file())

    def test_encrypted_connector_style_survives_in_the_short_guide(self):
        drawio = SKILLS / "drawio"
        for path, row_start in ((drawio / "SKILL.md", "- **Connectors**"),
                                (drawio / "references/aws-styles.md", "| Encrypted |")):
            with self.subTest(path=path):
                row = next(line for line in path.read_text(encoding="utf-8").splitlines()
                           if line.startswith(row_start))
                self.assertRegex(row.lower(), r"encrypted.*endarrow=classic;endfill=1")

    def test_ub_mode_keeps_gate_thresholds_and_links_the_tool_detail(self):
        body = (SKILLS / "ub-mode" / "SKILL.md").read_text(encoding="utf-8")
        reference = (SKILLS / "ub-mode" / "references" / "quality-gates.md").read_text(
            encoding="utf-8")
        self.assertIn("(references/quality-gates.md)", body)
        for threshold in ("**10**", "**≥ 0.8**"):
            self.assertIn(threshold, body)
            self.assertIn(threshold, reference)
        for tool in ("crapper", "dryer", "mutator"):
            self.assertIn(f"github.com/unclebob/{tool}", reference)
            self.assertNotIn(f"github.com/unclebob/{tool}", body)

    def test_ub_mode_scopes_the_failing_check_sentence(self):
        body = (SKILLS / "ub-mode" / "SKILL.md").read_text(encoding="utf-8")
        fix = " ".join(body.split("\n## Fix Root Causes\n", 1)[1].split("\n## ", 1)[0].split())
        self.assertIn("- A failing check you cannot fix is reported with its output, never "
                      "weakened, skipped or deleted. That covers a check that runs and "
                      "fails. A gate with no tool and a test that proves nothing keep the "
                      'treatment in "Quality gates (soft)" and "Test Behavior, Not '
                      'Implementation".', fix)
        for heading in ("Quality gates (soft)", "Test Behavior, Not Implementation"):
            self.assertEqual(body.count("\n## " + heading + "\n"), 1, heading)

    def test_ub_mode_gates_share_one_tool_order_and_log_missing_tools(self):
        body = " ".join((SKILLS / "ub-mode/SKILL.md").read_text(encoding="utf-8").split())
        raw = (SKILLS / "ub-mode/references/quality-gates.md").read_text(encoding="utf-8")
        reference = " ".join(raw.split())
        for text in (body, reference):
            for sentence in ("name each gate applied without a tool", "fails to start counts as missing",
                             "the project's own tool, then the companion"):
                self.assertIn(sentence, text)
        self.assertNotIn("Tool preference", raw)
        gates = {part.split("\n", 1)[0]: " ".join(part.split())
                 for part in re.split(r"(?m)^## ", raw)[1:]}
        for title, tool in (("Complexity / CRAP", "crapper"), ("Duplication", "dryer"),
                            ("Mutation / dead code", "mutator")):
            with self.subTest(gate=title):
                order = gates[title].partition("- Tool order: ")[2]
                places = [order.find(word) for word in ("the project's", f"unclebob/{tool}", "review")]
                self.assertNotIn(-1, places)
                self.assertEqual(places, sorted(places))
        for detail in (
            "Default `crapper` and `mutator` runs execute the project's tests",
            "use `pip` to install missing `coverage` and, when the project selects pytest, missing `pytest`",
            "`.venv/bin/python`, then `venv/bin/python`",
            "Without either, it uses the `python3` on `PATH`",
            "Unless the user asked for a default run",
            "`crapper --no-coverage`", "`crapper --use-existing-coverage`", "`mutator --scan`",
            "`mutator --no-coverage`", "`mutator --use-existing-coverage`", "or ask first",
            "Installing software outside the project requires a user request",
            "`.metrics/`", "`target/`", "Remove that output as scratch unless the project keeps it",
            "skip coverage generation and still run mutation tests",
            "The recorded runs used these two options and `crapper --use-existing-coverage` with `coverage` "
            "already installed",
            "`crapper --no-coverage` and `crapper --use-existing-coverage` also write under `.metrics/`",
        ):
            self.assertIn(detail, reference)
        self.assertIn("Read its Python coverage section before running `crapper` or `mutator`", body)
        for title in ("Complexity / CRAP", "Mutation / dead code"):
            self.assertIn("(#python-coverage)", gates[title])

    def test_project_skill_symlinks_mirror_skills(self):
        wanted = {p.parent.name for p in SKILLS.glob("*/SKILL.md")}
        self.assertEqual(len(wanted), 15)
        for rel in PROJECT_SKILL_DIRS:
            with self.subTest(dir=rel):
                entries = {p.name for p in (ROOT / rel).iterdir()}
                self.assertEqual(entries, wanted)
                for name in wanted:
                    link = ROOT / rel / name
                    self.assertTrue(link.is_symlink(), link)
                    self.assertEqual(os.readlink(link), f"../../skills/{name}")

    def test_commit_policy_does_not_infer_consent(self):
        ub_mode = (SKILLS / "ub-mode/SKILL.md").read_text(encoding="utf-8")
        skills_doc = (ROOT / "docs/skills.md").read_text(encoding="utf-8")
        for path, raw in ((SKILLS / "ub-mode/SKILL.md", ub_mode),
                          (ROOT / "docs/skills.md", skills_doc)):
            with self.subTest(path=path):
                text = " ".join(raw.lower().split())
                self.assertNotRegex(text, r"project workflow (?:expects|asks)")
        commit_raw = ub_mode.split("## Commit and Push", 1)[1].split("\n## ", 1)[0]
        commit_text = " ".join(commit_raw.lower().split())
        self.assertRegex(commit_text, r"commit only (?:on explicit request|when the user explicitly asks)")
        self.assertRegex(commit_text, r"push only with explicit (?:authorization|permission) covering the push")
        self.assertRegex(commit_text, r"including explicit (?:permission|authorization|request)[^.]*default branch")
        self.assertIn("leave the work uncommitted", commit_text)
        for detail in ("why", "what changed", "how you proved it"):
            self.assertIn(detail, commit_text)


class ReflectSkillTests(unittest.TestCase):
    """reflect is a manual, client-neutral skill installed like the others."""

    def setUp(self):
        self.path = SKILLS / "reflect" / "SKILL.md"
        self.fields, body = parse_frontmatter(self.path.read_bytes())
        self.body = body.decode("utf-8")

    def test_is_manual_only_in_both_policies(self):
        self.assertEqual(self.fields["disable-model-invocation"], "true")
        openai = (SKILLS / "reflect" / "agents" / "openai.yaml").read_text(encoding="utf-8")
        self.assertFalse(implicit_invocation_allowed(openai))

    def test_contract_accepts_both_explicit_invocations(self):
        contract = self.body.split("## Contract", 1)[1].split("\n## ", 1)[0]
        for spelling in ("/reflect", "$reflect"):
            self.assertIn(spelling, contract)

    def test_setup_installs_every_skill_without_an_exclusion_list(self):
        setup = (ROOT / "setup.sh").read_text(encoding="utf-8")
        self.assertNotIn("EXCLUDE_SKILLS", setup)
        self.assertNotIn("reflect", setup)

    def test_is_client_neutral(self):
        for word in ("OpenCode", "opencode", "oh-my-opencode", ".slim"):
            self.assertNotIn(word, self.body)

    def test_offers_seven_forms_plus_no_change(self):
        rows = re.findall(r"^\| (\d) \| .+? \| \*\*(.+?)\*\*", self.body, flags=re.M)
        self.assertEqual([number for number, _ in rows], [str(n) for n in range(1, 9)])
        forms = " ".join(form for _, form in rows)
        for form in ("Hook", "Root `AGENTS.md`", "Rule with a path scope", "Skill",
                     "Subagent", "Output style", "Appended system prompt", "No change"):
            self.assertIn(form, forms)
        self.assertIn("keep-coding-instructions: true", self.body)
        self.assertIn("--append-system-prompt", self.body)

    def test_checks_for_no_change_before_selecting_a_form(self):
        decision = self.body.split("## 3.", 1)[1].split("| # |", 1)[0]
        self.assertIn("**No change**", decision)
        for condition in ("insufficient evidence", "already covered"):
            self.assertIn(condition, " ".join(decision.lower().split()))

    def test_lists_five_anti_patterns_with_local_examples(self):
        section = self.body[self.body.index("## 4."):self.body.index("## 5.")]
        self.assertIn("gonzales-skills-harness", section.split("\n1.", 1)[0])
        self.assertEqual(len(re.findall(r"^\d\. \*\*", section, flags=re.M)), 5)
        for example in ("validate-drawio.sh", "Co-Authored-By:", "`main`",
                        "rules/setup-installer.md", "`CLAUDE.md`"):
            self.assertIn(example, section)
        for path in ("hooks/scripts/validate_diagram_output.py",
                     "hooks/scripts/guard_git_policy.py", "rules/setup-installer.md"):
            self.assertTrue((ROOT / path).is_file(), path)

    def test_keeps_the_user_in_control(self):
        flat = " ".join(self.body.split())
        self.assertIn("Nothing is written until the user approves each change.", flat)
        self.assertIn("Apply which of the recommended changes?", flat)
        self.assertIn("explicitly asked you to apply", flat)

    def test_reflect_uses_current_evidence(self):
        text = " ".join(self.body.lower().split())
        self.assertNotIn("support matrix", text)
        guidance = self.body.split("**Check the target client.**", 1)[1].split("\n\n", 1)[0]
        guidance_text = " ".join(guidance.lower().split())
        for source in ("in the repository that ships this skill",
                       "`docs/`", "docs/verification.md", "rules/", "recorded",
                       "other projects", "local evidence", "observed", "official"):
            self.assertIn(source, guidance_text)


class GlobalGuidelinesTests(unittest.TestCase):
    """guidelines/AGENTS.md is paid for in every session of every client."""

    def setUp(self):
        self.text = (ROOT / "guidelines" / "AGENTS.md").read_text(encoding="utf-8")

    def test_stays_inside_the_line_budget(self):
        lines = self.text.splitlines()
        self.assertLessEqual(len(lines), 110)
        self.assertGreaterEqual(len(lines), 95)
        self.assertEqual([line for line in lines if len(line) > 80], [])

    def test_keeps_five_principles_with_one_short_example_pair_each(self):
        headings = re.findall(r"^## (\d)\. ", self.text, flags=re.M)
        self.assertEqual(headings, ["1", "2", "3", "4", "5"])
        blocks = re.findall(r"^Example: .+\n- Wrong: .+\n((?:  .+\n)*)- Right: .+\n((?:  .+\n)*)",
                            self.text, flags=re.M)
        self.assertEqual(len(blocks), 4)
        self.assertEqual([wrap for pair in blocks for wrap in pair if wrap], [])
        self.assertNotIn("```", self.text)

    def test_delegation_contract_names_the_project_agents(self):
        flat = " ".join(self.text.split())
        self.assertIn("**Coding default (ub-mode).**", flat)
        self.assertIn("carry this contract and principle 5", flat)
        self.assertIn("`coding-worker` or `verifier` prompt already carries both", flat)
        self.assertIn("Non-coding agents get principle 5 only.", flat)

    def test_reports_failing_checks_and_stays_inside_the_task(self):
        flat = " ".join(self.text.split())
        self.assertIn("fix root causes; a failing check you cannot fix is reported with "
                      "its output, never weakened, skipped or deleted; finish verifiable "
                      "units;", flat)
        self.assertTrue(flat.endswith(
            "- Stay inside the task. Unless asked, do not install software outside the "
            "project, change global or profile configuration, or send project data to "
            "services the task does not name."), flat[-90:])

    def test_task_boundary_is_narrower_than_the_unattended_append(self):
        flat = " ".join(self.text.split())
        append = " ".join((ROOT / "guidelines" / "unattended-append.md")
                          .read_text(encoding="utf-8").split())
        for broader in ("contact services the task does not name",
                        "touch files outside the working directory"):
            self.assertIn(broader, append)
            self.assertNotIn(broader, flat)

    def test_guide_states_the_current_line_count(self):
        guide = (ROOT / "docs" / "guidelines.md").read_text(encoding="utf-8")
        size = guide.split("\n## Size limit\n", 1)[1].split("\n## ", 1)[0]
        stated = re.search(r"\((\d+) lines and about", size)
        self.assertIsNotNone(stated, size)
        self.assertEqual(int(stated.group(1)), len(self.text.splitlines()))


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

    def test_rejects_undeclared_frontmatter_keys(self):
        path = self.skill / "SKILL.md"
        self.write("name: demo\ndescription: d\nallowed-tools: Bash\nhooks: {}\n")
        self.assertEqual(skill_problems(self.skill), [
            f"{path}:4:1: unsupported frontmatter key 'allowed-tools'",
            f"{path}:5:1: unsupported frontmatter key 'hooks'",
        ])
        for nested_text, line_break in (
            ("metadata:\n  v: 1", "\r"),
            ("license: >-\n  MIT", "\r"),
            ("metadata:\n  v: 1", "\u0085"),
            ("metadata:\n  v: 1", "\u2028"),
            ("metadata:\n  v: 1", "\u2029"),
        ):
            with self.subTest(nested_text=nested_text, line_break=line_break):
                self.write(f"name: demo\ndescription: d\n{nested_text}{line_break}allowed-tools: Bash(*)\n")
                self.assertEqual(skill_problems(self.skill), [
                    f"{path}:5:1: frontmatter: only LF line breaks are allowed",
                ])
        self.write("name: demo\ndescription: d\n", "Line one.\r\nLine two.\r\n")
        self.assertEqual(skill_problems(self.skill), [])

    def test_unsupported_frontmatter_key_does_not_hide_other_problems(self):
        path = self.skill / "SKILL.md"
        self.write("name: other\nhooks: {}\ndescription:\n", "[m](references/missing.md)\n")
        problems = skill_problems(self.skill)
        self.assertEqual([error.split(": ", 1)[1] for error in problems], [
            "unsupported frontmatter key 'hooks'",
            "name 'other' != folder 'demo'",
            "description is empty",
            "broken link: references/missing.md",
        ])
        for error in problems:
            self.assertRegex(error, rf"^{re.escape(str(path))}:\d+:\d+: ")

    def test_byte_limit_counts_utf8_bytes_not_characters(self):
        self.write("name: demo\ndescription: d\n", "é" * (BODY_LIMIT // 2))
        self.assertEqual(skill_problems(self.skill), [])
        self.write("name: demo\ndescription: d\n", "é" * (BODY_LIMIT // 2) + "x")
        self.assertIn("body is", skill_problems(self.skill)[0])

    def test_invalid_utf8_body_is_reported(self):
        (self.skill / "SKILL.md").write_bytes(b"---\nname: demo\ndescription: d\n---\n\xff\n")
        problems = skill_problems(self.skill)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("UTF-8", problems[0])

    def test_quoted_scalars_are_decoded_strictly(self):
        fields, _ = parse_frontmatter(b"---\nname: 'it''s'\ndescription: \"a \\\"b\\\" \\\\\"\n---\n")
        self.assertEqual(fields, {"name": "it's", "description": 'a "b" \\'})
        for bad in (b"name: 'open\n", b'name: "open\n', b"name: 'a'b'\n"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    parse_frontmatter(b"---\n" + bad + b"---\n")

    def test_longer_fences_and_link_forms(self):
        body = ("````md\n```\n[inner](references/missing.md)\n```\n````\n"
                "~~~\n```\n[tilde](references/missing.md)\n~~~\n"
                "[spaced](<references/with space.md>) and [ref][r]\n\n"
                "[r]: references/ok.md\n[gone]: references/gone.md \"title\"\n"
                "[wrapped]:\n  references/wrapped-missing.md\n")
        (self.skill / "references" / "with space.md").write_text("ok\n")
        self.write("name: demo\ndescription: d\n", body)
        self.assertEqual(
            [error.split(": ", 1)[1] for error in skill_problems(self.skill)],
            ["broken link: references/gone.md", "broken link: references/wrapped-missing.md"],
        )

    def test_manual_invocation_requires_policy_in_openai_yaml(self):
        front = "name: demo\ndescription: d\ndisable-model-invocation: true\n"
        cases = {
            "missing": None,
            "outside policy": "interface:\n  allow_implicit_invocation: false\n",
            "nested under policy": "policy:\n  options:\n    allow_implicit_invocation: false\n",
            "policy true": "policy:\n  allow_implicit_invocation: true\n",
        }
        for label, openai in cases.items():
            with self.subTest(label=label):
                if (self.skill / "agents").exists():
                    shutil.rmtree(self.skill / "agents")
                self.write(front, "Body.\n", openai)
                problems = skill_problems(self.skill)
                self.assertEqual(len(problems), 1, problems)
                self.assertIn("invocation", problems[0])
        shutil.rmtree(self.skill / "agents")
        self.write(front, "Body.\n",
                   "interface:\n  x: 1\npolicy:\n  allow_implicit_invocation: false # manual only\n")
        self.assertEqual(skill_problems(self.skill), [])

    def test_token_estimate_and_warning_threshold(self):
        self.assertEqual(estimate_body_tokens(b""), 0)
        self.assertEqual(estimate_body_tokens(b"abcde"), 2)
        self.assertEqual(estimate_body_tokens("é".encode() * 8), 2)
        self.assertFalse(over_token_warning(b"x" * (TOKEN_WARNING * 4)))
        self.assertTrue(over_token_warning(b"x" * (TOKEN_WARNING * 4 + 1)))

    def test_rejects_malformed_frontmatter(self):
        cases = (
            ("no opener", "name: demo\n---\n", 1, "frontmatter must start with"),
            ("no closer", "---\nname: demo\n", 1, "frontmatter has no closing"),
            ("duplicate", "---\nname: demo\nname: private-marker\n---\n", 3, "bad or duplicate"),
            ("missing colon", "---\nname: demo\n\nprivate-marker\n---\n", 4, "bad or duplicate"),
            ("malformed scalar", '---\nname: demo\ndescription: "private-marker\n---\n', 3,
             "invalid scalar"),
        )
        for label, text, line, reason in cases:
            with self.subTest(label=label):
                path = self.skill / "SKILL.md"
                path.write_text(text)
                message, = skill_problems(self.skill)
                self.assertTrue(message.startswith(f"{path}:{line}:1: frontmatter: {reason}"),
                                message)
                self.assertNotIn("private-marker", message)


if __name__ == "__main__":
    unittest.main()
