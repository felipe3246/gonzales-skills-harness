"""Exercise the profile layout offline. Only Git, venv and pip are simulated."""
from contextlib import redirect_stdout
import io
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import install_ub_tools as tools


class UbToolsTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.home = Path(work.name).resolve() / "profile with 'quotes"
        self.home.mkdir()
        self.bin = self.home / ".local/bin"
        self.root = self.home / ".local/share/ub-mode"
        self.calls = []
        self.run_command = subprocess.run

    def simulate(self, args, **kwargs):
        folder = kwargs["cwd"]
        self.calls.append(args)
        if args[0] == "git":
            self.assertNotIn("GIT_DIR", kwargs["env"])
            if args[1] == "checkout":
                (folder / ".git").mkdir()
                (folder / ".git/HEAD").write_text(args[-1] + "\n")
        elif "venv" in args:
            # Record the arguments that reach the interpreter, including spaces.
            python = self.root / ".venv/bin/python"
            python.parent.mkdir(parents=True)
            python.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
            python.chmod(0o755)
        elif "pip" in args:
            self.assertIn("tree-sitter-language-pack==1.29.0", args)
            for name in tools.PINS:
                self.assertIn(self.root / name, args)
        else:
            return self.run_command(args, **kwargs)

    def install(self, dry_run=False):
        out = io.StringIO()
        with patch.dict(os.environ, GIT_DIR="foreign"), redirect_stdout(out), \
                patch.object(subprocess, "run", side_effect=self.simulate):
            tools.install(self.home, dry_run)
        return out.getvalue()

    def test_fresh_repeat_and_recreate_missing_command(self):
        self.install()
        fetches = [cmd[-2:] for cmd in self.calls if "fetch" in cmd]
        self.assertEqual(fetches, [[f"https://github.com/unclebob/{name}.git", pin]
                                   for name, pin in tools.PINS.items()])
        self.assertEqual(sum("pip" in cmd for cmd in self.calls), 1)
        for name in tools.PINS:
            result = self.run_command([self.bin / name, "one arg", "$HOME"], cwd=self.home,
                              text=True, capture_output=True, check=True)
            self.assertEqual(result.stdout.splitlines(), ["-I", "-m", name, "one arg", "$HOME"])
        times = {p: p.stat().st_mtime_ns for p in self.home.rglob("*")}
        self.calls.clear()
        self.assertIn("unchanged", self.install(dry_run=True))
        self.assertEqual(self.calls, [])
        self.install()
        self.assertEqual(times, {p: p.stat().st_mtime_ns for p in self.home.rglob("*")})
        self.assertTrue(all("--help" in cmd for cmd in self.calls))
        (self.bin / "dryer").unlink()
        self.assertIn("dryer: would create", self.install(dry_run=True))
        self.install()
        self.assertTrue(os.access(self.bin / "dryer", os.X_OK))
        self.assertTrue(all("--help" in cmd for cmd in self.calls))

    def test_existing_destinations_block_both_modes_before_download(self):
        self.bin.mkdir(parents=True)
        command = self.bin / "dryer"
        command.write_text("mine")
        for preview in (True, False):
            with self.assertRaisesRegex(tools.files.Refusal, "dryer"):
                self.install(preview)
            self.assertEqual(command.read_text(), "mine")
            self.assertFalse(self.root.exists())
        command.unlink()
        command.symlink_to(self.home / "missing")
        with self.assertRaisesRegex(tools.files.Refusal, "symlink"):
            self.install()
        command.unlink()
        self.root.mkdir(parents=True)
        with self.assertRaisesRegex(tools.files.Refusal, "manifest"):
            self.install()
        self.assertEqual(self.calls, [])

    def test_failed_bootstrap_cleans_new_tree_and_retry_works(self):
        with patch.object(tools, "verify", side_effect=OSError("broken tool")):
            with self.assertRaisesRegex(OSError, "broken tool"):
                self.install()
        self.assertFalse(self.root.exists())
        self.assertFalse(self.bin.exists())
        self.install()
        head = self.root / "mutator/.git/HEAD"
        head.write_text("changed")
        with self.assertRaisesRegex(tools.files.Refusal, "mutator"):
            self.install()
        self.assertEqual(head.read_text(), "changed")
        self.assertTrue((self.bin / "mutator").exists())
