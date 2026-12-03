from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "sync_project_configs.py"
MARKER = ("<!-- Generated from rules/alpha.md by scripts/sync_project_configs.py."
          " Edit the source and re-run the script. -->")
ALPHA = """---
description: Alpha rule for Python and docs.
globs:
  - "src/*.py"
  - "docs/**"
---

Keep it short.
"""
BODY = "\n" + MARKER + "\n\nKeep it short.\n"
EXPECTED = {
    ".claude/rules/alpha.md":
        '---\npaths:\n  - "src/*.py"\n  - "docs/**"\n---\n' + BODY,
    ".agents/rules/alpha.md":
        '---\ntrigger: glob\ndescription: "Alpha rule for Python and docs."\n'
        'globs: "src/*.py, docs/**"\n---\n' + BODY,
    ".kiro/steering/alpha.md":
        '---\ninclusion: fileMatch\nfileMatchPattern: ["src/*.py", "docs/**"]\n---\n' + BODY,
}


def run(root, *args):
    return subprocess.run([sys.executable, str(SCRIPT), "--root", str(root), *args],
                          capture_output=True, text=True)


class RepositorySyncTests(unittest.TestCase):
    def test_committed_projections_are_in_sync(self):
        self.assertTrue(sorted((ROOT / "rules").glob("*.md")), "rules/ has no source rules")
        result = subprocess.run([sys.executable, str(SCRIPT), "--check"],
                                capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class GeneratorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.write("rules/alpha.md", ALPHA)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def generate(self):
        result = run(self.root)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def check(self):
        return run(self.root, "--check")

    def test_generates_exact_frontmatter_for_each_client(self):
        self.generate()
        for rel, text in EXPECTED.items():
            with self.subTest(rel=rel):
                self.assertEqual((self.root / rel).read_text(encoding="utf-8"), text)
        self.assertEqual(self.check().returncode, 0)

    def test_single_glob_uses_plain_kiro_pattern(self):
        self.write("rules/alpha.md", ALPHA.replace('  - "docs/**"\n', ""))
        self.generate()
        kiro = (self.root / ".kiro/steering/alpha.md").read_text(encoding="utf-8")
        self.assertIn('\nfileMatchPattern: "src/*.py"\n', kiro)

    def test_generation_is_idempotent(self):
        self.generate()
        first = {rel: (self.root / rel).read_bytes() for rel in EXPECTED}
        self.generate()
        self.assertEqual(first, {rel: (self.root / rel).read_bytes() for rel in EXPECTED})

    def test_manual_files_are_preserved_and_ignored(self):
        self.write(".claude/rules/manual.md", "hand written\n")
        self.write(".kiro/steering/project-notes.md", "---\ninclusion: always\n---\nmine\n")
        self.generate()
        self.assertEqual((self.root / ".claude/rules/manual.md").read_text(), "hand written\n")
        self.assertTrue((self.root / ".kiro/steering/project-notes.md").exists())
        self.assertEqual(self.check().returncode, 0)

    def test_check_reports_modified_projection(self):
        self.generate()
        self.write(".agents/rules/alpha.md", EXPECTED[".agents/rules/alpha.md"] + "drift\n")
        result = self.check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("modified: .agents/rules/alpha.md", result.stdout)

    def test_check_reports_missing_projection(self):
        self.generate()
        (self.root / ".kiro/steering/alpha.md").unlink()
        result = self.check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing: .kiro/steering/alpha.md", result.stdout)

    def test_stale_projection_is_reported_then_removed(self):
        self.write("rules/beta.md", ALPHA.replace("Alpha", "Beta"))
        self.write(".claude/rules/manual.md", "hand written\n")
        self.generate()
        (self.root / "rules/beta.md").unlink()
        result = self.check()
        self.assertNotEqual(result.returncode, 0)
        for rel in (".claude/rules/beta.md", ".agents/rules/beta.md", ".kiro/steering/beta.md"):
            self.assertIn(f"orphan: {rel}", result.stdout)
        self.generate()
        for rel in (".claude/rules/beta.md", ".agents/rules/beta.md", ".kiro/steering/beta.md"):
            self.assertFalse((self.root / rel).exists(), rel)
        self.assertTrue((self.root / ".claude/rules/manual.md").exists())
        self.assertEqual(self.check().returncode, 0)

    def test_invalid_source_rules_are_rejected(self):
        cases = {
            "no globs": "---\ndescription: x\n---\nbody\n",
            "no description": '---\nglobs:\n  - "a/*"\n---\nbody\n',
            "unknown key": '---\ndescription: x\nname: y\nglobs:\n  - "a/*"\n---\nbody\n',
            "comma in glob": '---\ndescription: x\nglobs:\n  - "a/{b,c}"\n---\nbody\n',
            "no frontmatter": "body only\n",
        }
        for label, text in cases.items():
            with self.subTest(label=label):
                self.write("rules/alpha.md", text)
                result = run(self.root)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("rules/alpha.md", result.stderr)
                self.assertFalse((self.root / ".claude/rules/alpha.md").exists())


if __name__ == "__main__":
    unittest.main()
