"""User-scope subagent install (scripts/install_agents.py) in temporary profiles.

The command-line tests run the script the way setup.sh does. The concurrency
test uses install_hooks.BEFORE_PUBLISH, the seam both installers share.
"""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "install_agents.py"
AGENT_NAMES = ("adversarial-reviewer", "change-reviewer", "coding-worker",
               "interface-designer", "researcher", "verifier")
# client -> (committed project projection pattern, profile pattern)
LAYOUT = {
    "claude": (".claude/agents/{}.md", ".claude/agents/{}.md"),
    "codex": (".codex/agents/{}.toml", ".codex/agents/{}.toml"),
    "kiro": (".kiro/agents/{}.json", ".kiro/agents/{}.json"),
    "antigravity": (".agents/agents/{}.md", ".gemini/config/agents/{}.md"),
}
MARKER = ("Generated from agents/{}.md by scripts/sync_project_configs.py."
          " Edit the source and re-run the script.")


def stale_text(client, name):
    """A file carrying the generated marker for an agent that no longer exists."""
    marker = MARKER.format(name)
    if client == "codex":
        return f"# {marker}\nname = \"{name}\"\n"
    if client == "kiro":
        return json.dumps({"name": name, "prompt": f"<!-- {marker} -->\n\nold"}) + "\n"
    return f"---\n# {marker}\nname: \"{name}\"\n---\n\nold\n"


class InstallAgentsTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.home = Path(work.name).resolve() / "home"
        self.home.mkdir()

    def run_cli(self, *args, umask=0o022):
        env = {"PATH": os.defpath, "HOME": str(self.home), "LC_ALL": "C"}
        return subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), "--home", str(self.home),
                               *args], env=env, umask=umask, capture_output=True, text=True, timeout=60)

    def profile(self, client, name):
        return self.home / LAYOUT[client][1].format(name)

    def snapshot(self):
        return {p: (p.lstat().st_mtime_ns, p.lstat().st_mode, p.read_bytes() if p.is_file() else None)
                for p in self.home.rglob("*")}

    def test_installs_the_committed_projections_then_reruns_without_changes(self):
        result = self.run_cli("--client", "all")
        self.assertEqual(result.returncode, 0, result.stderr)
        for client, (project, _profile) in LAYOUT.items():
            for name in AGENT_NAMES:
                with self.subTest(client=client, agent=name):
                    path = self.profile(client, name)
                    self.assertEqual(path.read_bytes(), (ROOT / project.format(name)).read_bytes())
                    self.assertEqual(path.stat().st_mode & 0o777, 0o644)
        self.assertEqual(result.stdout.count(": create (subagent)"), len(LAYOUT) * len(AGENT_NAMES))
        before = self.snapshot()
        again = self.run_cli("--client", "all")
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual(again.stdout.count(": unchanged (subagent)"), len(LAYOUT) * len(AGENT_NAMES))
        self.assertEqual(self.snapshot(), before)

    def test_dry_run_reports_decisions_and_writes_nothing(self):
        self.run_cli("--client", "claude")
        edited = self.profile("claude", "verifier")
        edited.write_text(edited.read_text() + "local edit\n")
        before = self.snapshot()
        result = self.run_cli("--client", "claude", "--client", "kiro", "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("~/.claude/agents/verifier.md: would update (subagent)", result.stdout)
        self.assertIn("~/.claude/agents/researcher.md: unchanged (subagent)", result.stdout)
        self.assertIn("~/.kiro/agents/researcher.json: would create (subagent)", result.stdout)
        self.assertNotIn("local edit", result.stdout)
        self.assertEqual(self.snapshot(), before)

    def test_managed_update_keeps_mode_and_third_party_agents(self):
        self.run_cli("--client", "codex")
        mine = self.profile("codex", "verifier")
        mine.write_text(mine.read_text() + "# drift\n")
        mine.chmod(0o600)
        other = self.home / ".codex/agents/team/reviewer.toml"
        other.parent.mkdir()
        other.write_text('name = "reviewer"\n')
        result = self.run_cli("--client", "codex")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(mine.read_bytes(), (ROOT / ".codex/agents/verifier.toml").read_bytes())
        self.assertEqual(mine.stat().st_mode & 0o777, 0o600)
        self.assertEqual(other.read_text(), 'name = "reviewer"\n')

    def test_new_agent_files_honor_private_umask(self):
        result = self.run_cli("--client", "codex", umask=0o077)
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in AGENT_NAMES:
            self.assertEqual(self.profile("codex", name).stat().st_mode & 0o777, 0o600)

    def test_stale_managed_agents_are_removed_and_foreign_ones_kept(self):
        for client in LAYOUT:
            stale = self.profile(client, "retired")
            stale.parent.mkdir(parents=True, exist_ok=True)
            stale.write_text(stale_text(client, "retired"))
        foreign = self.home / ".claude/agents/mine.md"
        foreign.write_text("---\nname: mine\n---\n\nbody\n")
        result = self.run_cli("--client", "all")
        self.assertEqual(result.returncode, 0, result.stderr)
        for client in LAYOUT:
            self.assertFalse(self.profile(client, "retired").exists(), client)
        self.assertIn("~/.claude/agents/retired.md: remove (stale subagent)", result.stdout)
        self.assertEqual(foreign.read_text(), "---\nname: mine\n---\n\nbody\n")

    def test_foreign_file_at_a_generated_path_refuses_that_run(self):
        mine = self.profile("kiro", "researcher")
        mine.parent.mkdir(parents=True)
        mine.write_text('{"name": "researcher", "prompt": "my own"}\n')
        before = self.snapshot()
        result = self.run_cli("--client", "kiro")
        self.assertEqual(result.returncode, 2)
        self.assertIn("~/.kiro/agents/researcher.json exists and was not installed by setup", result.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_foreign_file_declaring_a_generated_name_is_a_collision(self):
        cases = {
            "claude": (".claude/agents/nested/x.md", "---\nname: verifier\n---\nbody\n"),
            "codex": (".codex/agents/deep/x.toml", 'name = "verifier"\n'),
            "kiro": (".kiro/agents/x.json", '{"name": "verifier"}\n'),
            "antigravity": (".gemini/config/agents/verifier/agent.md", "---\ndescription: x\n---\n"),
        }
        for client, (rel, text) in cases.items():
            with self.subTest(client=client):
                path = self.home / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
                result = self.run_cli("--client", client)
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertIn("declares agent 'verifier'", result.stderr)
                self.assertFalse(self.profile(client, "researcher").exists())

    def test_reviewer_collision_preserves_all_profiles_and_allows_retry(self):
        original_home = self.home
        try:
            for name in ("change-reviewer", "adversarial-reviewer"):
                with self.subTest(agent=name), tempfile.TemporaryDirectory() as work:
                    self.home = Path(work).resolve() / "home"
                    self.home.mkdir()
                    foreign = self.home / ".kiro/agents/team.json"
                    foreign.parent.mkdir(parents=True)
                    contents = f'{{"name":"{name}","prompt":"local"}}\n'
                    foreign.write_text(contents, encoding="utf-8")
                    before = self.snapshot()

                    refused = self.run_cli("--client", "all")
                    self.assertEqual(refused.returncode, 2, refused.stderr)
                    self.assertIn(f"declares agent '{name}'", refused.stderr)
                    self.assertEqual(self.snapshot(), before)

                    saved = self.home / "team.json"
                    foreign.rename(saved)
                    installed = self.run_cli("--client", "all")
                    self.assertEqual(installed.returncode, 0, installed.stderr)
                    self.assertEqual(saved.read_text(encoding="utf-8"), contents)
                    self.assertEqual(installed.stdout.count(": create (subagent)"),
                                     len(LAYOUT) * len(AGENT_NAMES))
                    for client, (project, _) in LAYOUT.items():
                        with self.subTest(client=client):
                            expected = (ROOT / project.format(name)).read_bytes()
                            self.assertEqual(self.profile(client, name).read_bytes(), expected)
                    complete = self.snapshot()
                    again = self.run_cli("--client", "all")
                    self.assertEqual(again.returncode, 0, again.stderr)
                    self.assertEqual(self.snapshot(), complete)
        finally:
            self.home = original_home

    def test_unsafe_destinations_are_refused(self):
        self.run_cli("--client", "claude")
        target = self.profile("claude", "researcher")
        twin = self.home / "twin.md"
        os.link(target, twin)
        result = self.run_cli("--client", "claude")
        self.assertEqual(result.returncode, 2)
        self.assertIn("hard links", result.stderr)
        twin.unlink()

        elsewhere = self.home / "dotfiles-agents"
        elsewhere.mkdir()
        (self.home / ".codex").mkdir()
        (self.home / ".codex/agents").symlink_to(elsewhere)
        result = self.run_cli("--client", "codex")
        self.assertEqual(result.returncode, 2)
        self.assertIn("is a symlink", result.stderr)
        self.assertEqual(list(elsewhere.iterdir()), [])

        (self.home / ".kiro").write_text("not a folder")
        result = self.run_cli("--client", "kiro")
        self.assertEqual(result.returncode, 2)
        self.assertIn("is not a directory", result.stderr)

    def test_hard_linked_third_party_agent_with_its_own_name_does_not_block(self):
        theirs = self.home / ".claude/agents/team-reviewer.md"
        theirs.parent.mkdir(parents=True)
        theirs.write_text("---\nname: team-reviewer\n---\n\nbody\n")
        twin = self.home / "dotfiles-team-reviewer.md"
        os.link(theirs, twin)
        result = self.run_cli("--client", "claude")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.profile("claude", "verifier").is_file())
        self.assertEqual(theirs.read_text(), "---\nname: team-reviewer\n---\n\nbody\n")
        self.assertEqual(theirs.stat().st_nlink, 2)
        self.assertNotIn("team-reviewer", result.stdout)

        # A marked orphan with a second link is ambiguous and still refused.
        orphan = self.home / ".claude/agents/retired.md"
        orphan.write_text(stale_text("claude", "retired"))
        os.link(orphan, self.home / "retired-copy.md")
        before = self.snapshot()
        result = self.run_cli("--client", "claude")
        self.assertEqual(result.returncode, 2)
        self.assertIn("retired.md has 2 hard links", result.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_unwritable_agent_folder_is_refused_in_dry_run_and_real_run(self):
        locked = self.home / ".gemini"
        locked.mkdir()
        locked.chmod(0o555)
        self.addCleanup(locked.chmod, 0o755)
        if os.access(locked, os.W_OK):
            self.skipTest("process privileges bypass folder permissions")
        for extra in (("--dry-run",), ()):
            with self.subTest(extra=extra):
                result = self.run_cli("--client", "antigravity", *extra)
                self.assertEqual(result.returncode, 2)
                self.assertIn(f"{locked} is not writable and searchable; cannot create", result.stderr)
                self.assertEqual(list(locked.iterdir()), [])

    def test_sigterm_while_publishing_removes_the_temp_and_rolls_back(self):
        runner = self.home.parent / "runner.py"
        runner.write_text(
            "import os, signal, sys\n"
            f"sys.path.insert(0, {str(ROOT / 'scripts')!r})\n"
            "import install_agents, install_hooks\n"
            "def stop(path):\n"
            "    if path.name == 'researcher.md':\n"
            "        assert [p for p in os.listdir(path.parent) if p.startswith('.researcher.md.')]\n"
            "        os.kill(os.getpid(), signal.SIGTERM)\n"
            "install_hooks.BEFORE_PUBLISH = stop\n"
            "sys.exit(install_agents.main(sys.argv[1:]))\n")
        result = subprocess.run([sys.executable, "-B", str(runner), "--client", "claude",
                                 "--home", str(self.home)], capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 143, result.stderr)
        self.assertIn("interrupted by signal 15 (earlier changes rolled back)", result.stderr)
        self.assertEqual(sorted(p.name for p in self.home.rglob("*")), [])
        again = self.run_cli("--client", "claude")
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual(sorted(p.name for p in (self.home / ".claude/agents").iterdir()),
                         [f"{name}.md" for name in AGENT_NAMES])

    def test_a_target_changed_during_the_run_rolls_back_this_run(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        self.addCleanup(sys.path.remove, str(ROOT / "scripts"))
        import install_agents
        import install_hooks
        self.run_cli("--client", "antigravity")
        drifted = self.profile("antigravity", "coding-worker")
        drifted.write_text(drifted.read_text() + "drift\n")
        drifted_bytes = drifted.read_bytes()
        late = self.profile("antigravity", "verifier")

        def edit_late(path):
            if path == late:
                late.write_text(late.read_text() + "concurrent edit\n")

        install_hooks.BEFORE_PUBLISH = edit_late
        self.addCleanup(setattr, install_hooks, "BEFORE_PUBLISH", None)
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(io.StringIO()):
            status = install_agents.main(["--client", "antigravity", "--home", str(self.home)])
        self.assertEqual(status, 2)
        self.assertIn("changed while the installer was running", stderr.getvalue())
        self.assertIn("earlier changes rolled back", stderr.getvalue())
        self.assertEqual(drifted.read_bytes(), drifted_bytes)
        self.assertTrue(late.read_text().endswith("concurrent edit\n"))


if __name__ == "__main__":
    unittest.main()
