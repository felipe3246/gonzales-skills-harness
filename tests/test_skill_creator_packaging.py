"""Check Skill Creator packaging usage, archive contents, and documentation parity."""

import ast
import importlib.util
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/skill-creator"
MANIFEST = ROOT / "tests/data/upstream-identical.tsv"
DOCS_SKILLS = ROOT / "docs/skills.md"
DOCS_REFERENCES = ROOT / "docs/references.md"

REVISION = "33375500bcea98d610eb30ce10ac4e59b89c390d"
EXPECTED_MISSING_NOTICES = {
    "skills/skill-creator/agents/comparator.md",
    "skills/skill-creator/agents/grader.md",
    "skills/skill-creator/references/improving-skills.md",
    "skills/skill-creator/references/writing-guide.md",
}


def manifest_paths():
    return {
        row.split("\t")[1]
        for row in MANIFEST.read_text(encoding="utf-8").splitlines()
        if row.strip()
    }


def section_between(text, heading, next_heading=None):
    parts = text.split(heading, 1)
    if len(parts) < 2:
        raise AssertionError(f"Missing heading: {heading}")
    body = parts[1]
    if next_heading is not None:
        body = body.split(next_heading, 1)[0]
    return body


class PackagingTests(unittest.TestCase):
    def test_published_usage(self):
        script = (SKILL / "scripts/package_skill.py").read_text(encoding="utf-8")
        self.assertNotIn("utils/package_skill.py", script)
        self.assertIn("python -m scripts.package_skill", script)
        self.assertIn("python -m scripts.package_skill /path/to/sample /path/to/dist", script)
        self.assertIn("Modified from Anthropic's Skill Creator", script)
        self.assertIn(REVISION, script)

        guide = (SKILL / "references/environments.md").read_text(encoding="utf-8")
        self.assertIn("PyYAML", guide)
        self.assertIn("Adapted from Anthropic's Skill Creator", guide)
        self.assertIn(REVISION, guide)
        self.assertNotIn("works anywhere with Python and a filesystem", guide)
        self.assertNotIn("just needs Python and a filesystem", guide)

        claude_ai = section_between(
            guide, "## Claude.ai-specific instructions", "## Cowork-Specific Instructions"
        )
        cowork = section_between(guide, "## Cowork-Specific Instructions")
        for label, section in (("Claude.ai", claude_ai), ("Cowork", cowork)):
            with self.subTest(environment=label):
                self.assertIn("python -m scripts.package_skill", section)
                self.assertIn("Python", section)
                self.assertIn("PyYAML", section)
                self.assertIn("writable destination", section)
                self.assertIn("present_files", section)

        self.assertIn("--static <workspace>/iteration-N/review.html", cowork)
        self.assertIn("outside the skill folder", cowork)
        self.assertIn("<workspace>/iteration-N/feedback.json", cowork)
        self.assertIn("--previous-workspace", cowork)

        skill_md = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        packaging = section_between(
            skill_md,
            "## Package and Present (only if `present_files` tool is available)",
            "## Claude.ai and Cowork",
        )
        self.assertIn("python -m scripts.package_skill", packaging)
        self.assertIn("Python", packaging)
        self.assertIn("PyYAML", packaging)
        self.assertIn("writable destination", packaging)
        self.assertIn("present_files", packaging)

        environments_summary = section_between(
            skill_md, "## Claude.ai and Cowork", "## Reference files"
        )
        self.assertNotIn("packaging still works", environments_summary)
        self.assertIn("PyYAML", environments_summary)
        self.assertIn("writable destination", environments_summary)
        self.assertIn("present_files", environments_summary)
        self.assertIn("--static <workspace>/iteration-N/review.html", environments_summary)
        self.assertIn("outside the skill directory", environments_summary)
        self.assertIn("<workspace>/iteration-N/feedback.json", environments_summary)
        self.assertIn("--previous-workspace", environments_summary)

        viewer = (SKILL / "eval-viewer/generate_review.py").read_text(encoding="utf-8")
        self.assertNotIn("--previous-feedback", viewer)
        self.assertIn("--previous-workspace", viewer)

    def test_packager_validator_imports_and_manifest(self):
        packager_tree = ast.parse(
            (SKILL / "scripts/package_skill.py").read_text(encoding="utf-8")
        )
        imports_validator = any(
            isinstance(node, ast.ImportFrom)
            and node.module == "scripts.quick_validate"
            and any(alias.name == "validate_skill" for alias in node.names)
            for node in ast.walk(packager_tree)
        )
        self.assertTrue(imports_validator)

        validator_tree = ast.parse(
            (SKILL / "scripts/quick_validate.py").read_text(encoding="utf-8")
        )
        imports_yaml = any(
            isinstance(node, ast.Import)
            and any(alias.name == "yaml" for alias in node.names)
            for node in ast.walk(validator_tree)
        )
        self.assertTrue(imports_yaml)

        tracked = manifest_paths()
        self.assertNotIn("skills/skill-creator/scripts/package_skill.py", tracked)
        self.assertIn("skills/skill-creator/scripts/quick_validate.py", tracked)
        self.assertIn("skills/skill-creator/LICENSE.txt", tracked)

    def test_docs_and_references_parity(self):
        skills_doc = DOCS_SKILLS.read_text(encoding="utf-8")
        needs = section_between(
            skills_doc, "## What each skill needs", "## What each skill runs, fetches, sends and writes"
        )
        row = next(
            line for line in needs.splitlines()
            if line.startswith("| [skill-creator](../skills/skill-creator/SKILL.md) |")
        )
        self.assertNotIn("Packaging needs Python with PyYAML and the `present_files` tool.", row)
        self.assertIn("PyYAML", row)
        self.assertIn("writable destination", row)
        self.assertIn("present_files", row)

        details = " ".join(section_between(
            skills_doc, "- Running `python -m scripts.package_skill ", "[Packaging workflow]"
        ).split())
        for token in (
            "imports `scripts/quick_validate.py`",
            "PyYAML",
            "writable destination",
            "runs only when the `present_files` tool is available",
            "<skill-name>.skill",
            "`__pycache__` and `node_modules` directories",
            "*.pyc",
            ".DS_Store",
            "`evals` directly at the skill root",
        ):
            self.assertIn(token, details)

        references = DOCS_REFERENCES.read_text(encoding="utf-8")
        bundled = section_between(references, "## Bundled materials", "### Matt Pocock's skills")
        ref_row = next(
            line for line in bundled.splitlines()
            if line.startswith("| [`skill-creator`](#anthropic-skill-creator) |")
        )
        self.assertIn("scripts/package_skill.py", ref_row)
        self.assertIn("references/environments.md", ref_row)
        self.assertIn(
            "Four files lack individual change notices called for by Section 4(b) of Apache 2.0.",
            ref_row,
        )

        section = " ".join(
            section_between(
                references, "### Anthropic skill-creator", "### Cathryn Lavery's Diagram Design"
            ).split()
        )
        self.assertIn("scripts/package_skill.py", section)
        self.assertIn("references/environments.md", section)
        self.assertIn("Four files lack individual change notices.", section)
        missing_block = section.split("Four files lack individual change notices.", 1)[1]
        linked_missing = set(re.findall(r"\.\./(skills/skill-creator/[^)]+)", missing_block))
        self.assertEqual(linked_missing, EXPECTED_MISSING_NOTICES)

    def test_tracked_adaptations_without_notice(self):
        if __package__:
            from .test_integrity import git_entries
        else:
            from test_integrity import git_entries

        unchanged = manifest_paths()
        missing = set()
        for name, mode in git_entries(ROOT):
            if not name.startswith("skills/skill-creator/") or name in unchanged or mode == "120000":
                continue
            content = (ROOT / name).read_bytes()
            if (b"Modified from Anthropic's Skill Creator" not in content
                    and b"Adapted from Anthropic's Skill Creator" not in content):
                missing.add(name)
        self.assertEqual(missing, EXPECTED_MISSING_NOTICES)

    @unittest.skipIf(sys.version_info < (3, 10), "Viewer requires Python 3.10+")
    def test_viewer_help_without_server(self):
        cmd = [sys.executable, "-B", "eval-viewer/generate_review.py", "--help"]
        result = subprocess.run(cmd, cwd=SKILL, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--previous-workspace", result.stdout)
        self.assertIn("--benchmark", result.stdout)
        self.assertIn("--static", result.stdout)
        self.assertNotIn("--previous-feedback", result.stdout)

    @unittest.skipIf(importlib.util.find_spec("yaml"), "Only runs when PyYAML is absent")
    def test_missing_pyyaml_reports_yaml_import_error(self):
        cmd = [sys.executable, "-B", "-m", "scripts.package_skill"]
        result = subprocess.run(cmd, cwd=SKILL, capture_output=True, text=True, timeout=15)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("No module named 'yaml'", result.stderr)

    @unittest.skipUnless(importlib.util.find_spec("yaml"), "PyYAML required for packaging")
    def test_usage_at_runtime(self):
        cmd = [sys.executable, "-B", "-m", "scripts.package_skill"]
        usage = subprocess.run(cmd, cwd=SKILL, capture_output=True, text=True, timeout=15)
        self.assertEqual(usage.returncode, 1)
        self.assertIn("python -m scripts.package_skill", usage.stdout)
        self.assertIn("python -m scripts.package_skill /path/to/sample /path/to/dist", usage.stdout)
        self.assertIn("PyYAML", usage.stdout)
        self.assertNotIn("utils/package_skill.py", usage.stdout)

    @unittest.skipUnless(importlib.util.find_spec("yaml"), "PyYAML required for packaging")
    def test_real_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            skill = base / "sample"
            skill.mkdir()
            body = b"---\nname: sample\ndescription: A small fixture\n---\n# Example\n"
            (skill / "SKILL.md").write_bytes(body)
            cmd = [sys.executable, "-B", "-m", "scripts.package_skill"]
            output = base / "dist"
            result = subprocess.run(
                [*cmd, str(skill), str(output)],
                cwd=SKILL,
                capture_output=True,
                text=True,
                timeout=15,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            with zipfile.ZipFile(output / "sample.skill") as archive:
                self.assertEqual(archive.namelist(), ["sample/SKILL.md"])
                self.assertEqual(archive.read("sample/SKILL.md"), body)

    @unittest.skipUnless(importlib.util.find_spec("yaml"), "PyYAML required for packaging")
    def test_real_archive_exclusions_default_output_and_validation_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            skill = base / "sample"
            included = {
                "SKILL.md": b"---\nname: sample\ndescription: A fixture with extras\n---\n# Sample\n",
                "references/guide.md": b"# Guide\n",
                "references/evals/nested.md": b"Nested evals folder stays included.\n",
                "scripts/helper.py": b"print('ok')\n",
            }
            excluded = {
                "evals/evals.json": b"{}\n",
                "evals/cases/case1.txt": b"skip\n",
                "__pycache__/mod.py": b"skip\n",
                "scripts/__pycache__/helper.cpython-312.pyc": b"\x00\x01",
                "scripts/stale.pyc": b"\x00\x02",
                "node_modules/pkg/index.js": b"module.exports = {};\n",
                "references/node_modules/nested.js": b"skip\n",
                ".DS_Store": b"skip\n",
                "references/.DS_Store": b"skip\n",
            }
            for rel, data in {**included, **excluded}.items():
                target = skill / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)

            expected_members = [
                "sample/SKILL.md",
                "sample/references/evals/nested.md",
                "sample/references/guide.md",
                "sample/scripts/helper.py",
            ]
            cmd = [sys.executable, "-B", "-m", "scripts.package_skill"]

            output = base / "dist"
            result = subprocess.run(
                [*cmd, str(skill), str(output)],
                cwd=SKILL,
                capture_output=True,
                text=True,
                timeout=15,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            with zipfile.ZipFile(output / "sample.skill") as archive:
                self.assertEqual(sorted(archive.namelist()), expected_members)
                for rel, data in included.items():
                    self.assertEqual(archive.read(f"sample/{rel}"), data)

            default_cwd = base / "cwd_out"
            default_cwd.mkdir()
            env = {**os.environ, "PYTHONPATH": str(SKILL)}
            default_run = subprocess.run(
                [*cmd, str(skill)],
                cwd=default_cwd,
                env=env,
                capture_output=True,
                text=True,
                timeout=15,
            )
            self.assertEqual(default_run.returncode, 0, default_run.stderr)
            with zipfile.ZipFile(default_cwd / "sample.skill") as archive:
                self.assertEqual(sorted(archive.namelist()), expected_members)

            invalid = base / "invalid"
            invalid.mkdir()
            (invalid / "SKILL.md").write_text(
                "---\nname: invalid\ndescription: Rejects extra keys\ndisable-model-invocation: true\n---\n",
                encoding="utf-8",
            )
            invalid_out = base / "invalid_dist"
            failed = subprocess.run(
                [*cmd, str(invalid), str(invalid_out)],
                cwd=SKILL,
                capture_output=True,
                text=True,
                timeout=15,
            )
            self.assertEqual(failed.returncode, 1)
            self.assertIn("Validation failed", failed.stdout)
            self.assertFalse((invalid_out / "invalid.skill").exists())


if __name__ == "__main__":
    unittest.main()
