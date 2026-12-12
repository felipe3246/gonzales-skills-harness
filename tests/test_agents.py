"""Canonical subagents (agents/*.md) and their native project projections.

Every test drives scripts/sync_project_configs.py through its command line,
the same entry point the repository and its checks use.
"""
from pathlib import Path
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

try:
    import tomllib
except ImportError:  # Python < 3.11: TOML syntax is checked where available.
    tomllib = None

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "sync_project_configs.py"
AGENT_NAMES = ("adversarial-reviewer", "change-reviewer", "coding-worker",
               "interface-designer", "researcher", "verifier")
CLIENT_FILES = {
    "claude": ".claude/agents/{}.md",
    "antigravity": ".agents/agents/{}.md",
    "codex": ".codex/agents/{}.toml",
    "kiro": ".kiro/agents/{}.json",
}
MARKER = ("Generated from agents/{}.md by scripts/sync_project_configs.py."
          " Edit the source and re-run the script.")
EXPECTED_TOOLS = {
    "researcher": {
        "claude": ["Read", "Grep", "Glob", "WebFetch", "WebSearch"],
        "antigravity": ["read_file", "search_web"],
        "kiro": ["read", "web"],
    },
    "coding-worker": {
        "claude": ["Read", "Grep", "Glob", "Edit", "Write", "Bash"],
        "antigravity": ["read_file", "edit_file", "write_file", "run_command", "manage_task"],
        "kiro": ["read", "write", "shell"],
    },
    "verifier": {
        "claude": ["Read", "Grep", "Glob", "Bash"],
        "antigravity": ["read_file", "run_command", "manage_task"],
        "kiro": ["read", "shell"],
    },
    "adversarial-reviewer": {
        "claude": ["Read", "Grep", "Glob"],
        "antigravity": ["read_file"],
        "kiro": ["read"],
    },
    "change-reviewer": {
        "claude": ["Read", "Grep", "Glob"],
        "antigravity": ["read_file"],
        "kiro": ["read"],
    },
    "interface-designer": {
        "claude": ["Read", "Grep", "Glob"],
        "antigravity": ["read_file"],
        "kiro": ["read"],
    },
}
WRITE_TOOLS = {"Edit", "Write", "NotebookEdit", "edit_file", "write_file", "write"}
DENY_WRITES = {"capability": "fs_write", "match": ["**"], "effect": "deny"}
SOURCE = """---
name: alpha
description: "Alpha agent: reads things."
capabilities:
  - read
  - shell
---

# Alpha

Do the alpha thing.
"""
RULE = '---\ndescription: x\nglobs:\n  - "a/*"\n---\nbody\n'


def run(root, *args):
    return subprocess.run([sys.executable, str(SCRIPT), "--root", str(root), *args],
                          capture_output=True, text=True)


def frontmatter(text):
    """Parse the flat frontmatter this generator emits (JSON-compatible scalars)."""
    lines = text.split("\n")
    assert lines[0] == "---", text[:80]
    end = lines.index("---", 1)
    fields = {}
    for line in lines[1:end]:
        if line.startswith("#"):
            continue
        key, _, value = line.partition(": ")
        value = value.strip()
        try:
            fields[key] = json.loads(value)
        except ValueError:
            fields[key] = value
    return fields, "\n".join(lines[end + 1:])


def native_yaml(front):
    """Parse YAML with an installed native parser (PyYAML or Ruby's Psych), else None."""
    try:
        import yaml
        return yaml.safe_load(front)
    except ImportError:
        pass
    ruby = shutil.which("ruby")
    if ruby is None:
        return None
    script = 'require "yaml"; require "json"; puts JSON.dump(YAML.safe_load(STDIN.read))'
    result = subprocess.run([ruby, "-e", script], input=front, capture_output=True,
                            text=True, check=True)
    return json.loads(result.stdout)


def paragraph(text, opening):
    blocks = [block for block in text.split("\n\n") if block.lstrip().startswith(opening)]
    assert len(blocks) == 1, opening
    return " ".join(blocks[0].split())


def section(text, start, stop):
    return " ".join(text[text.index(start):text.index(stop)].split())


class Fixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.write("rules/r.md", RULE)
        self.write("agents/alpha.md", SOURCE)

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def read(self, rel):
        return (self.root / rel).read_text(encoding="utf-8")

    def generate(self, code=0):
        result = run(self.root)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result

    def projections(self, name="alpha"):
        return {client: pattern.format(name) for client, pattern in CLIENT_FILES.items()}


