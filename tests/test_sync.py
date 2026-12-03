from pathlib import Path
import os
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

    def test_manual_file_colliding_with_a_rule_is_refused(self):
        self.write(".claude/rules/alpha.md", "hand written\n")
        for args in ((), ("--check",)):
            with self.subTest(args=args):
                result = run(self.root, *args)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn(".claude/rules/alpha.md", result.stderr)
        self.assertEqual((self.root / ".claude/rules/alpha.md").read_text(), "hand written\n")
        self.assertFalse((self.root / ".agents/rules/alpha.md").exists())

    def test_marker_text_in_a_manual_body_does_not_make_it_generated(self):
        marker = MARKER.replace("alpha", "notes")
        for text in ("---\npaths:\n  - x\n---\n\nmine\n\n" + marker + "\n",
                     "no frontmatter\n" + marker + "\n"):
            with self.subTest(text=text[:20]):
                self.write(".claude/rules/notes.md", text)
                self.generate()
                self.assertEqual((self.root / ".claude/rules/notes.md").read_text(), text)
                self.assertEqual(self.check().returncode, 0)

    def test_symlinked_projection_directories_are_refused(self):
        outside_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(outside_tmp.cleanup)
        outside = Path(outside_tmp.name)
        for link in (".claude/rules", ".kiro"):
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

    def test_symlinked_projection_file_is_refused_even_with_equal_content(self):
        self.generate()
        outside_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(outside_tmp.cleanup)
        outside = Path(outside_tmp.name) / "alpha.md"
        rel = ".claude/rules/alpha.md"
        outside.write_text(EXPECTED[rel], encoding="utf-8")
        (self.root / rel).unlink()
        os.symlink(outside, self.root / rel)
        for args in (("--check",), ()):
            with self.subTest(args=args):
                result = run(self.root, *args)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn(rel, result.stderr)
                self.assertTrue((self.root / rel).is_symlink())
        self.assertEqual(outside.read_text(encoding="utf-8"), EXPECTED[rel])

    def test_unreadable_rules_directory_fails_without_deleting_projections(self):
        if os.geteuid() == 0:
            self.skipTest("root bypasses directory permission checks")
        self.generate()
        rules_dir = self.root / "rules"
        os.chmod(rules_dir, 0o000)
        try:
            for args in (("--check",), ()):
                with self.subTest(args=args):
                    result = run(self.root, *args)
                    self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
        finally:
            os.chmod(rules_dir, 0o755)
        for rel in EXPECTED:
            self.assertTrue((self.root / rel).exists(), rel)

    def test_missing_root_or_rules_directory_is_an_error(self):
        self.generate()
        (self.root / "rules/alpha.md").unlink()
        (self.root / "rules").rmdir()
        for args in ((), ("--check",)):
            with self.subTest(case="no rules dir", args=args):
                result = run(self.root, *args)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("rules", result.stderr)
        self.assertTrue((self.root / ".claude/rules/alpha.md").exists())
        self.write("rules", "not a directory\n")
        self.assertEqual(run(self.root).returncode, 2)
        result = run(self.root / "nope", "--check")
        self.assertEqual(result.returncode, 2)
        self.assertIn("nope", result.stderr)

    def test_empty_rules_directory_removes_stale_projections(self):
        self.generate()
        (self.root / "rules/alpha.md").unlink()
        self.generate()
        self.assertFalse((self.root / ".claude/rules/alpha.md").exists())
        self.assertEqual(self.check().returncode, 0)

    def test_unreadable_sources_are_reported_without_traceback(self):
        os.symlink(self.root / "missing.md", self.root / "rules/broken.md")
        (self.root / "rules/binary.md").write_bytes(b"---\n\xff\n---\n")
        result = run(self.root)
        self.assertEqual(result.returncode, 2)
        self.assertIn("rules/broken.md", result.stderr)
        self.assertIn("rules/binary.md", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_yaml_quoting_is_decoded(self):
        self.write("rules/alpha.md", "---\ndescription: \"Say \\\"hi\\\" \\\\ it's\"\n"
                   "globs:\n  - 'src/**'\n  - 'it''s/*.md'\n---\nbody\n")
        self.generate()
        claude = (self.root / ".claude/rules/alpha.md").read_text(encoding="utf-8")
        self.assertIn('  - "src/**"\n  - "it\'s/*.md"\n', claude)
        agents = (self.root / ".agents/rules/alpha.md").read_text(encoding="utf-8")
        self.assertIn('description: "Say \\"hi\\" \\\\ it\'s"\n', agents)

    def test_invalid_source_rules_are_rejected(self):
        cases = {
            "no globs": "---\ndescription: x\n---\nbody\n",
            "no description": '---\nglobs:\n  - "a/*"\n---\nbody\n',
            "unknown key": '---\ndescription: x\nname: y\nglobs:\n  - "a/*"\n---\nbody\n',
            "comma in glob": '---\ndescription: x\nglobs:\n  - "a/{b,c}"\n---\nbody\n',
            "no frontmatter": "body only\n",
            "unclosed double quote": '---\ndescription: "x\nglobs:\n  - "a/*"\n---\nbody\n',
            "unclosed single quote": "---\ndescription: x\nglobs:\n  - 'a/*\n---\nbody\n",
            "stray single quote": "---\ndescription: 'a'b'\nglobs:\n  - a\n---\nbody\n",
            "duplicate description": '---\ndescription: x\ndescription: y\nglobs:\n  - a\n---\nb\n',
            "duplicate globs": '---\ndescription: x\nglobs:\n  - a\nglobs:\n  - b\n---\nb\n',
            "lone surrogate escape": '---\ndescription: "\\uD800"\nglobs:\n  - a\n---\nb\n',
        }
        for label, text in cases.items():
            with self.subTest(label=label):
                self.write("rules/alpha.md", text)
                result = run(self.root)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("rules/alpha.md", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertFalse((self.root / ".claude/rules/alpha.md").exists())


if __name__ == "__main__":
    unittest.main()
