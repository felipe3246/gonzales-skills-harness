"""Tests for the deterministic multi-harness hooks (hooks/) and their installer.

Standard library only; runs on Python 3.9+. Every test works inside a private
temporary directory (temporary HOME, project root, git repositories and
TMPDIR) and never touches the real profile.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest


ROOT = Path(__file__).resolve().parents[1]
HOOKS = ROOT / "hooks"
SCRIPTS = HOOKS / "scripts"
VALIDATE_DRAWIO = ROOT / "skills/drawio/scripts/validate-drawio.sh"
CLIENTS = ("claude", "codex", "kiro", "antigravity")


class TempDirTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(os.path.realpath(tmp.name))

    def write(self, rel, text, base=None):
        path = (base or self.tmp) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path


class ValidateDrawioConcurrencyTest(TempDirTest):
    """validate-drawio.sh must keep each run's xmllint output private."""

    def make_slow_xmllint(self):
        shim_dir = self.tmp / "bin"
        shim_dir.mkdir()
        shim = shim_dir / "xmllint"
        # Reports which file it checked on stderr, then lingers so that
        # concurrent runs overlap while their stderr captures are open.
        shim.write_text(
            "#!/bin/sh\n"
            "for last; do :; done\n"
            "echo \"shim-error-for:$last\" >&2\n"
            "sleep 0.4\n"
            "exit 1\n",
            encoding="utf-8",
        )
        shim.chmod(0o755)
        return shim_dir

    def test_parallel_runs_do_not_share_temporary_files(self):
        shim_dir = self.make_slow_xmllint()
        private_tmp = self.tmp / "tmpdir"
        private_tmp.mkdir()
        env = dict(os.environ, PATH=f"{shim_dir}{os.pathsep}{os.environ['PATH']}",
                   TMPDIR=str(private_tmp))
        files = []
        for index in range(4):
            files.append(self.write(f"d{index}.drawio", "<mxfile/>\n"))
        procs = []
        for path in files:
            procs.append((path, subprocess.Popen(
                ["/bin/bash", str(VALIDATE_DRAWIO), str(path)], env=env,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)))
            time.sleep(0.05)
        for path, proc in procs:
            out, _ = proc.communicate(timeout=30)
            self.assertEqual(proc.returncode, 1, out)
            self.assertIn(f"shim-error-for:{path}", out)
            for other in files:
                if other != path:
                    self.assertNotIn(f"shim-error-for:{other}", out)
        self.assertEqual(list(private_tmp.iterdir()), [], "temporary files left behind")

    def test_script_has_no_fixed_tmp_paths(self):
        self.assertFalse("/tmp/_dio" in VALIDATE_DRAWIO.read_text(encoding="utf-8"))

    def test_real_example_still_passes(self):
        example = ROOT / "skills/drawio/references/examples/aws-3tier-web.drawio"
        result = subprocess.run(["/bin/bash", str(VALIDATE_DRAWIO), str(example)],
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS", result.stdout)


if __name__ == "__main__":
    unittest.main()