class ProjectionFormatTests(Fixture):
    def test_generates_exact_native_files(self):
        self.generate()
        body = "# Alpha\n\nDo the alpha thing.\n"
        self.assertEqual(self.read(".claude/agents/alpha.md"),
                         "---\n# " + MARKER.format("alpha") + '\nname: "alpha"\n'
                         'description: "Alpha agent: reads things."\n'
                         "tools: Read, Grep, Glob, Bash\nmodel: inherit\n---\n\n" + body)
        self.assertEqual(self.read(".agents/agents/alpha.md"),
                         "---\n# " + MARKER.format("alpha") + '\nname: "alpha"\n'
                         'description: "Alpha agent: reads things."\n'
                         'tools: ["read_file", "run_command", "manage_task"]\n'
                         "subagent: true\nmainAgent: false\n---\n\n" + body)
        self.assertEqual(self.read(".codex/agents/alpha.toml"),
                         "# " + MARKER.format("alpha") + "\n" 'name = "alpha"\n'
                         'description = "Alpha agent: reads things."\n'
                         'developer_instructions = """\n' + body + '"""\n')
        kiro = json.loads(self.read(".kiro/agents/alpha.json"))
        self.assertEqual(kiro, {
            "name": "alpha",
            "description": "Alpha agent: reads things.",
            "prompt": "<!-- " + MARKER.format("alpha") + " -->\n\n" + body,
            "tools": ["read", "shell"],
            "permissions": {"rules": [DENY_WRITES]},
        })
        self.assertTrue(self.read(".kiro/agents/alpha.json").endswith("}\n"))
        self.assertEqual(run(self.root, "--check").returncode, 0)

    def test_yaml_ambiguous_names_stay_strings(self):
        (self.root / "agents/alpha.md").unlink()
        for name in ("true", "null", "yes", "off"):
            self.write(f"agents/{name}.md", SOURCE.replace("name: alpha", f"name: {name}"))
        self.generate()
        for name in ("true", "null", "yes", "off"):
            for client in ("claude", "antigravity"):
                text = self.read(CLIENT_FILES[client].format(name))
                with self.subTest(name=name, client=client):
                    self.assertIn(f'\nname: "{name}"\n', text)
                    parsed = native_yaml(text.split("\n---\n", 1)[0][4:])
                    if parsed is None:
                        self.skipTest("no native YAML parser (PyYAML or ruby) installed")
                    self.assertEqual(parsed["name"], name)
                    self.assertIsInstance(parsed["description"], str)

    def test_projections_parse_as_native_syntax(self):
        self.write("agents/alpha.md", SOURCE.replace(
            "Do the alpha thing.", 'Quote """ and \\ back\\slash, tab\tesc\x1b and "q".'))
        self.generate()
        files = self.projections()
        if tomllib is None:
            self.skipTest("tomllib needs Python 3.11+")
        codex = tomllib.loads(self.read(files["codex"]))
        self.assertEqual(codex["developer_instructions"],
                         '# Alpha\n\nQuote """ and \\ back\\slash, tab\tesc\x1b and "q".\n')
        kiro = json.loads(self.read(files["kiro"]))
        self.assertTrue(kiro["prompt"].endswith('tab\tesc\x1b and "q".\n'))
        for client in ("claude", "antigravity"):
            fields, body = frontmatter(self.read(files[client]))
            self.assertEqual(fields["name"], "alpha")
            self.assertIn('Quote """', body)

    def test_generation_is_idempotent_and_check_passes(self):
        self.generate()
        files = self.projections()
        first = {rel: (self.root / rel).read_bytes() for rel in files.values()}
        mtimes = {rel: os.stat(self.root / rel).st_mtime_ns for rel in files.values()}
        result = self.generate()
        self.assertEqual(result.stdout, "")
        self.assertEqual(first, {rel: (self.root / rel).read_bytes() for rel in files.values()})
        self.assertEqual(mtimes, {rel: os.stat(self.root / rel).st_mtime_ns
                                  for rel in files.values()})


class ModelAndEffortTests(Fixture):
    def test_default_inherits_model_and_effort(self):
        self.generate()
        files = self.projections()
        claude, _ = frontmatter(self.read(files["claude"]))
        self.assertEqual(claude["model"], "inherit")
        self.assertNotIn("effort", claude)
        antigravity, _ = frontmatter(self.read(files["antigravity"]))
        self.assertNotIn("model", antigravity)
        codex = self.read(files["codex"])
        self.assertNotRegex(codex, r"(?m)^model")
        self.assertNotIn("model", json.loads(self.read(files["kiro"])))

    def test_per_client_overrides_are_independent(self):
        self.write("agents/alpha.md", SOURCE.replace(
            "capabilities:", "claude-model: sonnet\nclaude-effort: high\n"
            "codex-effort: medium\nkiro-model: claude-sonnet-x\n"
            "antigravity-model: flash\ncapabilities:"))
        self.generate()
        files = self.projections()
        claude, _ = frontmatter(self.read(files["claude"]))
        self.assertEqual((claude["model"], claude["effort"]), ("sonnet", "high"))
        codex = self.read(files["codex"])
        self.assertIn('\nmodel_reasoning_effort = "medium"\n', codex)
        self.assertNotRegex(codex, r"(?m)^model =")
        self.assertEqual(json.loads(self.read(files["kiro"]))["model"], "claude-sonnet-x")
        antigravity, _ = frontmatter(self.read(files["antigravity"]))
        self.assertEqual(antigravity["model"], "flash")

    def test_codex_effort_accepts_any_non_empty_value(self):
        for value in ("none", "minimal", "ultra", "model-defined-effort"):
            with self.subTest(value=value):
                self.write("agents/alpha.md", SOURCE.replace(
                    "capabilities:", f"codex-effort: {value}\ncapabilities:"))
                self.generate()
                self.assertIn(f'\nmodel_reasoning_effort = "{value}"\n',
                              self.read(".codex/agents/alpha.toml"))

    def test_invalid_overrides_are_rejected(self):
        cases = {
            "bad claude effort": "claude-effort: extreme\n",
            "claude effort uses Codex values": "claude-effort: minimal\n",
            "empty codex effort": 'codex-effort: ""\n',
            "effort unsupported by kiro": "kiro-effort: high\n",
            "effort unsupported by antigravity": "antigravity-effort: high\n",
            "bad antigravity tier": "antigravity-model: huge\n",
            "empty model": 'codex-model: ""\n',
        }
        for label, line in cases.items():
            with self.subTest(label=label):
                self.write("agents/alpha.md", SOURCE.replace("capabilities:", line + "capabilities:"))
                result = run(self.root)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("agents/alpha.md", result.stderr)
                self.assertNotIn("Traceback", result.stderr)


class SourceValidationTests(Fixture):
    def test_invalid_sources_are_rejected(self):
        cases = {
            "name differs from file": SOURCE.replace("name: alpha", "name: beta"),
            "bad name": SOURCE.replace("name: alpha", "name: Alpha"),
            "no description": SOURCE.replace('description: "Alpha agent: reads things."\n', ""),
            "no capabilities": SOURCE.replace("capabilities:\n  - read\n  - shell\n", ""),
            "unknown capability": SOURCE.replace("  - shell", "  - admin"),
            "duplicate capability": SOURCE.replace("  - shell", "  - read"),
            "read missing": SOURCE.replace("  - read\n", ""),
            "inline list": SOURCE.replace("capabilities:\n  - read\n  - shell", "capabilities: [read]"),
            "unknown key": SOURCE.replace("capabilities:", "color: red\ncapabilities:"),
            "empty body": SOURCE.split("# Alpha")[0],
            "no frontmatter": "# Alpha\n",
        }
        for label, text in cases.items():
            with self.subTest(label=label):
                self.write("agents/alpha.md", text)
                for args in ((), ("--check",)):
                    result = run(self.root, *args)
                    self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                    self.assertIn("agents/alpha.md", result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
                self.assertFalse((self.root / ".claude/agents/alpha.md").exists())

    def test_builtin_agent_names_are_refused(self):
        for name in ("worker", "explorer", "default", "research", "general-purpose", "plan",
                     "explore", "claude", "web-fetch", "statusline-setup", "claude-code-guide"):
            with self.subTest(name=name):
                (self.root / "agents").joinpath("alpha.md").unlink(missing_ok=True)
                for path in (self.root / "agents").glob("*.md"):
                    path.unlink()
                self.write(f"agents/{name}.md", SOURCE.replace("name: alpha", f"name: {name}"))
                result = run(self.root)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("built-in", result.stderr)

    def test_missing_agents_directory_is_allowed(self):
        (self.root / "agents/alpha.md").unlink()
        (self.root / "agents").rmdir()
        self.generate()
        self.assertFalse((self.root / ".claude/agents").exists())


class PreservationTests(Fixture):
    def test_third_party_agents_and_sibling_configs_are_preserved(self):
        third = {
            ".claude/agents/reviewer.md": "---\nname: reviewer\ndescription: mine\n---\nmine\n",
            ".claude/agents/team/helper.md": "---\nname: helper\ndescription: x\n---\nx\n",
            ".codex/agents/mine.toml": 'name = "mine"\ndescription = "x"\n',
            ".codex/hooks.json": '{"hooks": {}}\n',
            ".kiro/agents/mine.json": '{"name": "mine"}\n',
            ".agents/agents/mine/agent.md": "---\nname: mine\n---\nx\n",
            ".agents/rules/manual.md": "manual\n",
        }
        for rel, text in third.items():
            self.write(rel, text)
        self.generate()
        for rel, text in third.items():
            with self.subTest(rel=rel):
                self.assertEqual(self.read(rel), text)
        self.assertEqual(run(self.root, "--check").returncode, 0)

    def test_file_at_a_generated_path_is_refused(self):
        for rel in self.projections().values():
            with self.subTest(rel=rel):
                self.write(rel, "hand written\n")
                for args in ((), ("--check",)):
                    result = run(self.root, *args)
                    self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                    self.assertIn(rel, result.stderr)
                self.assertEqual(self.read(rel), "hand written\n")
                (self.root / rel).unlink()

    def snapshot(self):
        return {path.relative_to(self.root).as_posix(): path.read_bytes()
                for path in sorted(self.root.rglob("*")) if path.is_file()}

    def test_same_name_elsewhere_is_a_collision(self):
        cases = {
            ".claude/agents/team/other.md": "---\nname: alpha\ndescription: x\n---\nx\n",
            ".claude/agents/commented.md": "---\nname: alpha # role\ndescription: x\n---\nx\n",
            ".claude/agents/quoted.md": "---\nname: 'alpha'\ndescription: x\n---\nx\n",
            ".agents/agents/alpha/agent.md": "---\ndescription: x\n---\nx\n",
            ".agents/agents/other.md": '---\nname: "alpha"\ndescription: x\n---\nx\n',
            ".codex/agents/other.toml": 'name = "alpha"\ndescription = "x"\n',
            ".codex/agents/indented.toml": '  name = "alpha"  # role\ndescription = "x"\n',
            ".codex/agents/deep/literal.toml": "# notes\n'name' = 'alpha'\n",
            ".codex/agents/arrays.toml": 'list = [\n  ["x"],\n]\nname = "alpha"\n',
            ".kiro/agents/alpha.md": "---\ndescription: x\n---\nx\n",
            ".kiro/agents/other.json": '{"name": "alpha"}\n',
        }
        self.generate()
        self.write("agents/alpha.md", SOURCE.replace("Do the alpha thing.", "Changed."))
        for rel, text in cases.items():
            with self.subTest(rel=rel):
                self.write(rel, text)
                before = self.snapshot()
                for args in ((), ("--check",)):
                    result = run(self.root, *args)
                    self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                    self.assertIn(rel, result.stderr)
                    self.assertIn("alpha", result.stderr)
                    self.assertEqual(self.snapshot(), before)
                (self.root / rel).unlink()

    # Legitimate root-name spellings each client accepts. NAME is substituted:
    # "alpha" must collide with agents/alpha.md, "other" must not.
    NAME_FORMS = {
        ".codex/agents/00-trim.toml": 'name = " NAME "\ndescription = "x"\n',
        ".codex/agents/00-triple.toml": 'name = """NAME"""\ndescription = "x"\n',
        ".codex/agents/00-escaped-triple.toml": 'name = """\\u0020NAME"""\n',
        ".codex/agents/00-literal-triple.toml": "name = \'\'\'NAME\'\'\'\n",
        ".codex/agents/00-comment.toml": '# example = """\nname = "NAME"\ndescription = "x"\n',
        ".codex/agents/00-inline-comment.toml": 'x = 1 # """\nname = "NAME"\n',
        ".codex/agents/00-list.toml": 'labels = [\n  "[", # another [ in a comment\n]\nname = "NAME"\n',
        ".claude/agents/quoted-key.md": '---\n"name": NAME\ndescription: x\n---\nx\n',
        ".claude/agents/aligned-key.md": "---\nname  : NAME\ndescription: x\n---\nx\n",
        ".claude/agents/single-key.md": "---\n'name': NAME\n---\nx\n",
        ".claude/agents/indented.md": "---\n  description: x\n  name: NAME\n---\nx\n",
        ".claude/agents/folded.md": "---\nname: >-\n  NAME\ndescription: x\n---\nx\n",
        ".claude/agents/block-comment.md": "---\nname: >-\n    NAME\n  # role name\n---\nx\n",
        ".claude/agents/explicit-indent.md": "---\n  name: |2-\n    NAME\n   # role name\n---\nx\n",
        ".claude/agents/literal.md": "---\ndescription: x\nname: |\n    NAME\n---\nx\n",
        ".claude/agents/spaced.md": '---\nname: " NAME "\n---\nx\n',
        ".claude/agents/comment.md": "---\n# name: alpha\nname: NAME\n---\nx\n",
        ".kiro/agents/spaced.json": '{"name": " NAME "}\n',
    }
    # Spellings the reader cannot settle safely: refused with a diagnostic.
    UNREADABLE = {
        ".claude/agents/tagged.md": "---\nname: !!str alpha\n---\nx\n",
        ".claude/agents/alias.md": "---\nbase: &n alpha\nname: *n\n---\nx\n",
        ".claude/agents/multiline.md": "---\nname: al\n  pha\n---\nx\n",
        ".claude/agents/open-quote.md": '---\nname: "al\n  pha"\n---\nx\n',
        ".claude/agents/flow.md": "---\n{name: alpha}\n---\nx\n",
        ".claude/agents/twice.md": "---\nname: one\nname: two\n---\nx\n",
        ".claude/agents/unterminated.md": '---\nname: "alpha\n---\nx\n',
        ".claude/agents/escaped.md": '---\nname: "\\x61lpha"\n---\nx\n',
    }

    def test_each_legitimate_name_form_is_read(self):
        self.generate()
        self.write("agents/alpha.md", SOURCE.replace("Do the alpha thing.", "Drifted."))
        for rel, template in self.NAME_FORMS.items():
            with self.subTest(rel=rel, name="alpha"):
                self.write(rel, template.replace("NAME", "alpha"))
                before = self.snapshot()
                for args in (("--check",), ()):
                    result = run(self.root, *args)
                    self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                    self.assertIn(f"{rel}: declares agent 'alpha'", result.stderr)
                    self.assertEqual(self.snapshot(), before)
            with self.subTest(rel=rel, name="other"):
                self.write(rel, template.replace("NAME", "other"))
                result = run(self.root, "--check")
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertNotIn(rel, result.stdout + result.stderr)
            (self.root / rel).unlink()

    def test_sync_preserves_distinct_names_in_supported_forms(self):
        for rel, template in self.NAME_FORMS.items():
            self.write(rel, template.replace("NAME", Path(rel).stem))
        self.generate()
        self.assertEqual(run(self.root, "--check").returncode, 0)
        for rel, template in self.NAME_FORMS.items():
            with self.subTest(rel=rel):
                self.assertEqual((self.root / rel).read_bytes(),
                                 template.replace("NAME", Path(rel).stem).encode("utf-8"))

    def test_sync_keeps_distinct_quoted_toml_names_during_repair(self):
        cases = [
            (r'"""al"ph\u0061"""', 'al"pha'),
            ('"""alpha""""', 'alpha"'),
            ('"""alpha"""""', 'alpha""'),
            ("'''alpha''''", "alpha'"),
            ("'''alpha'''''", "alpha''"),
            (r'"""alpha\"""omega"""', 'alpha"""omega'),
        ]
        self.generate()
        self.write("agents/alpha.md", SOURCE.replace("Do the alpha thing.", "Drifted."))
        files = {}
        for index, (value, expected) in enumerate(cases):
            rel = f".codex/agents/quoted-{index}.toml"
            text = f'name = {value} # """ in a comment\n'
            if tomllib is not None:
                self.assertEqual(tomllib.loads(text)["name"], expected)
            self.write(rel, text)
            files[rel] = text.encode("utf-8")
        before = self.snapshot()
        self.assertEqual(run(self.root, "--check").returncode, 1)
        self.assertEqual(self.snapshot(), before)
        self.generate()
        self.assertEqual(run(self.root, "--check").returncode, 0)
        for rel, content in files.items():
            self.assertEqual((self.root / rel).read_bytes(), content, rel)

    def test_unreadable_name_forms_are_refused_with_a_diagnostic(self):
        self.generate()
        self.write("agents/alpha.md", SOURCE.replace("Do the alpha thing.", "Drifted."))
        for rel, text in self.UNREADABLE.items():
            with self.subTest(rel=rel):
                self.write(rel, text)
                before = self.snapshot()
                for args in (("--check",), ()):
                    result = run(self.root, *args)
                    self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                    self.assertIn(f"{rel}: cannot read the agent name", result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertEqual(self.snapshot(), before)
                (self.root / rel).unlink()

    def test_multi_line_toml_name_is_never_silently_absent(self):
        """tomllib reads it as a collision; the 3.9 line scan refuses it as unreadable."""
        self.generate()
        rel = ".codex/agents/00-multi.toml"
        self.write(rel, 'name = """\nalpha"""\n')
        before = self.snapshot()
        for args in (("--check",), ()):
            result = run(self.root, *args)
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn(rel, result.stderr)
            self.assertEqual(self.snapshot(), before)

    def test_toml_that_codex_cannot_parse_has_no_name(self):
        if tomllib is None:
            self.skipTest("the Python < 3.11 line scan does not validate TOML")
        self.write(".codex/agents/00-broken.toml", 'name = "alpha"\nname = "beta"\n')
        self.generate()
        self.assertEqual(run(self.root, "--check").returncode, 0)

    def test_name_forms_match_native_parsers(self):
        """Oracle: the YAML forms parse to the same stripped name natively."""
        for rel, template in self.NAME_FORMS.items():
            if not rel.endswith(".md"):
                continue
            front = template.replace("NAME", "alpha").split("\n---\n", 1)[0][4:]
            parsed = native_yaml(front)
            if parsed is None:
                self.skipTest("no native YAML parser (PyYAML or ruby) installed")
            with self.subTest(rel=rel):
                self.assertEqual(parsed["name"].strip(), "alpha")
        if tomllib is None:
            return
        for rel, template in self.NAME_FORMS.items():
            if rel.endswith(".toml"):
                with self.subTest(rel=rel):
                    self.assertEqual(tomllib.loads(template.replace("NAME", "alpha"))["name"].strip(),
                                     "alpha")

    def test_names_inside_strings_tables_or_unscanned_paths_do_not_collide(self):
        cases = {
            ".codex/agents/other.toml": 'description = "x"\ndeveloper_instructions = """\n'
                                        'intro\nname = "alpha"\n"""\nname = "other"\n',
            ".codex/agents/literal.toml": "notes = \'\'\'\nname = 'alpha'\n\'\'\'\n",
            ".codex/agents/literal-name.toml": "name = '''\\u0061lpha'''\n",
            ".codex/agents/escaped-opener.toml": 'notes = """text \\""" continues\n'
                                                 'name = "alpha"\n"""\nname = "other"\n',
            ".codex/agents/escaped-body.toml": 'notes = """\ntext \\""" continues\n'
                                               'name = "alpha"\n"""\nname = "other"\n',
            ".codex/agents/table.toml": 'description = "x"\n[mcp_servers.alpha]\nname = "alpha"\n',
            ".codex/agents/inline.toml": 'meta = { name = "alpha" }\nlist = [\n  "x",\n]\n'
                                         'name = "inline"\n',
            ".codex/agents/alpha.md": "# maintainer notes\n",
            ".codex/agents/alpha.json": '{"name": "alpha"}\n',
            ".claude/agents/nested.md": "---\nname: nested\ndescription: |\n  name: alpha\n"
                                        "meta:\n  name: alpha\n---\nname: alpha\n",
            ".claude/agents/team/alpha.md": "# notes without frontmatter\n",
            ".claude/agents/body.md": "---\ndescription: x\n---\nname: alpha\n",
            ".claude/agents/plain.md": "---\nname:alpha\n---\nx\n",
            ".claude/agents/block-text.md": "---\nname: |-\n    alpha\n    # role name\n---\nx\n",
            ".claude/agents/explicit-block-text.md": "---\nname: |2-\n    alpha\n  # role name\n---\nx\n",
            ".claude/agents/alpha.toml": 'name = "alpha"\n',
            ".agents/agents/team/notes.md": "---\nname: alpha\n---\nx\n",
            ".agents/agents/alpha.json": '{"name": "alpha"}\n',
            ".kiro/agents/sub/alpha.json": '{"name": "alpha"}\n',
            ".kiro/agents/other.json": '{"name": "other", "meta": {"name": "alpha"}}\n',
            ".kiro/agents/alpha.toml": 'name = "alpha"\n',
        }
        for rel, text in cases.items():
            self.write(rel, text)
        for args in ((), ("--check",), ()):
            result = run(self.root, *args)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for rel, text in cases.items():
            with self.subTest(rel=rel):
                self.assertEqual((self.root / rel).read_bytes(), text.encode("utf-8"))

    def test_marker_in_a_foreign_body_does_not_grant_ownership(self):
        rel = ".claude/agents/notes.md"
        text = "---\nname: notes\ndescription: x\n---\n\n# " + MARKER.format("notes") + "\n"
        self.write(rel, text)
        self.generate()
        self.assertEqual(self.read(rel), text)

    def test_symlinked_agent_directories_are_refused(self):
        outside_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(outside_tmp.cleanup)
        outside = Path(outside_tmp.name)
        for link in (".claude/agents", ".codex", ".kiro/agents", ".agents/agents"):
            with self.subTest(link=link):
                target = self.root / link
                target.parent.mkdir(parents=True, exist_ok=True)
                os.symlink(outside, target)
                for args in ((), ("--check",)):
                    result = run(self.root, *args)
                    self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                    self.assertIn("symlink", result.stderr)
                self.assertEqual(list(outside.iterdir()), [])
                target.unlink()


class CheckTests(Fixture):
    def test_check_reports_drift_without_writing(self):
        files = self.projections()
        result = run(self.root, "--check")
        self.assertEqual(result.returncode, 1)
        for rel in files.values():
            self.assertIn(f"missing: {rel}", result.stdout)
            self.assertFalse((self.root / rel).exists())
        self.generate()
        self.write(files["codex"], self.read(files["codex"]) + "# drift\n")
        result = run(self.root, "--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"modified: {files['codex']}", result.stdout)

    def test_stale_projections_are_reported_then_removed(self):
        self.generate()
        self.write(".claude/agents/manual.md", "---\nname: manual\ndescription: x\n---\nx\n")
        (self.root / "agents/alpha.md").unlink()
        result = run(self.root, "--check")
        self.assertEqual(result.returncode, 1)
        for rel in self.projections().values():
            self.assertIn(f"orphan: {rel}", result.stdout)
        self.generate()
        for rel in self.projections().values():
            self.assertFalse((self.root / rel).exists(), rel)
        self.assertTrue((self.root / ".claude/agents/manual.md").exists())
        self.assertEqual(run(self.root, "--check").returncode, 0)


class RepositoryAgentTests(unittest.TestCase):
    """The committed agents/ sources and their committed projections."""

    def text(self, rel):
        return (ROOT / rel).read_text(encoding="utf-8")

    def flat(self, rel):
        return " ".join(self.text(rel).split())

    def test_canonical_agent_catalog(self):
        self.assertEqual(sorted(p.stem for p in (ROOT / "agents").glob("*.md")),
                         list(AGENT_NAMES))

    def test_committed_projections_are_in_sync(self):
        result = subprocess.run([sys.executable, str(SCRIPT), "--check"],
                                capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_tool_scope_per_client(self):
        for name, expected in EXPECTED_TOOLS.items():
            claude, _ = frontmatter(self.text(CLIENT_FILES["claude"].format(name)))
            antigravity, _ = frontmatter(self.text(CLIENT_FILES["antigravity"].format(name)))
            kiro = json.loads(self.text(CLIENT_FILES["kiro"].format(name)))
            with self.subTest(name=name):
                self.assertEqual(claude["tools"].split(", "), expected["claude"])
                self.assertEqual(antigravity["tools"], expected["antigravity"])
                self.assertEqual(kiro["tools"], expected["kiro"])
                self.assertNotIn("Agent", claude["tools"])
                if name != "coding-worker":
                    granted = set(expected["claude"] + expected["antigravity"] + expected["kiro"])
                    self.assertFalse(granted & WRITE_TOOLS, granted & WRITE_TOOLS)
                    self.assertEqual(kiro["permissions"], {"rules": [DENY_WRITES]})
                else:
                    self.assertNotIn("permissions", kiro)

    def test_all_agents_inherit_model_and_effort(self):
        for name in AGENT_NAMES:
            with self.subTest(name=name):
                claude, _ = frontmatter(self.text(CLIENT_FILES["claude"].format(name)))
                self.assertEqual(claude["model"], "inherit")
                self.assertNotIn("effort", claude)
                self.assertNotIn("model", frontmatter(
                    self.text(CLIENT_FILES["antigravity"].format(name)))[0])
                self.assertNotRegex(self.text(CLIENT_FILES["codex"].format(name)),
                                    r"(?m)^model")
                self.assertNotIn("model", json.loads(self.text(CLIENT_FILES["kiro"].format(name))))
                if tomllib is not None:
                    codex = tomllib.loads(self.text(CLIENT_FILES["codex"].format(name)))
                    self.assertEqual(sorted(codex),
                                     ["description", "developer_instructions", "name"])

    def test_ub_mode_contract_and_cleanup_are_verbatim_where_required(self):
        guidelines = self.text("guidelines/AGENTS.md")
        contract = paragraph(guidelines, "**Coding default (ub-mode).**")
        cleanup = section(guidelines, "**Leave the machine as you found it",
                          "**These guidelines are working if:**").rsplit(" ---", 1)[0]
        for name in AGENT_NAMES:
            body = " ".join(self.text(f"agents/{name}.md").split())
            with self.subTest(name=name):
                if name in ("coding-worker", "verifier"):
                    self.assertIn(contract, body)
                    self.assertIn(cleanup, body)
                elif name == "change-reviewer":
                    self.assertIn("ub-mode", body)
                    self.assertNotIn(contract, body)
                else:
                    self.assertNotIn("ub-mode", body)

    def test_role_contracts(self):
        researcher = self.flat("agents/researcher.md")
        self.assertIn("Read-only", researcher)
        self.assertIn("Return exactly one Markdown document", researcher)
        self.assertIn("caller saves it", researcher)
        verifier = self.flat("agents/verifier.md")
        self.assertIn("**evidence path**", verifier)
        self.assertIn("`verification-planning`", verifier)
        self.assertIn("this rule is an instruction, not a block", verifier)
        designer = self.text("agents/interface-designer.md")
        self.assertIn("Propose interfaces, not code", designer)
        glossary = self.text("skills/codebase-design/SKILL.md")
        terms = re.findall(r"^- \*\*(\w+)\*\*:", designer, flags=re.M)
        self.assertEqual(len(terms), 8)
        for term in terms:
            with self.subTest(term=term):
                self.assertIn(f"**{term}**", glossary)
        reviewer = self.flat("agents/change-reviewer.md")
        self.assertIn("Read-only", reviewer)
        self.assertIn("**Spec verdict**: per acceptance criterion, `met`, `gap` or `unknown`",
                      reviewer)
        self.assertIn("**Quality verdict**: `approve`, `changes requested` or `inconclusive`",
                      reviewer)
        self.assertIn("`verifier`", reviewer)
        adversarial = self.flat("agents/adversarial-reviewer.md")
        self.assertIn("Read-only", adversarial)
        self.assertIn("`verifier`", adversarial)

    def test_worker_handoff_preserves_report_fields_and_names_readiness(self):
        worker = self.text("agents/coding-worker.md")
        for status in ("DONE", "DONE_WITH_CONCERNS", "NEEDS_CONTEXT", "BLOCKED"):
            with self.subTest(status=status):
                self.assertIn(f"`{status}`", worker)
        for field in ("Changed", "Evidence", "Action log", "Limits and leftovers"):
            with self.subTest(field=field):
                self.assertIn(f"**{field}**:", worker)

    def test_adversarial_handoff_names_the_snapshot_and_finding_disposition(self):
        reviewer = self.text("agents/adversarial-reviewer.md")
        for field in ("Reviewed snapshot", "Findings", "Evidence needed"):
            with self.subTest(field=field):
                self.assertIn(f"**{field}**:", reviewer)
        for outcome in ("supported", "ruled out", "unresolved"):
            with self.subTest(outcome=outcome):
                self.assertIn(f"`{outcome}`", reviewer)

    def test_skills_route_to_the_agents_with_fallbacks(self):
        research = self.flat("skills/research/SKILL.md")
        self.assertIn("`researcher`", research)
        self.assertIn("If the `researcher` subagent is not available", research)
        design = self.text("skills/codebase-design/DESIGN-IT-TWICE.md")
        self.assertIn("`interface-designer`", design)


if __name__ == "__main__":
    unittest.main()
