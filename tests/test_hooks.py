"""Tests for the deterministic multi-harness hooks (hooks/) and their installer.

Standard library only; runs on Python 3.9+. Every test works inside a private
temporary directory (temporary HOME, project root, git repositories and
TMPDIR) and never touches the real profile.
"""
import errno
import hashlib
import json
import os
import re
import stat
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
import io
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hooks"))
import install_hooks  # noqa: E402
from scripts import guard_git_policy  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hooks" / "lib"))
import hook_io  # noqa: E402


ROOT = Path(__file__).resolve().parents[1]
HOOKS = ROOT / "hooks"
SCRIPTS = HOOKS / "scripts"
VALIDATE_DRAWIO = ROOT / "skills/drawio/scripts/validate-drawio.sh"
CLIENTS = ("claude", "codex", "kiro", "antigravity")
TEST_TEMP_ROOTS = set()
NEAR_MISS_TEMP_NAMES = (
    "scratch-notes.txt~",
    "scratch-",
    "scratch-é",
    "scratch-x.warned-" + "0" * 32 + "~",
    "session-20260101T000000Z.json",
    "precompact/session-20260101T000000Z.json.bak",
    "precompact/s-2026011T000000Z.json",
    "precompact/.snapshot.a-b.tmp",
    "precompact/.snapshot.x.tmp~",
    "precompact/scratch-x",
    "precompact/session-２０２６０１０１T００００００Z.json",
    "precompact/é-20260101T000000Z.json",
    "precompact/s-20260101T000000Zxjson",
    "precompact/s-20260101t000000z.json",
    "precompact/20260101T000000Z.json",
    "precompact/.snapshot.é.tmp",
    "precompact/.snapshotXaXtmp",
)


def git(cwd, *args):
    env = dict(os.environ, GIT_AUTHOR_NAME="T", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="T", GIT_COMMITTER_EMAIL="t@example.com",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    return subprocess.run(["git", "-C", str(cwd)] + list(args), check=True,
                          capture_output=True, text=True, env=env).stdout.strip()


def shell_payload(client, command, cwd):
    if client == "antigravity":
        return {"hookEventName": "PreToolUse", "conversationId": "c1", "cwd": str(cwd),
                "toolCall": {"id": "t1", "name": "run_command",
                             "args": {"CommandLine": command, "Cwd": str(cwd)}}}
    tool = {"claude": "Bash", "codex": "Bash", "kiro": "execute_bash"}[client]
    return {"hook_event_name": "PreToolUse", "session_id": "s1", "cwd": str(cwd),
            "tool_name": tool, "tool_input": {"command": command}}


def write_payload(client, paths, cwd):
    if client == "antigravity":
        return {"hookEventName": "PostToolUse", "conversationId": "c1", "cwd": str(cwd),
                "toolCall": {"name": "write_file", "args": {"Path": str(paths[0]), "Content": "x"}}}
    if client == "codex":
        body = "".join(f"*** Update File: {p}\n@@\n-a\n+b\n" for p in paths)
        return {"hook_event_name": "PostToolUse", "session_id": "s1", "cwd": str(cwd),
                "tool_name": "apply_patch",
                "tool_input": {"command": f"*** Begin Patch\n{body}*** End Patch\n"}}
    tool = {"claude": "Write", "kiro": "fs_write"}[client]
    key = "path" if client == "kiro" else "file_path"
    return {"hook_event_name": "PostToolUse", "session_id": "s1", "cwd": str(cwd),
            "tool_name": tool, "tool_input": {key: str(paths[0]), "content": "x"}}


def pinned_tmpdir(env, root):
    path = Path(env.get("TMPDIR", ""))
    return (path.is_absolute() and path.resolve().is_relative_to(root)
            and path.is_dir() and os.access(path, os.W_OK | os.X_OK))


def run_hook(script, client, payload, env=None, args=(), command=None):
    if script in ("check_scratch_cleanup.py", "precompact_snapshot.py"):
        root = next((root for root in TEST_TEMP_ROOTS if pinned_tmpdir(env or {}, root)), None)
        if root is None:
            raise AssertionError(f"{script} requires TMPDIR inside a test folder")
        env = dict(env, HOME=str(root))
    argv = command or [sys.executable, "-B", str(SCRIPTS / script), "--client", client]
    return subprocess.run(list(argv) + list(args), input=json.dumps(payload), capture_output=True,
                          text=True, env=env or dict(os.environ), timeout=60)


def run_hook_with_prune_failure(script, client, event, payload, env, prune, *, exit_code=None):
    failure = f"os._exit({exit_code})" if exit_code is not None else "raise RuntimeError('test pruning failure')"
    wrapper = (
        "import os, sys\n"
        f"sys.path.insert(0, {str(HOOKS)!r})\n"
        f"from scripts import {Path(script).stem} as hook\n"
        "called = []\n"
        "def fail(*args, **kwargs):\n"
        "    called.append(True)\n"
        f"    {failure}\n"
        f"hook.hook_io.{prune} = fail\n"
        f"code = hook.hook_io.run(hook.handle, {event!r}, 'Test pruning failure')\n"
        "assert called\n"
        "sys.exit(code)\n"
    )
    return run_hook(script, client, payload, env,
                    command=[sys.executable, "-B", "-c", wrapper, "--client", client])


def decision_of(client, result):
    """Map a PreToolUse result to allow / ask / deny using the client's contract."""
    if client == "claude":
        if result.returncode == 2:
            return "deny"
        if not result.stdout.strip():
            return "allow"
        out = json.loads(result.stdout)["hookSpecificOutput"]
        assert out["hookEventName"] == "PreToolUse"
        assert out["permissionDecisionReason"]
        return out["permissionDecision"]
    if client == "antigravity":
        out = json.loads(result.stdout)
        return out["decision"]
    if result.returncode == 2:
        assert result.stderr.strip(), "deny needs a reason on stderr"
        return "deny"
    assert result.returncode == 0, result.stderr
    return "allow"


class TempDirTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(os.path.realpath(tmp.name))
        TEST_TEMP_ROOTS.add(self.tmp)
        self.addCleanup(TEST_TEMP_ROOTS.remove, self.tmp)
        self.tmp_base = self.tmp / "tmp"
        self.tmp_base.mkdir()
        self.addCleanup(setattr, tempfile, "tempdir", tempfile.tempdir)
        tempfile.tempdir = str(self.tmp_base)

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


class GuardGitPolicyAttributionTest(TempDirTest):
    def decide(self, client, command, home=None):
        env = dict(os.environ, HOME=str(home or self.tmp / "home"))
        result = run_hook("guard_git_policy.py", client, shell_payload(client, command, self.tmp), env)
        return decision_of(client, result)

    def test_human_coauthor_is_allowed_everywhere(self):
        command = 'git commit -m "Fix" -m "Co-Authored-By: Maria Silva <maria@example.com>"'
        for client in CLIENTS:
            with self.subTest(client=client):
                self.assertEqual(self.decide(client, command), "allow")

    def test_human_coauthor_who_shares_a_product_name_is_allowed(self):
        for identity in ("Claude Silva <claude.silva@example.com>",
                         "Claude Dupont <claude@example.fr>",
                         "Devin Smith <devin.smith@example.org>",
                         "Kiro Tanaka <kiro@users.noreply.github.com>",
                         "Gemini Rossi <gemini@example.it>"):
            with self.subTest(identity=identity):
                command = f'git commit -m "Fix\n\nCo-Authored-By: {identity}"'
                self.assertEqual(self.decide("claude", command), "allow")

    def test_ai_coauthor_inline_is_denied_everywhere(self):
        command = 'git commit -m "Fix" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"'
        for client in CLIENTS:
            with self.subTest(client=client):
                self.assertEqual(self.decide(client, command), "deny")

    def test_ai_coauthor_variants_are_denied(self):
        for trailer in ("Co-authored-by: Codex <codex@openai.com>",
                        "Co-Authored-By: Claude <noreply@anthropic.com>",
                        "CO-AUTHORED-BY: Antigravity Agent <agent@example.com>",
                        "Co-Authored-By: Kiro <kiro@example.com>",
                        "Co-Authored-By: Cursor Agent <cursoragent@cursor.com>",
                        "Co-Authored-By: Claude"):
            with self.subTest(trailer=trailer):
                self.assertEqual(self.decide("codex", f'git commit -m "x\n\n{trailer}"'), "deny")

    def test_ai_coauthor_in_heredoc_is_denied(self):
        command = ("git commit -m \"$(cat <<'EOF'\nAdd thing\n\n"
                   "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nEOF\n)\"")
        self.assertEqual(self.decide("claude", command), "deny")
        plain = "git commit -F - <<'EOF'\nAdd thing\n\nCo-Authored-By: OpenAI Codex <x@y.z>\nEOF"
        self.assertEqual(self.decide("kiro", plain), "deny")

    def test_ai_coauthor_in_message_file_is_denied(self):
        self.write("msg.txt", "Add thing\n\nCo-Authored-By: Claude Code <noreply@anthropic.com>\n")
        self.write("human.txt", "Add thing\n\nCo-Authored-By: Ana <ana@example.com>\n")
        for command, expected in (("git commit -F msg.txt", "deny"),
                                  ("git commit --file=msg.txt", "deny"),
                                  ("git commit --file msg.txt", "deny"),
                                  ("git commit -F human.txt", "allow")):
            with self.subTest(command=command):
                self.assertEqual(self.decide("antigravity", command), expected)

    def test_gh_pr_create_generated_with_line_is_denied(self):
        body = "Summary\n\n\U0001f916 Generated with [Claude Code](https://claude.com/claude-code)"
        self.assertEqual(self.decide("claude", f'gh pr create --title t --body "{body}"'), "deny")
        self.write("body.md", body + "\n")
        self.assertEqual(self.decide("codex", "gh pr create -t t --body-file body.md"), "deny")
        self.assertEqual(self.decide("codex", 'gh pr create -t t --body "Plain body"'), "allow")

    def test_unrelated_commands_mentioning_claude_are_allowed(self):
        self.assertEqual(self.decide("claude", 'echo "Co-Authored-By: Claude" > notes.txt'), "allow")

    def test_human_coauthor_with_vendor_domain_is_allowed(self):
        for trailer, expected in (("Maria Silva <maria@anthropic.com>", "allow"),
                                  ("Joao Lima <joao.lima@openai.com>", "allow"),
                                  ("Dev Bot <claude@anthropic.com>", "deny"),
                                  ("Someone <noreply@anthropic.com>", "deny"),
                                  ("Helper <codex@openai.com>", "deny"),
                                  ("Copilot <123+Copilot@users.noreply.github.com>", "deny")):
            with self.subTest(trailer=trailer):
                command = f'git commit -m "Fix" -m "Co-Authored-By: {trailer}"'
                self.assertEqual(self.decide("claude", command), expected)

    def test_privacy_noreply_and_prose_are_not_attribution(self):
        for message, expected in (
                ("Fix\n\nCo-Authored-By: Jane Doe <noreply@example.org>", "allow"),
                ("Fix\n\nCo-Authored-By: Maria <12345+maria@users.noreply.github.com>", "allow"),
                ("Explain docs generated with Claude Code templates", "allow"),
                ("Note: output was generated by Codex in a previous experiment", "allow"),
                ("Fix\n\nGenerated with Claude Code", "deny"),
                ("Fix\n\n\U0001f916 Generated with [Claude Code](https://claude.com/claude-code)", "deny"),
                ("Fix\n\nCo-Authored-By: Someone <noreply@anthropic.com>", "deny"),
                ("Fix\n\nCo-Authored-By: Claude <noreply@anthropic.com>", "deny")):
            with self.subTest(message=message):
                self.write("m.txt", message + "\n")
                self.assertEqual(self.decide("claude", "git commit -F m.txt"), expected)

    def test_text_outside_the_message_is_not_inspected(self):
        for command in ('git commit -m "fix" && echo "Co-Authored-By: Claude <noreply@anthropic.com>" >> notes',
                        'git log --grep "Generated with Claude Code"; git commit -m "ok"',
                        "cat > notes.md <<'EOF'\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n"
                        "git commit -m ok",
                        "python3 - <<'EOF'\nprint('git commit -m \"x\" -m \"Co-Authored-By: Claude\"')\nEOF",
                        'gh pr list --search "Generated with Claude Code" && gh pr create -t t -b body'):
            with self.subTest(command=command):
                self.assertEqual(self.decide("codex", command), "allow")

    def test_trailer_option_short_clusters_and_title_are_inspected(self):
        for command in ('git commit --trailer "Co-authored-by: Claude <noreply@anthropic.com>" -m x',
                        'git commit -am "x\n\nCo-Authored-By: Claude"',
                        'git commit --message="x\n\nCo-Authored-By: Codex <codex@openai.com>"',
                        'gh pr create --title "Generated with Claude Code" --body ok'):
            with self.subTest(command=command):
                self.assertEqual(self.decide("kiro", command), "deny")


class GuardGitPolicyPushTest(TempDirTest):
    def setUp(self):
        super().setUp()
        self.remote = self.tmp / "remote.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "trunk", str(self.remote)], check=True)
        self.repo = self.tmp / "repo"
        subprocess.run(["git", "init", "-q", "-b", "trunk", str(self.repo)], check=True)
        self.write("f.txt", "x\n", self.repo)
        git(self.repo, "add", "f.txt")
        git(self.repo, "commit", "-q", "-m", "init")
        git(self.repo, "remote", "add", "origin", str(self.remote))
        git(self.repo, "push", "-q", "-u", "origin", "trunk")
        git(self.repo, "remote", "set-head", "origin", "trunk")
        git(self.repo, "checkout", "-q", "-b", "feature")
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        self.git_log = self.tmp / "git-calls.log"
        shim = self.bin / "git"
        shim.write_text(f'#!/bin/sh\necho "$*" >> "{self.git_log}"\nexec "{shutil.which("git")}" "$@"\n')
        shim.chmod(0o755)

    def guard_result(self, client, command, deadline=None, stdin=None, setup=""):
        env = dict(os.environ, HOME=str(self.tmp / "home"), ALLOW_DEFAULT_BRANCH_PUSH="1",
                   PATH=f"{self.bin}{os.pathsep}{os.environ['PATH']}")
        argv = [sys.executable, "-B", str(SCRIPTS / "guard_git_policy.py")]
        if deadline is not None:
            argv[2:] = ["-c", f"import sys; sys.path.insert(0, {str(HOOKS)!r})\n"
                              "from scripts import guard_git_policy as hook\n"
                              f"sys.argv[0] = 'guard_git_policy.py'; hook.DEADLINE_SECONDS = {deadline}\n"
                              f"{setup}sys.exit(hook.main())\n"]
        source = ({"stdin": stdin} if stdin is not None
                  else {"input": json.dumps(shell_payload(client, command, self.repo))})
        return subprocess.run(argv + ["--client", client], capture_output=True, text=True, env=env, timeout=60, **source)

    def decide(self, client, command):
        return decision_of(client, self.guard_result(client, command))

    def stub_git(self, body):
        (self.bin / "git").write_text(f'#!/bin/sh\n{body}\nexec "{shutil.which("git")}" "$@"\n')

    def assert_deadline_denial(self, client, command, **kwargs):
        started = time.monotonic()
        result = self.guard_result(client, command, deadline=1, **kwargs)
        self.assertLess(time.monotonic() - started, 10)
        self.assertEqual(decision_of(client, result), "deny", result.stderr)
        self.assertEqual(reason_of(client, result),
                         GUARD_FAILURE.format("guard_git_policy", "the time limit of 1 seconds was reached"))

    def test_push_to_detected_default_branch_asks_or_denies(self):
        expected = {"claude": "ask", "antigravity": "force_ask", "codex": "deny", "kiro": "deny"}
        for command in ("git push origin HEAD:trunk", "git push origin trunk",
                        "git push origin refs/heads/trunk", "git push --force origin feature:trunk",
                        "git -C . push origin +HEAD:refs/heads/trunk", "git push --all origin",
                        "cd . && git push origin trunk", "bash -c 'git push origin trunk'"):
            for client in CLIENTS:
                with self.subTest(command=command, client=client):
                    self.assertEqual(self.decide(client, command), expected[client])

    def test_push_without_refspec_uses_upstream_or_current_branch(self):
        git(self.repo, "checkout", "-q", "trunk")
        self.assertEqual(self.decide("claude", "git push"), "ask")
        git(self.repo, "checkout", "-q", "feature")
        self.assertEqual(self.decide("claude", "git push"), "allow")
        git(self.repo, "branch", "-q", "--set-upstream-to=origin/trunk")
        self.assertEqual(self.decide("kiro", "git push"), "deny")

    def test_push_to_feature_branch_is_allowed(self):
        for command in ("git push origin feature", "git push -u origin HEAD",
                        "git push origin HEAD:refs/heads/feature", "git push origin main"):
            for client in CLIENTS:
                with self.subTest(command=command, client=client):
                    self.assertEqual(self.decide(client, command), "allow")

    def assert_fail_safe(self, command):
        self.assertEqual(self.decide("claude", command), "ask")
        self.assertEqual(self.decide("codex", command), "deny")

    def test_unknown_default_branch_fails_safe_without_network(self):
        git(self.repo, "remote", "set-head", "origin", "--delete")
        git(self.repo, "remote", "set-url", "origin", "https://example.invalid/repo.git")
        self.assert_fail_safe("git push origin feature")
        self.assert_fail_safe(f"git push {self.remote} feature")
        calls = self.git_log.read_text()
        for network in ("ls-remote", "fetch", "remote show", "remote update"):
            self.assertNotIn(network, calls)

    def test_command_line_config_overrides_are_respected(self):
        git(self.repo, "branch", "-q", "--set-upstream-to=origin/trunk")
        self.assertEqual(self.decide("claude", "git -c push.default=current push"), "allow")
        self.assertEqual(self.decide("claude", "git -c push.default=upstream push"), "ask")
        self.assertEqual(self.decide("codex",
                                     "git -c remote.origin.push=HEAD:refs/heads/trunk push origin"), "deny")

    def test_push_default_modes(self):
        git(self.repo, "branch", "-q", "--set-upstream-to=origin/trunk")
        for mode, expected in (("nothing", "allow"), ("current", "allow"), ("upstream", "ask"),
                               ("simple", "ask"), ("matching", "ask"), ("bogus", "ask")):
            with self.subTest(mode=mode):
                git(self.repo, "config", "push.default", mode)
                self.assertEqual(self.decide("claude", "git push"), expected)

    def test_configured_push_refspec_and_push_remote(self):
        prod = self.tmp / "prod.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "trunk", str(prod)], check=True)
        git(self.repo, "remote", "add", "prod", str(prod))
        git(self.repo, "push", "-q", "prod", "trunk")
        git(self.repo, "remote", "set-head", "prod", "trunk")
        git(self.repo, "config", "remote.prod.push", "HEAD:refs/heads/trunk")
        self.assertEqual(self.decide("claude", "git push"), "allow", "origin has no push refspec")
        git(self.repo, "config", "branch.feature.pushRemote", "prod")
        self.assertEqual(self.decide("claude", "git push"), "ask")
        git(self.repo, "config", "--unset", "branch.feature.pushRemote")
        git(self.repo, "config", "remote.pushDefault", "prod")
        self.assertEqual(self.decide("codex", "git push"), "deny")
        self.assertEqual(self.decide("codex", "git push prod"), "deny")
        git(self.repo, "config", "remote.origin.push", "refs/heads/feature:refs/heads/trunk")
        self.assertEqual(self.decide("codex", "git push origin"), "deny")

    def test_matching_and_wildcard_refspecs_fail_safe(self):
        for command in ("git push origin :", "git push origin +:",
                        "git push origin 'refs/heads/*:refs/heads/*'"):
            with self.subTest(command=command):
                self.assert_fail_safe(command)

    def test_detached_head_without_refspec_fails_safe(self):
        git(self.repo, "checkout", "-q", "--detach")
        self.assert_fail_safe("git push")
        self.assert_fail_safe("git push origin HEAD")

    def test_tags_only_push_is_allowed(self):
        self.assertEqual(self.decide("codex", "git push --tags"), "allow")
        self.assertEqual(self.decide("codex", "git push origin v1.0"), "allow")

    def test_heredoc_text_mentioning_push_is_not_a_push(self):
        command = "git commit -F - <<'EOF'\nDocument git push origin trunk\nEOF"
        self.assertEqual(self.decide("claude", command), "allow")

    def test_environment_variable_does_not_authorize(self):
        command = "ALLOW_DEFAULT_BRANCH_PUSH=1 git push origin trunk"
        self.assertEqual(self.decide("codex", command), "deny")

    def test_deadline_ends_a_sleeping_git_in_a_denial(self):
        pid = self.tmp / "git.pid"
        self.stub_git(f'echo $$ > "{pid}"; exec sleep 30')
        for client in CLIENTS:
            with self.subTest(client=client):
                self.assert_deadline_denial(client, "git push origin feature")
                self.assertRaises(ProcessLookupError, os.kill, int(pid.read_text()), 0)

    def test_deadline_ends_a_blocked_read_in_a_denial(self):
        os.mkfifo(self.repo / "message")
        read_end, write_end = os.pipe()
        self.addCleanup(os.close, read_end)
        self.addCleanup(os.close, write_end)
        finalizer = ("import time\nclass Slow(object):\n    def __del__(self):\n        time.sleep(1.5)\n"
                     "inspect = hook.check_attribution\n"
                     "hook.check_attribution = lambda commands: [Slow() and None, inspect(commands)][1]\n")
        for client in CLIENTS:
            with self.subTest(case="named pipe message file", client=client):
                self.assert_deadline_denial(client, "git commit -F message")
        for case, kwargs in (("standard input left open", {"stdin": read_end}),
                             ("alarm inside a finalizer", {"setup": finalizer})):
            with self.subTest(case=case):
                self.assert_deadline_denial("claude", "git commit -F message", **kwargs)

    def test_deadline_covers_queries_that_each_finish_in_time(self):
        self.stub_git("sleep 0.4")
        self.assert_deadline_denial("claude", "git push")

    def test_failed_query_fails_safe(self):
        git(self.repo, "config", "remote.origin.push", "refs/heads/feature:refs/heads/trunk")
        expected = {"claude": "ask", "antigravity": "force_ask", "codex": "deny", "kiro": "deny"}
        for failing, command in (("remote.origin.push", "git push origin"),
                                 ("refs/remotes/origin/HEAD", "git push origin trunk")):
            self.stub_git(f'case "$*" in *{failing}*) exit 3;; esac')
            for client in CLIENTS:
                with self.subTest(failing=failing, client=client):
                    result = self.guard_result(client, command)
                    self.assertEqual(decision_of(client, result), expected[client])
                    self.assertIn("the destination of this git push cannot be determined (a local git query "
                                  "failed)", reason_of(client, result))

    def test_query_limit_and_undetermined_statuses(self):
        registered = {spec[0]: spec[-1] for spec in install_hooks.HOOKS}["guard_git_policy"]
        self.assertEqual((guard_git_policy.DEADLINE_SECONDS, registered, hook_io.time_left()), (20, 30, float("inf")))
        call = guard_git_policy.GitCall(str(self.repo), [], "push", [])
        done = lambda status: subprocess.CompletedProcess([], status, "value\n", "")
        query = lambda: guard_git_policy.git(call, "config", "--get", "k")
        with mock.patch.object(guard_git_policy.subprocess, "run") as run:
            for left, limit in ((float("inf"), 20.5), (3.5, 4.0)):
                with mock.patch.object(hook_io, "time_left", return_value=left):
                    run.side_effect = [done(0)]
                    self.assertEqual((query(), run.call_args.kwargs["timeout"]), ("value", limit))
            with mock.patch.object(hook_io, "time_left", return_value=-1):
                run.side_effect = [done(1), subprocess.TimeoutExpired("git", 1)]
                self.assertEqual(query(), "")
                self.assertEqual(run.call_args.kwargs["timeout"], 0.55)
                self.assertRaises(hook_io.DeadlineExpired, query)
            for outcome in (done(128), done(3), OSError(), subprocess.TimeoutExpired("git", 1)):
                run.side_effect = [outcome]
                with self.subTest(outcome=outcome):
                    self.assertRaises(guard_git_policy.Undetermined, query)


THIRD_PARTY = {"type": "command", "command": "/opt/thirdparty/secret-token-check.sh", "timeout": 5}
CONFIG = {"claude": ".claude/settings.json", "codex": ".codex/hooks.json",
          "kiro": ".kiro/hooks/gonzales-harness-profile.json",
          "antigravity": ".gemini/config/hooks.json"}


def tree_state(root):
    """Snapshot (relative path -> (kind, bytes/target, mtime_ns)) of a folder."""
    state = {}
    for dirpath, dirnames, filenames in os.walk(root):
        for name in dirnames + filenames:
            path = Path(dirpath) / name
            st = os.lstat(path)
            if os.path.islink(path):
                state[str(path.relative_to(root))] = ("link", os.readlink(path), st.st_mtime_ns)
            elif path.is_file():
                state[str(path.relative_to(root))] = ("file", path.read_bytes(), st.st_mtime_ns)
            else:
                state[str(path.relative_to(root))] = ("dir", None, None)
    return state


def age_file(path, days, *, follow_symlinks=True):
    when = time.time() - days * 86400
    os.utime(path, (when, when), follow_symlinks=follow_symlinks)
    return path


def foreign_owner(st):
    fields = list(st)
    fields[4] = st.st_uid + 1
    return os.stat_result(fields)


class PushContextTest(TempDirTest):
    """Two local repositories whose remotes have different default branches."""

    def make_repo(self, name, default):
        remote = self.tmp / f"{name}-remote.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", default, str(remote)], check=True)
        repo = self.tmp / name
        subprocess.run(["git", "init", "-q", "-b", default, str(repo)], check=True)
        self.write("f.txt", "x\n", repo)
        git(repo, "add", "f.txt")
        git(repo, "commit", "-q", "-m", "init")
        for branch in ("trunk", "develop", "feature"):
            if branch != default:
                git(repo, "branch", branch)
        git(repo, "remote", "add", "origin", str(remote))
        git(repo, "push", "-q", "origin", "trunk", "develop")
        git(repo, "remote", "set-head", "origin", default)
        git(repo, "checkout", "-q", "feature")
        return repo

    def setUp(self):
        super().setUp()
        self.a = self.make_repo("a", "trunk")
        self.b = self.make_repo("b", "develop")

    def decide(self, client, command):
        env = dict(os.environ, HOME=str(self.tmp / "home"))
        result = run_hook("guard_git_policy.py", client, shell_payload(client, command, self.a), env)
        return decision_of(client, result)

    def test_dash_c_uses_the_other_repository(self):
        self.assertEqual(self.decide("claude", "git push origin trunk"), "ask")
        self.assertEqual(self.decide("claude", "git -C ../b push origin develop"), "ask")
        self.assertEqual(self.decide("claude", "git -C ../b push origin trunk"), "allow")
        self.assertEqual(self.decide("codex", f"git -C {self.b} push origin develop"), "deny")

    def test_cd_with_a_literal_path_moves_the_context(self):
        self.assertEqual(self.decide("claude", "cd ../b && git push origin trunk"), "allow")
        self.assertEqual(self.decide("claude", "cd ../b && git push origin develop"), "ask")
        self.assertEqual(self.decide("kiro", f"cd {self.b}; git push origin develop"), "deny")

    def test_undeterminable_context_fails_safe(self):
        for command in ('cd "$OTHER" && git push origin feature',
                        "cd - && git push origin feature",
                        "pushd ../b && git push origin feature",
                        "(cd ../b) && git push origin feature",
                        "GIT_DIR=../b/.git git push origin feature",
                        "env -C ../b git push origin trunk"):
            with self.subTest(command=command):
                self.assertEqual(self.decide("claude", command), "ask")
                self.assertEqual(self.decide("codex", command), "deny")

    def test_git_dir_option_selects_the_repository(self):
        self.assertEqual(self.decide("claude", "git --git-dir=../b/.git push origin trunk"), "allow")
        self.assertEqual(self.decide("claude", "git --git-dir ../b/.git push origin develop"), "ask")

    def test_repo_option_follows_git_precedence(self):
        # git: an explicit <repository> argument wins over --repo; --repo only names
        # the repository when no positional argument is given (checked with git 2.x).
        git(self.b, "remote", "add", "other", str(self.tmp / "a-remote.git"))
        git(self.b, "fetch", "-q", "other")
        git(self.b, "remote", "set-head", "other", "trunk")
        git(self.b, "checkout", "-q", "develop")
        current = "git -C ../b -c push.default=current push"
        self.assertEqual(self.decide("claude", f"{current} origin"), "ask", "origin's default is develop")
        self.assertEqual(self.decide("claude", f"{current} --repo other"), "allow")
        self.assertEqual(self.decide("claude", f"{current} --repo=other"), "allow")
        self.assertEqual(self.decide("claude", f"{current} --repo other origin"), "ask")
        self.assertEqual(self.decide("codex", "git -C ../b push --repo=other develop"), "deny",
                         "'develop' is the repository here, whose default is unknown")


class ShellContextTest(TempDirTest):
    """Check command positions and working directories without running the shell."""

    def commands(self, text):
        return guard_git_policy.parse_shell(text, "/work")

    def test_assignment_name_and_equals_are_literal_but_value_can_be_quoted(self):
        for prefix in ('LABEL="two words"', "FIRST='' SECOND='x y'", 'LABEL=a\\ b',
                       'env "LABEL=two words"', 'env LABEL="$VALUE"', 'LA\\\nBEL="v"'):
            with self.subTest(prefix=prefix):
                command, = self.commands(prefix + " printf ok")
                self.assertEqual(command.words, ["printf", "ok"])
        for prefix in ('"LABEL=x"', "'LABEL'=x", "LABEL\\=x"):
            with self.subTest(prefix=prefix):
                command, = self.commands(prefix + " printf ok")
                self.assertEqual(command.words, ["LABEL=x", "printf", "ok"])

    def test_repository_environment_is_opaque_in_a_child_shell(self):
        command, = self.commands("""GIT_DIR="metadata" sh -c 'git status'""")
        self.assertEqual(command.words, ["git", "status"])
        self.assertTrue(command.opaque_context)

    def test_each_child_shell_inherits_but_does_not_change_the_parent_directory(self):
        for children in ('printf "$(cd a; pwd)" "$(cd b; pwd)"',
                         'printf `cd a; pwd` `cd b; pwd`',
                         "sh -c 'cd a; pwd'; sh -c 'cd b; pwd'",
                         'printf <(cd a; pwd) >(cd b; pwd)',
                         'cat < <(cd a; pwd) > >(cd b; pwd)'):
            with self.subTest(children=children):
                commands = self.commands("cd parent; " + children + "; pwd")
                self.assertEqual([command.cwd for command in commands if command.words == ["pwd"]],
                                 ["/work/parent/a", "/work/parent/b", "/work/parent"])

    def test_an_unknown_child_directory_stays_in_that_child(self):
        commands = self.commands("""cd parent; sh -c 'cd "$WHERE"; printf "$(pwd)"; pwd'; pwd""")
        self.assertEqual([command.cwd for command in commands if command.words == ["pwd"]],
                         [None, None, "/work/parent"])

    def test_failed_ref_lookup_preserves_uncertainty(self):
        call = guard_git_policy.GitCall(str(self.tmp), [], "push", [])
        dest = guard_git_policy.refspec_branches(["topic"], call, "", "simple", "origin")
        self.assertTrue(dest.unknown)


class ShellParserContractTest(TempDirTest):
    """Decisions on command lines the guard must read correctly (never executed)."""

    def setUp(self):
        super().setUp()
        remote = self.tmp / "remote.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "trunk", str(remote)], check=True)
        self.repo = self.tmp / "repo"
        subprocess.run(["git", "init", "-q", "-b", "trunk", str(self.repo)], check=True)
        self.write("f.txt", "x\n", self.repo)
        git(self.repo, "add", "f.txt")
        git(self.repo, "commit", "-q", "-m", "init")
        git(self.repo, "remote", "add", "origin", str(remote))
        git(self.repo, "push", "-q", "origin", "trunk")
        git(self.repo, "remote", "set-head", "origin", "trunk")
        git(self.repo, "checkout", "-q", "-b", "feature")
        self.write("sub/msg.txt", "Fix\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n", self.repo)

    def decide(self, client, command):
        env = dict(os.environ, HOME=str(self.tmp / "home"))
        result = run_hook("guard_git_policy.py", client, shell_payload(client, command, self.repo), env)
        return decision_of(client, result)

    def assert_decisions(self, cases, client="claude"):
        for command, expected in cases:
            with self.subTest(command=command):
                self.assertEqual(self.decide(client, command), expected)

    def test_comment_with_apostrophe_does_not_hide_the_next_command(self):
        self.assert_decisions((
            ("# don't forget the trailer\ngit commit -m x -m "
             "\"Co-Authored-By: Claude <noreply@anthropic.com>\"", "deny"),
            ("git status # it's fine\ngit push origin trunk", "ask"),
            ("git push origin feature # don't push trunk", "allow"),
        ))

    def test_ordinary_redirections_are_not_arguments(self):
        self.assert_decisions((
            ("git push origin feature 2>&1", "allow"),
            ("git push origin feature >/dev/null 2>&1", "allow"),
            ("git push origin trunk 2>&1 | tee push.log", "ask"),
            ("git push origin trunk &>/dev/null", "ask"),
            ("git commit -m x -m \"Co-Authored-By: Claude <noreply@anthropic.com>\" 2>&1", "deny"),
        ))

    def test_commands_in_posix_command_positions_are_recognized(self):
        self.assert_decisions((
            ("if true; then git push origin trunk; fi", "ask"),
            ("if false; then :; elif true; then git push origin trunk; else :; fi", "ask"),
            ("if false; then :; else git push origin trunk; fi", "ask"),
            ("while false; do git push origin trunk; done", "ask"),
            ("until true; do git push origin trunk; done", "ask"),
            ("for b in a; do git push origin trunk; done", "ask"),
            ("{ git push origin trunk; }", "ask"),
            ("! git push origin trunk", "ask"),
            ("if true; then git push origin feature; fi", "allow"),
        ))

    def test_arguments_and_quoted_text_are_not_commands(self):
        self.assert_decisions((
            ("echo git push origin trunk", "allow"),
            ("echo \"if true; then git push origin trunk; fi\"", "allow"),
            ("printf '%s\\n' 'git push origin trunk; git commit -m x'", "allow"),
            ("grep -n 'git push origin trunk' notes.txt", "allow"),
            ("echo 'Co-Authored-By: Claude <noreply@anthropic.com>' && git commit -m ok", "allow"),
        ))

    def test_dynamic_operands_fail_safe(self):
        for command in ('git push origin "$BRANCH"', 'git push "$REMOTE" feature',
                        "git push origin feature:$(printf trunk)", 'git push origin HEAD:"${TARGET}"',
                        "git push origin `cat branch.txt`", 'git -C "$DIR" push origin feature',
                        'git push --repo "$R" feature', "git push origin feature:refs/heads/$NAME",
                        "git push origin tr?nk", "git push origin feature:tr[u]nk"):
            with self.subTest(command=command):
                self.assertEqual(self.decide("claude", command), "ask")
                self.assertEqual(self.decide("codex", command), "deny")
                self.assertEqual(self.decide("antigravity", command), "force_ask")

    def test_commands_inside_substitutions_are_checked(self):
        self.assert_decisions((
            ("out=$(git push origin trunk)", "ask"),
            ("echo \"$(git push origin trunk 2>&1)\"", "ask"),
            ("echo `git push origin trunk`", "ask"),
            ("out=$(git push origin feature)", "allow"),
        ))

    def test_literal_operands_keep_their_decisions(self):
        self.assert_decisions((
            ("git push origin 'feature'", "allow"),
            ('git push "origin" "HEAD:refs/heads/trunk"', "ask"),
            ("git push origin v1.0", "allow"),
            ("git push --tags", "allow"),
            ("git push nosuchremote feature", "ask"),
        ))

    def test_unparseable_git_command_fails_safe(self):
        self.assertEqual(self.decide("claude", "git push origin 'trunk"), "ask")
        self.assertEqual(self.decide("kiro", 'git commit -m "unterminated'), "deny")
        self.assertEqual(self.decide("claude", "echo 'unterminated"), "allow")

    def test_message_file_follows_cd(self):
        self.assert_decisions((
            ("cd sub && git commit -F msg.txt", "deny"),
            ("git -C sub commit -F msg.txt", "deny"),
            ("git commit -F msg.txt", "allow"),
            ('cd "$WHERE" && git commit -F msg.txt', "ask"),
            ('git commit -F "$MSG"', "ask"),
        ))

    def test_trailer_with_equals_sign(self):
        self.assert_decisions((
            ('git commit -m x --trailer "Co-authored-by=Claude <noreply@anthropic.com>"', "deny"),
            ("git commit -m x --trailer=Co-authored-by=Codex", "deny"),
            ('git commit -m x --trailer "Co-authored-by=Maria Silva <maria@example.com>"', "allow"),
        ))

    def test_here_string_and_heredoc_messages(self):
        self.assert_decisions((
            ("git commit -F - <<< 'Fix\n\nCo-Authored-By: Claude <noreply@anthropic.com>'", "deny"),
            ("git commit -F - <<'EOF'\nIt's fine\n\nCo-Authored-By: Codex <codex@openai.com>\nEOF", "deny"),
            ("cat <<'EOF' > notes.md\ngit push origin trunk\nEOF\ngit push origin feature", "allow"),
        ))


class GuardGitPolicyHookBypassTest(TempDirTest):
    """Commands that skip the repository's Git hooks need the user's approval."""

    SKIPS = "skips the repository's Git hooks"
    ASK = {"claude": "ask", "antigravity": "force_ask", "codex": "deny", "kiro": "deny"}
    CONTEXTS = ("{}", "env {}", "sudo {}", "LANG=C {}", "sh -c '{}'", 'echo "$({})"')
    WRITES, SECTION, ENV_KEY = "writing `core.hooksPath`", "the `core` section", "`GIT_CONFIG_KEY_0=core.hooksPath`"
    ROWS = [(f"`{option}` on `git {name}`", f"git {name} {option}")
            for name in ("commit", "push", "merge", "pull", "am", "rebase")
            for option in ("--no-verify", "--no-veri", "--no-verif")] + [
        ("`-n` on `git commit`", "git commit -n -m x", "git commit -anm x",
         'git commit -m"WIP" -n', "git commit -S -n -m x"),
        ("`-n` on `git am`", "git am -n 0001.patch", "git am -3n 0001.patch"),
        ("`-c core.hooksPath`", "git -c core.hooksPath=/dev/null commit -m x", "git -C . -c CORE.HOOKSPATH=/x status"),
        ("`--config-env=core.hooksPath`", "git --config-env=core.hooksPath=NOHOOKS commit -m x",
         "git --config-env core.hooksPath=NOHOOKS commit -m x"),
        (ENV_KEY, "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=Core.HooksPath GIT_CONFIG_VALUE_0=/dev/null git commit -m x"),
        (WRITES, "git config core.hooksPath /dev/null", "git config --global core.hookspath /dev/null",
         "git config -f other.cfg --type path CORE.HOOKSPATH /dev/null", "git config set core.hooksPath /dev/null",
         "git config unset core.hooksPath", "git config --add core.hooksPath /x", "git config --unset core.hooksPath",
         "git config --replace-all core.hooksPath /dev/null", "git config --system --unset-all core.hooksPath"),
        (SECTION, "git config --remove-section core", "git config remove-section core",
         "git config --rename-section core other", "git config rename-section core other")]
    UNCHANGED = (
        "git push -n origin feature", "git push --dry-run origin feature", "git merge -n topic", "git rebase -n trunk",
        "git merge --no-verify-signatures topic", "git pull --no-verify-signatures", "git commit -uno -m x",
        "git commit -m -n", "git commit -am --no-verify", "git commit --message --no-verify", "git commit -Sn -m x",
        "git commit -m x -- -n", "git am -p1 0001.patch", "git config --get core.hooksPath pattern", "git config -l",
        "git config core.hooksPath", "git config get core.hooksPath", "git config --get-all core.hooksPath",
        "git config list", "git config user.name core.hooksPath", "git config -f core.hooksPath user.name",
        "git -c user.name=core.hooksPath commit -m x", "git show-ref --no-verify refs/heads/feature",
        "git grep -e --no-verify", "echo git commit --no-verify")

    def setUp(self):
        super().setUp()
        self.repo = self.tmp / "repo"
        subprocess.run(["git", "init", "-q", "-b", "feature", str(self.repo)], check=True)
        git(self.repo, "commit", "-q", "--allow-empty", "-m", "init")
        git(self.repo, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
        patch = mock.patch.dict(os.environ, HOME=str(self.tmp / "home"), GIT_CONFIG_GLOBAL=os.devnull,
                                GIT_CONFIG_NOSYSTEM="1")
        patch.start()
        self.addCleanup(patch.stop)

    def outcome(self, client, command, script=False):
        """(decision, reason) from the guard's handler, or from the script when script is true."""
        payload = shell_payload(client, command, self.repo)
        if script:
            done = run_hook("guard_git_policy.py", client, payload, dict(os.environ))
        else:
            event = hook_io.parse_event(client, json.dumps(payload), "PreToolUse")
            result = guard_git_policy.handle(event, mock.Mock(spec_set=["defer_to_profile"], defer_to_profile=False))
            done = subprocess.CompletedProcess([], result.exit_code, result.stdout, result.stderr)
        data = json.loads(done.stdout or "{}")
        reason = data.get("reason") or data.get("hookSpecificOutput", {}).get("permissionDecisionReason", "")
        return decision_of(client, done), done.stderr or reason

    def check(self, named, *commands, script=False):
        """Every client asks and its reason names the option; with named None every client allows."""
        for command in commands:
            for client in CLIENTS:
                with self.subTest(command=command, client=client):
                    decision, reason = self.outcome(client, command, script)
                    if named is None:
                        self.assertEqual((decision, reason), ("allow", ""))
                        continue
                    self.assertEqual(decision, self.ASK[client])
                    self.assertIn(f"{named} {self.SKIPS}", reason)
                    self.assertEqual("the user must run or approve it directly" in reason, client in ("codex", "kiro"))

    def test_every_row_asks_in_every_context(self):
        for named, *commands in self.ROWS:
            self.check(named, *(context.format(command) for command in commands for context in self.CONTEXTS))

    def test_the_script_gives_each_client_its_own_format(self):
        for named, command, *_ in self.ROWS[17:]:
            self.check(named, command, script=True)
        self.check(None, "git commit -m -n", "git push -n origin feature", script=True)

    def test_forms_that_do_not_skip_hooks_stay_unchanged(self):
        self.check(None, *self.UNCHANGED)

    def test_other_reasons_follow_the_bypass_sentence_and_attribution_wins(self):
        for client in CLIENTS:
            with self.subTest(client=client):
                decision, reason = self.outcome(client, "git push --no-verify origin HEAD:trunk")
                self.assertEqual(decision, self.ASK[client])
                self.assertRegex(reason, rf"`--no-verify` on `git push` {self.SKIPS}\. Pushing needs .* updates the "
                                         r"default branch origin/trunk")
                decision, reason = self.outcome(client, 'git commit -n -F "$MSG"')
                self.assertEqual(decision, self.ASK[client])
                self.assertRegex(reason, rf"`-n` on `git commit` {self.SKIPS}\. Committing needs the user's explicit")
                decision, reason = self.outcome(
                    client, 'git commit --no-verify -m "Co-Authored-By: Claude <noreply@anthropic.com>"')
                self.assertEqual((decision, self.SKIPS in reason), ("deny", False))
                self.assertIn("AI attribution is not allowed", reason)

    def test_am_flags_without_a_value_do_not_hide_n(self):
        self.check("`-n` on `git am`", "git am -mn 0001.patch", "git am -cn 0001.patch", "git am -un 0001.patch")
        self.check(None, "git am -pn 0001.patch", "git am -Sn 0001.patch")

    def test_expansion_in_the_key_asks_only_when_git_config_writes(self):
        self.check("changing `core.hooksPath`", 'git config "$KEY" /dev/null', 'git config --unset "$KEY"',
                   'git config set "core.$NAME" /dev/null', "git config --remove-section $SECTION",
                   'git config "branch.$B.remote" origin')
        self.check(self.WRITES, 'git config core.hooksPath "$DIR"')
        self.check("`-c core.hooksPath`", 'git -c core.hooksPath="$DIR" commit -m x')
        self.check(None, 'git config "$KEY"', 'git config --get "$KEY"', 'git config user.name "$NAME"',
                   'git -c user.name="$NAME" -c user.email="$EMAIL" commit -m x')

    def test_git_config_key_is_found_past_options_and_separators(self):
        self.check(self.WRITES, "git config set --value old core.hooksPath /dev/null",
                   "git config -- core.hooksPath /dev/null", "git config unset --all core.hooksPath",
                   "git config -zt path core.hooksPath /dev/null", "git config -zf .git/config core.hooksPath /dev/null",
                   "git config -zfother.cfg core.hooksPath /dev/null")
        self.check(self.SECTION, "git config --rename-section other core")
        self.check(None, "git config set --value core.hooksPath user.name x", "git config --rename-section old new")

    def test_environment_prefix_reaches_only_the_command_it_precedes(self):
        self.check(self.ENV_KEY, "GIT_CONFIG_KEY_0=core.hooksPath sh -c 'git add -A && git commit -m x'",
                   'env -i "GIT_CONFIG_KEY_0=core.hooksPath" git commit -m x',
                   "env -u X GIT_CONFIG_KEY_0=core.hooksPath git commit -m x",
                   'env -u X "GIT_CONFIG_KEY_0=core.hooksPath" git commit -m x',
                   "git add -A && GIT_CONFIG_KEY_0=core.hooksPath git commit -m x",
                   """GIT_CONFIG_KEY_0=core.hooksPath sh -c 'echo "$(git commit -m x)"'""")
        self.check(None, "GIT_CONFIG_KEY_0=core.hooksPath true; git commit -m x",
                   "GIT_CONFIG_KEY_0=user.name git commit -m x", "GIT_CONFIG_VALUE_0=core.hooksPath git commit -m x",
                   "GIT_CONFIG_KEY_0=core.hooksPath make release",
                   'GIT_CONFIG_KEY_0=core.hooksPath echo "$(git commit -m x)"')


class ProfileGitGuardProjectModeTest(TempDirTest):
    """hooks/install_hooks.py --project DIR --use-profile-git-guard, through the CLI."""

    def setUp(self):
        super().setUp()
        self.home = self.tmp / "home"
        self.home.mkdir()
        self.project = self.tmp / "project"
        self.project.mkdir()
        self.env = {"HOME": str(self.home), "TMPDIR": str(self.tmp_base),
                    "PATH": os.defpath, "LC_ALL": "C"}

    def cli(self, *args, env=None):
        return subprocess.run([sys.executable, "-B", str(HOOKS / "install_hooks.py"), *args],
                              env=env or self.env, capture_output=True, text=True, timeout=60)

    def project_mode(self, *extra, clients=CLIENTS):
        args = ["--project", str(self.project)]
        for client in clients:
            args += ["--client", client]
        return self.cli(*args, *extra)

    def names(self, client):
        """Managed hook names registered in the project file of client."""
        path = self.project / install_hooks.PROJECT_FILES[client]
        doc = json.loads(path.read_text())
        if client == "kiro":
            return sorted(h["name"] for h in doc["hooks"])
        if client == "antigravity":
            return sorted(k for k in doc if k.startswith("gonzales-harness-"))
        return sorted(re.search(r"scripts/(\w+)\.py", h["command"]).group(1)
                      for groups in doc["hooks"].values() for g in groups for h in g["hooks"]
                      if "/hooks/scripts/" in h["command"])

    def install_profile(self, *clients):
        args = []
        for client in clients:
            args += ["--client", client]
        result = self.cli("--home", str(self.home), *args)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_refused_before_writing_without_a_profile_guard(self):
        for extra in ((), ("--dry-run",)):
            with self.subTest(extra=extra):
                result = self.project_mode("--use-profile-git-guard", *extra)
                self.assertEqual(result.returncode, 2)
                self.assertIn("the profile git guard cannot replace the project copy", result.stderr)
                self.assertEqual(list(self.project.iterdir()), [])
        self.install_profile("claude")
        result = self.project_mode("--use-profile-git-guard", clients=("claude", "codex"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("codex: ", result.stderr)
        self.assertNotIn("claude: ", result.stderr)
        self.assertEqual(list(self.project.iterdir()), [])

    def test_disabled_or_unread_profile_guards_are_not_recognized(self):
        self.install_profile(*CLIENTS)
        settings = self.home / ".claude/settings.json"
        doc = json.loads(settings.read_text())
        settings.write_text(json.dumps(dict(doc, disableAllHooks=True)))
        agy = self.home / ".gemini/config/hooks.json"
        doc = json.loads(agy.read_text())
        doc["gonzales-harness-guard-git-policy"]["enabled"] = False
        agy.write_text(json.dumps(doc))
        kiro = self.home / ".kiro/hooks/gonzales-harness-profile.json"
        doc = json.loads(kiro.read_text())
        doc["hooks"][0]["enabled"] = False
        kiro.write_text(json.dumps(doc))
        env = dict(self.env, CODEX_HOME=str(self.tmp / "other-codex"))
        result = self.cli("--project", str(self.project), "--client", "all",
                          "--use-profile-git-guard", env=env)
        self.assertEqual(result.returncode, 2)
        for client, reason in (("claude", "disableAllHooks"), ("codex", "CODEX_HOME points away"),
                               ("kiro", "does not register"), ("antigravity", "does not register")):
            self.assertIn(f"{client}: ", result.stderr)
            self.assertIn(reason, result.stderr)
        self.assertEqual(list(self.project.iterdir()), [])
        (self.home / ".local/share/gonzales-harness/hooks/lib/hook_io.py").chmod(0)
        result = self.project_mode("--use-profile-git-guard", clients=("codex",))
        self.assertEqual(result.returncode, 2)
        if not os.access(self.home / ".local/share/gonzales-harness/hooks/lib/hook_io.py", os.R_OK):
            self.assertIn("hook_io.py is not readable", result.stderr)

    def test_invalid_kiro_profile_schema_preserves_portable_project_guard(self):
        self.install_profile("kiro")
        self.assertEqual(self.project_mode(clients=("kiro",)).returncode, 0)
        project = self.project / install_hooks.PROJECT_FILES["kiro"]
        portable = project.read_bytes()
        path = self.home / install_hooks.PROFILE_FILES["kiro"]
        valid = json.loads(path.read_text())
        for change in ({"hooks": None}, {"hooks": 5}, {"version": "v2"}):
            with self.subTest(change=change):
                path.write_text(json.dumps(dict(valid, **change)))
                for extra in ((), ("--dry-run",)):
                    result = self.project_mode("--use-profile-git-guard", *extra, clients=("kiro",))
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn(str(path), result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertEqual(project.read_bytes(), portable)

    def test_opt_in_keeps_project_only_hooks_third_party_and_profile_then_reverts(self):
        pristine = self.tmp / "pristine"
        pristine.mkdir()
        self.install_profile(*CLIENTS)
        profile_before = tree_state(self.home)
        for root in (self.project, pristine):
            path = root / ".claude/settings.json"
            path.parent.mkdir()
            path.write_text(json.dumps({"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [THIRD_PARTY]}]}}))
        default = self.cli("--project", str(pristine), "--client", "all")
        self.assertEqual(default.returncode, 0, default.stderr)
        self.assertEqual(self.project_mode().returncode, 0)
        for client in CLIENTS:
            self.assertEqual(len(self.names(client)), 2, client)

        dry = self.project_mode("--use-profile-git-guard", "--dry-run")
        self.assertEqual(dry.returncode, 0, dry.stderr)
        self.assertIn("would update", dry.stdout)
        self.assertIn("Review and trust it in /hooks", dry.stdout)
        result = self.project_mode("--use-profile-git-guard")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("codex: the profile git guard alone decides in this project", result.stdout)
        for client in ("claude", "codex"):
            self.assertEqual(self.names(client), ["guard_canonical_sources"], client)
        self.assertEqual(self.names("kiro"), ["gonzales-harness-guard-canonical-sources"])
        self.assertEqual(self.names("antigravity"), ["gonzales-harness-guard-canonical-sources"])
        claude = json.loads((self.project / ".claude/settings.json").read_text())
        self.assertIn(THIRD_PARTY, [h for g in claude["hooks"]["PreToolUse"] for h in g["hooks"]])
        self.assertEqual(tree_state(self.home), profile_before)

        state = tree_state(self.project)
        again = self.project_mode("--use-profile-git-guard")
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual(again.stdout.count(": unchanged ("), 4)
        self.assertEqual(tree_state(self.project), state)

        back = self.project_mode()
        self.assertEqual(back.returncode, 0, back.stderr)
        for client in CLIENTS:
            rel = install_hooks.PROJECT_FILES[client]
            self.assertEqual((self.project / rel).read_bytes(), (pristine / rel).read_bytes(), client)
        self.assertEqual(tree_state(self.home), profile_before)

    def test_disabled_project_guards_stay_disabled_through_the_round_trip(self):
        self.install_profile(*CLIENTS)
        self.assertEqual(self.project_mode().returncode, 0)
        kiro = self.project / install_hooks.PROJECT_FILES["kiro"]
        doc = json.loads(kiro.read_text())
        for hook in doc["hooks"]:
            if hook["name"] == "gonzales-harness-guard-git-policy":
                hook["enabled"] = False
        kiro.write_text(json.dumps(doc, indent=2) + "\n")
        agy = self.project / install_hooks.PROJECT_FILES["antigravity"]
        doc = json.loads(agy.read_text())
        doc["gonzales-harness-guard-git-policy"] = dict(
            {"enabled": False}, **doc["gonzales-harness-guard-git-policy"])
        agy.write_text(json.dumps(doc, indent=2) + "\n")
        disabled = {client: (self.project / install_hooks.PROJECT_FILES[client]).read_bytes()
                    for client in ("kiro", "antigravity")}
        # Normalized by one portable run, the files are what the round trip must give back.
        self.assertEqual(self.project_mode().returncode, 0)
        portable = {c: (self.project / install_hooks.PROJECT_FILES[c]).read_bytes() for c in CLIENTS}

        result = self.project_mode("--use-profile-git-guard")
        self.assertEqual(result.returncode, 0, result.stderr)
        # The disabled guards stay, inert; the enabled ones of Claude and Codex go.
        self.assertEqual(self.names("kiro"), ["gonzales-harness-guard-canonical-sources",
                                              "gonzales-harness-guard-git-policy"])
        kiro_guard = [h for h in json.loads(kiro.read_text())["hooks"]
                      if h["name"] == "gonzales-harness-guard-git-policy"]
        self.assertEqual([h.get("enabled") for h in kiro_guard], [False])
        self.assertIs(json.loads(agy.read_text())["gonzales-harness-guard-git-policy"]["enabled"],
                      False)
        for client in ("claude", "codex"):
            self.assertEqual(self.names(client), ["guard_canonical_sources"], client)

        self.assertEqual(self.project_mode().returncode, 0)
        for client in CLIENTS:
            rel = install_hooks.PROJECT_FILES[client]
            self.assertEqual((self.project / rel).read_bytes(), portable[client], client)
        for client in ("kiro", "antigravity"):
            self.assertEqual(json.loads(portable[client]), json.loads(disabled[client]), client)

    def test_flag_needs_project_scope_and_install(self):
        for args in (("--client", "claude", "--use-profile-git-guard"),
                     ("--project", str(self.project), "--client", "claude", "--uninstall",
                      "--use-profile-git-guard")):
            result = self.cli(*args)
            self.assertEqual(result.returncode, 2)
            self.assertIn("--use-profile-git-guard needs --project", result.stderr)


class InstallerTest(TempDirTest):
    def setUp(self):
        super().setUp()
        self.home = self.tmp / "home"
        self.home.mkdir()
        self.scripts = self.home / ".local/share/gonzales-harness/hooks"
        patch = mock.patch.object(install_hooks, "account_home", return_value=str(self.tmp / "other-home"))
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(setattr, install_hooks, "BEFORE_PUBLISH", None)

    def install(self, *args):
        return self.run_installer("--home", str(self.home), *args)

    def run_installer(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = install_hooks.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def seed_hook_temp(self, *, own_profile=True):
        base = self.tmp / "hook-tmp"
        base.mkdir()
        self.addCleanup(setattr, tempfile, "tempdir", tempfile.tempdir)
        tempfile.tempdir = str(base)
        if own_profile:
            patch = mock.patch.object(install_hooks, "account_home", return_value=str(self.home))
            patch.start()
            self.addCleanup(patch.stop)
        folder = hook_io.private_dir(str(base))
        snapshots = folder / "precompact"
        snapshots.mkdir(mode=0o700)
        age_file(self.write("scratch-session", "registry", folder), 15)
        self.write("scratch-session.warned-" + "9" * 32, "", folder)
        self.write("session-20260101T000000Z.json", "{}", snapshots)
        age_file(self.write(".snapshot.A_9.tmp", "", snapshots), 1)
        return folder

    def config(self, client):
        return json.loads((self.home / CONFIG[client]).read_text(encoding="utf-8"))

    def managed_commands(self, client, event):
        doc = self.config(client)
        commands = []
        if client == "kiro":
            return [h["action"]["command"] for h in doc["hooks"] if h["trigger"] == event]
        if client == "antigravity":
            for key, block in doc.items():
                for item in block.get(event, []):
                    for handler in item.get("hooks", [item]):
                        if key.startswith("gonzales-harness-"):
                            commands.append(handler["command"])
            return commands
        for group in doc.get("hooks", {}).get(event, []):
            for handler in group["hooks"]:
                if str(self.scripts) in handler["command"]:
                    commands.append(handler["command"])
        return commands

    def seed_third_party(self, client):
        path = self.home / CONFIG[client]
        path.parent.mkdir(parents=True, exist_ok=True)
        if client == "kiro":
            other = path.parent / "my-team-hooks.json"
            other.write_text(json.dumps({"version": "v1", "hooks": [
                {"name": "team", "trigger": "PreToolUse", "matcher": "shell",
                 "action": {"type": "command", "command": THIRD_PARTY["command"]}}]}))
            return other
        if client == "antigravity":
            doc = {"team-gate": {"PreToolUse": [{"matcher": "run_command", "hooks": [THIRD_PARTY]}]}}
        else:
            doc = {"model": "opus", "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [THIRD_PARTY]}]}}
        path.write_text(json.dumps(doc, indent=4))
        return path

    def test_vertical_slice_claude_guard(self):
        settings = self.seed_third_party("claude")
        code, out, err = self.install("--client", "claude")
        self.assertEqual(code, 0, err)
        doc = self.config("claude")
        self.assertEqual(doc["model"], "opus")
        groups = doc["hooks"]["PreToolUse"]
        self.assertEqual(groups[0], {"matcher": "Bash", "hooks": [THIRD_PARTY]})
        guard = [c for c in self.managed_commands("claude", "PreToolUse") if "guard_git_policy" in c]
        self.assertEqual(len(guard), 1, "guard must be registered exactly once")
        self.assertTrue((self.scripts / "scripts/guard_git_policy.py").is_file())
        self.assertTrue((self.scripts / "lib/hook_io.py").is_file())

        # Real block through the registered command line.
        payload = shell_payload("claude", 'git commit -m "x" -m "Co-Authored-By: Claude <noreply@anthropic.com>"',
                                self.tmp)
        result = subprocess.run(["/bin/sh", "-c", guard[0]], input=json.dumps(payload), text=True,
                                capture_output=True, env=dict(os.environ, HOME=str(self.home)))
        self.assertEqual(decision_of("claude", result), "deny", result.stderr)
        self.assertFalse((self.scripts / "lib/__pycache__").exists())

        # Idempotent re-run keeps every mtime.
        before = tree_state(self.home)
        code, out, _ = self.install("--client", "claude")
        self.assertEqual(code, 0)
        self.assertEqual(tree_state(self.home), before)
        self.assertNotIn("create", out)

        # Update: an outdated published script and a stale managed entry are replaced.
        (self.scripts / "scripts/guard_git_policy.py").write_text("# old\n")
        doc = self.config("claude")
        doc["hooks"]["PreToolUse"][1]["hooks"][0]["timeout"] = 1
        settings.write_text(json.dumps(doc))
        code, out, _ = self.install("--client", "claude")
        self.assertEqual(code, 0)
        self.assertEqual((self.scripts / "scripts/guard_git_policy.py").read_bytes(),
                         (SCRIPTS / "guard_git_policy.py").read_bytes())
        guard = [c for c in self.managed_commands("claude", "PreToolUse") if "guard_git_policy" in c]
        self.assertEqual(len(guard), 1)
        self.assertEqual(self.config("claude")["hooks"]["PreToolUse"][1]["hooks"][0]["timeout"], 30)

        # Uninstall removes only managed entries and the published scripts.
        code, out, _ = self.install("--client", "claude", "--uninstall")
        self.assertEqual(code, 0)
        self.assertEqual(self.config("claude"), {"model": "opus", "hooks": {
            "PreToolUse": [{"matcher": "Bash", "hooks": [THIRD_PARTY]}]}})
        self.assertFalse((self.home / ".local/share/gonzales-harness/hooks").exists())

    def test_all_clients_round_trip_preserves_third_party(self):
        originals = {c: self.seed_third_party(c).read_bytes() for c in CLIENTS}
        code, _, err = self.install("--client", "all")
        self.assertEqual(code, 0, err)
        for client in CLIENTS:
            with self.subTest(client=client):
                self.assertEqual(len([c for c in self.managed_commands(client, "PreToolUse")
                                      if "guard_git_policy" in c]), 1)
                self.assertEqual(len(self.managed_commands(client, "Stop")), 1)
                self.assertEqual(len(self.managed_commands(client, "PostToolUse")), 1)
                self.assertEqual(len(self.managed_commands(client, "PreCompact")),
                                 1 if client == "claude" else 0)
                for command in sum((self.managed_commands(client, e) for e in
                                    ("PreToolUse", "PostToolUse", "Stop", "PreCompact")), []):
                    self.assertIn(f"--client {client}", command)
                    self.assertNotIn("guard_canonical_sources", command)
        manifest = json.loads((self.scripts / "installed.json").read_text())
        self.assertEqual(sorted(manifest["clients"]), sorted(CLIENTS))
        self.assertIn("my-team-hooks.json", os.listdir(self.home / ".kiro/hooks"))
        code, _, _ = self.install("--client", "all", "--uninstall")
        self.assertEqual(code, 0)
        for client in ("claude", "codex", "antigravity"):
            self.assertEqual(json.loads((self.home / CONFIG[client]).read_text()),
                             json.loads(originals[client]))
        self.assertFalse((self.home / CONFIG["kiro"]).exists())
        self.assertEqual((self.home / ".kiro/hooks/my-team-hooks.json").read_bytes(), originals["kiro"])

    def test_partial_uninstall_keeps_scripts_for_other_clients(self):
        self.install("--client", "claude", "--client", "codex")
        self.install("--client", "codex", "--uninstall")
        self.assertTrue((self.scripts / "scripts/guard_git_policy.py").exists())
        manifest = json.loads((self.scripts / "installed.json").read_text())
        self.assertEqual(list(manifest["clients"]), ["claude"])

    def test_uninstall_with_other_home_ignores_hook_temp_in_process_and_cli(self):
        folder = self.seed_hook_temp(own_profile=False)
        before = tree_state(folder.parent)
        with mock.patch.object(tempfile, "gettempdir", side_effect=AssertionError("temp base was resolved")):
            code, out, err = self.install("--client", "all", "--uninstall")
        self.assertEqual((code, err), (0, ""))
        self.assertNotIn(str(folder), out)
        self.assertEqual(tree_state(folder.parent), before)
        result = subprocess.run(
            [sys.executable, "-B", str(HOOKS / "install_hooks.py"), "--client", "all", "--uninstall"],
            env=dict(os.environ, HOME=str(self.home), TMPDIR=str(folder.parent)),
            capture_output=True, text=True, timeout=60)
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertNotIn(str(folder), result.stdout)
        self.assertEqual(tree_state(folder.parent), before)

    def test_boundary_subprocess_uses_a_test_profile_and_tmpdir(self):
        with mock.patch.object(subprocess, "run") as launch:
            for own_profile, env, expected in (
                (False, None, self.tmp / "tmp"),
                (True, {"TMPDIR": str(self.tmp.parent)}, self.tmp / "tmp"),
                (True, {"TMPDIR": str(self.tmp)}, self.tmp),
            ):
                with self.subTest(own_profile=own_profile, env=env):
                    self.run_boundary("unlink", "test", own_profile=own_profile, env=env)
                    env_used = launch.call_args.kwargs["env"]
                    self.assertEqual(env_used["HOME"], str(self.home))
                    self.assertEqual(env_used["TMPDIR"], str(expected))

    def test_last_uninstall_removes_hook_temp_and_matches_dry_run(self):
        folder = self.seed_hook_temp()
        self.assertEqual(self.install("--client", "claude")[0], 0)
        before = tree_state(self.tmp)
        code, dry, err = self.install("--client", "claude", "--uninstall", "--dry-run")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(dry.splitlines()[-1], f"{folder}: would remove (hook temporary files)")
        self.assertEqual(tree_state(self.tmp), before)
        code, out, err = self.install("--client", "claude", "--uninstall")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, dry.replace("would ", ""))
        self.assertEqual(list(folder.parent.iterdir()), [])

    def test_uninstall_uses_realpath_of_account_home(self):
        folder = self.seed_hook_temp()
        account = self.tmp / "account-home"
        account.symlink_to(self.home)
        with mock.patch.object(install_hooks, "account_home", return_value=str(account)):
            code, out, err = self.install("--client", "all", "--uninstall")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(f"{folder}: remove (hook temporary files)\n", out)
        self.assertFalse(folder.exists())

    def test_uninstall_for_home_under_account_home_ignores_hook_temp(self):
        folder = self.seed_hook_temp()
        before = tree_state(folder.parent)
        for other_home in (self.home / "other", self.home.parent, Path(str(self.home)[:-1])):
            with self.subTest(home=other_home):
                other_home.mkdir(exist_ok=True)
                with mock.patch.object(tempfile, "gettempdir",
                                       side_effect=AssertionError("temp base was resolved")) as resolve:
                    code, out, err = self.run_installer(
                        "--home", str(other_home), "--client", "all", "--uninstall")
                resolve.assert_not_called()
                self.assertEqual((code, err), (0, ""))
                self.assertNotIn(str(folder), out)
                self.assertEqual(tree_state(folder.parent), before)

    def test_uninstall_cleans_hook_temp_in_searchable_unreadable_base(self):
        folder = self.seed_hook_temp()
        folder.parent.chmod(0o300)
        self.addCleanup(folder.parent.chmod, 0o700)
        if os.access(folder.parent, os.R_OK):
            self.skipTest("this user can read a mode-0300 folder")
        code, out, err = self.install("--client", "all", "--uninstall")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(f"{folder}: remove (hook temporary files)\n", out)
        self.assertFalse(folder.exists())

    def test_per_client_uninstall_cleans_hook_temp_only_after_last_client(self):
        folder = self.seed_hook_temp()
        before = tree_state(folder.parent)
        self.assertEqual(self.install("--client", "claude", "--client", "codex")[0], 0)
        for client in ("codex", "claude"):
            with self.subTest(client=client):
                args = ("--client", client, "--uninstall", "--per-client")
                if client == "claude":
                    code, dry, err = self.install(*args, "--dry-run")
                    self.assertEqual((code, err), (0, ""))
                    self.assertIn(f"{folder}: would remove (hook temporary files)\n", dry)
                    self.assertEqual(tree_state(folder.parent), before)
                code, out, err = self.install(*args)
                self.assertEqual((code, err), (0, ""))
                if client == "codex":
                    self.assertNotIn(str(folder), out)
                    self.assertEqual(tree_state(folder.parent), before)
                else:
                    self.assertEqual(out, dry.replace("would ", ""))
                    self.assertFalse(folder.exists())

    def test_uninstall_keeps_unknown_hook_temp_entries_and_names_them(self):
        folder = self.seed_hook_temp()
        files = ("notes.txt", "precompact/keep.me", *NEAR_MISS_TEMP_NAMES)
        for name in files:
            self.write(name, "private file content", folder)
        (folder / "subfolder").mkdir()
        kept = sorted((*files, "subfolder"))
        before = tree_state(folder.parent)
        code, dry, err = self.install("--client", "all", "--uninstall", "--dry-run")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(tree_state(folder.parent), before)
        code, out, err = self.install("--client", "all", "--uninstall")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, dry.replace("would ", ""))
        self.assertEqual(out.splitlines()[-1], f"{folder}: update (hook temporary files removed; "
                         f"kept {len(kept)} other entries: {', '.join(kept)})")
        self.assertEqual(set(tree_state(folder)), set(kept) | {"precompact"})
        for name in files:
            self.assertEqual((folder / name).read_text(), "private file content")

    def test_uninstall_keeps_nonregular_hook_temp_entries(self):
        folder = self.seed_hook_temp()
        scratch_link = folder / "scratch-link"
        snapshot_link = folder / "precompact/link-20260101T000000Z.json"
        target = self.write("target", "keep")
        scratch_link.symlink_to(target)
        snapshot_link.symlink_to(target)
        fifo = folder / "scratch-fifo"
        os.mkfifo(fifo)
        (folder / "scratch-dir").mkdir()
        env = dict(os.environ, TMPDIR=str(folder.parent))
        args = ("--client", "all", "--uninstall")
        before = tree_state(folder.parent)
        dry = self.run_boundary("unused", "unused", *args, "--dry-run", own_profile=True, env=env)
        self.assertEqual((dry.returncode, dry.stderr), (0, ""))
        self.assertEqual(tree_state(folder.parent), before)
        result = self.run_boundary("unused", "unused", *args, own_profile=True, env=env)
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertEqual(result.stdout, dry.stdout.replace("would ", ""))
        self.assertEqual(result.stdout.splitlines()[-1], f"{folder}: update (hook temporary files "
                         "removed; kept 4 other entries: precompact/link-20260101T000000Z.json, "
                         "scratch-dir, scratch-fifo, scratch-link)")
        self.assertCountEqual(folder.iterdir(), [folder / "precompact", folder / "scratch-dir",
                                                fifo, scratch_link])
        self.assertEqual(list(snapshot_link.parent.iterdir()), [snapshot_link])
        self.assertEqual(scratch_link.readlink(), target)
        self.assertEqual(snapshot_link.readlink(), target)
        self.assertTrue(stat.S_ISFIFO(fifo.lstat().st_mode))
        self.assertTrue((folder / "scratch-dir").is_dir())
        self.assertEqual(target.read_text(), "keep")

    def test_uninstall_checks_ownership_of_hook_temp_folder_and_files(self):
        folder = self.seed_hook_temp()
        folder_stat = folder.stat()
        path = folder / "scratch-session"
        args = ("--client", "all", "--uninstall")
        before = tree_state(folder.parent)
        fstat, stat_path = os.fstat, os.stat

        def foreign_folder(fd):
            st = fstat(fd)
            if (st.st_dev, st.st_ino) == (folder_stat.st_dev, folder_stat.st_ino):
                return foreign_owner(st)
            return st

        def foreign_entry(name, **kwargs):
            st = stat_path(name, **kwargs)
            if name == path.name and kwargs.get("dir_fd") is not None:
                return foreign_owner(st)
            return st

        with mock.patch.object(os, "fstat", side_effect=foreign_folder):
            code, dry, err = self.install(*args, "--dry-run")
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(tree_state(folder.parent), before)
            code, out, err = self.install(*args)
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, dry.replace("would ", ""))
        self.assertIn(f"{folder}: unchanged (", out)
        self.assertIn("is owned by another user; left as is)", out)
        self.assertEqual(tree_state(folder.parent), before)

        with mock.patch.object(os, "stat", side_effect=foreign_entry):
            code, dry, err = self.install(*args, "--dry-run")
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(tree_state(folder.parent), before)
            code, out, err = self.install(*args)
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, dry.replace("would ", ""))
        self.assertIn("kept 1 other entry: scratch-session)", out)
        self.assertEqual(list(folder.iterdir()), [path])
        self.assertEqual(path.read_text(), "registry")

    def test_uninstall_caps_reported_hook_temp_names_at_twenty(self):
        folder = self.seed_hook_temp()
        names = [f"other-{index:02}" for index in range(22)]
        for name in names:
            self.write(name, "private file content", folder)
        code, out, err = self.install("--client", "all", "--uninstall")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out.splitlines()[-1], f"{folder}: update (hook temporary files removed; "
                         f"kept 22 other entries: {', '.join(names[:20])})")
        self.assertCountEqual([path.name for path in folder.iterdir()], names)

    def test_uninstall_keeps_unsafe_hook_temp_folder(self):
        folder = self.seed_hook_temp()
        moved = folder.parent / "moved"
        folder.chmod(0o755)
        for form in ("mode 0755", "symlink", "file"):
            with self.subTest(form=form):
                if form == "symlink":
                    folder.chmod(0o700)
                    folder.rename(moved)
                    folder.symlink_to(moved)
                if form == "file":
                    folder.unlink()
                    folder.write_text("keep me")
                before = tree_state(folder.parent)
                code, dry, err = self.install("--client", "all", "--uninstall", "--dry-run")
                self.assertEqual((code, err), (0, ""))
                self.assertEqual(tree_state(folder.parent), before)
                code, out, err = self.install("--client", "all", "--uninstall")
                self.assertEqual((code, err), (0, ""))
                self.assertEqual(out, dry.replace("would ", ""))
                self.assertTrue(out.splitlines()[-1].startswith(f"{folder}: unchanged ("), out)
                self.assertTrue(out.splitlines()[-1].endswith("; left as is)"), out)
                self.assertEqual(tree_state(folder.parent), before)
                if form == "mode 0755":
                    self.assertEqual(folder.stat().st_mode & 0o777, 0o755)

    def test_uninstall_keeps_unsafe_precompact_and_its_target(self):
        folder = self.seed_hook_temp()
        snapshots = folder / "precompact"
        outside = self.tmp / "outside"
        for form in ("mode 0755", "symlink"):
            with self.subTest(form=form):
                if form == "mode 0755":
                    snapshots.chmod(0o755)
                else:
                    snapshots.chmod(0o700)
                    snapshots.rename(outside)
                    snapshots.symlink_to(outside)
                before = tree_state(folder.parent)
                child_before = tree_state(snapshots)
                code, dry, err = self.install("--client", "all", "--uninstall", "--dry-run")
                self.assertEqual((code, err), (0, ""))
                self.assertEqual(tree_state(folder.parent), before)
                code, out, err = self.install("--client", "all", "--uninstall")
                self.assertEqual((code, err), (0, ""))
                self.assertEqual(out, dry.replace("would ", ""))
                self.assertEqual(out.splitlines()[-1], f"{folder}: update (hook temporary files removed; "
                                 "kept 1 other entry: precompact)")
                self.assertEqual(list(folder.iterdir()), [snapshots])
                self.assertEqual(tree_state(snapshots), child_before)
                if form == "mode 0755":
                    self.assertEqual(snapshots.stat().st_mode & 0o777, 0o755)
                else:
                    self.assertEqual(snapshots.readlink(), outside)

    def test_uninstall_with_custom_scripts_or_project_ignores_hook_temp(self):
        folder = self.seed_hook_temp()
        before = tree_state(folder.parent)
        for scope in (("--home", str(self.home), "--scripts-dir", str(self.tmp / "scripts")),
                      ("--project", str(self.tmp))):
            with self.subTest(scope=scope):
                code, out, err = self.run_installer(*scope, "--client", "all", "--uninstall")
                self.assertEqual((code, err), (0, ""))
                self.assertNotIn(str(folder), out)
                self.assertEqual(tree_state(folder.parent), before)

    def test_default_uninstall_keeps_hook_temp_after_custom_install(self):
        folder = self.seed_hook_temp()
        code, _, err = self.install("--client", "all", "--scripts-dir", str(self.tmp / "custom-scripts"))
        self.assertEqual((code, err), (0, ""))
        before = tree_state(folder.parent)
        profile = self.contents()
        for extra in (("--dry-run",), ()):
            with self.subTest(extra=extra), mock.patch.object(
                    tempfile, "gettempdir", side_effect=AssertionError("temp base was resolved")) as resolve:
                code, out, err = self.install("--client", "claude", "--uninstall", *extra)
                resolve.assert_not_called()
                self.assertEqual((code, err), (0, ""))
                self.assertNotIn(str(folder), out)
                self.assertEqual(tree_state(folder.parent), before)
                self.assertEqual(self.contents(), profile)

    def test_partial_uninstall_without_manifest_keeps_hook_temp(self):
        folder = self.seed_hook_temp()
        code, _, err = self.install("--client", "all")
        self.assertEqual((code, err), (0, ""))
        (self.scripts / install_hooks.MANIFEST).unlink()
        before = tree_state(folder.parent)
        other_configs = {client: self.config(client) for client in CLIENTS if client != "claude"}
        for extra in (("--dry-run",), ()):
            with self.subTest(extra=extra), mock.patch.object(
                    tempfile, "gettempdir", side_effect=AssertionError("temp base was resolved")) as resolve:
                code, out, err = self.install("--client", "claude", "--uninstall", *extra)
                resolve.assert_not_called()
                self.assertEqual((code, err), (0, ""))
                self.assertNotIn(str(folder), out)
                self.assertEqual(tree_state(folder.parent), before)
        self.assertEqual(self.config("claude"), {})
        for client, config in other_configs.items():
            self.assertEqual(self.config(client), config)

    def test_uninstall_keeps_hook_temp_if_another_clients_hook_file_is_unreadable(self):
        folder = self.seed_hook_temp()
        (self.home / CONFIG["codex"]).mkdir(parents=True)
        before = tree_state(folder.parent)
        with mock.patch.object(tempfile, "gettempdir",
                               side_effect=AssertionError("temp base was resolved")) as resolve:
            code, out, err = self.install("--client", "claude", "--uninstall")
        resolve.assert_not_called()
        self.assertEqual((code, err), (0, ""))
        self.assertNotIn(str(folder), out)
        self.assertEqual(tree_state(folder.parent), before)

    def test_uninstall_with_refused_or_failed_client_ignores_hook_temp(self):
        folder = self.seed_hook_temp()
        codex = self.home / CONFIG["codex"]
        before = tree_state(folder.parent)
        args = ("--client", "claude", "--client", "codex", "--uninstall", "--per-client")
        for failure in ("planning", "publishing"):
            with self.subTest(failure=failure):
                self.assertEqual(self.install("--client", "claude")[0], 0)
                if failure == "planning":
                    self.write(CONFIG["codex"], "{broken", self.home)
                    code, out, err = self.install(*args, "--dry-run")
                    self.assertEqual(code, 2, err)
                    self.assertNotIn(str(folder), out)
                    self.assertEqual(tree_state(folder.parent), before)
                else:
                    def refuse_codex(path):
                        if path == codex:
                            raise OSError("disk full")
                    install_hooks.BEFORE_PUBLISH = refuse_codex
                code, out, err = self.install(*args)
                self.assertEqual(code, 2, err)
                self.assertIn("refused [codex]:", err)
                self.assertFalse((self.scripts / "installed.json").exists())
                self.assertNotIn(str(folder), out)
                self.assertEqual(tree_state(folder.parent), before)
                codex.unlink(missing_ok=True)

    def test_rolled_back_uninstall_ignores_hook_temp(self):
        folder = self.seed_hook_temp()
        self.assertEqual(self.install("--client", "claude")[0], 0)
        before = self.contents()
        temp_before = tree_state(folder.parent)

        def refuse_script(path):
            if path.name == "guard_git_policy.py":
                raise OSError("disk full")

        install_hooks.BEFORE_PUBLISH = refuse_script
        code, out, err = self.install("--client", "claude", "--uninstall")
        self.assertEqual(code, 2, err)
        self.assertIn("earlier changes rolled back", err)
        self.assertEqual(self.contents(), before)
        self.assertNotIn(str(folder), out)
        self.assertEqual(tree_state(folder.parent), temp_before)

    def test_interrupted_uninstall_ignores_hook_temp(self):
        folder = self.seed_hook_temp()
        self.assertEqual(self.install("--client", "claude")[0], 0)
        before = self.contents()
        temp_before = tree_state(folder.parent)
        result = self.run_boundary(
            "unlink", "guard_git_policy.py", "--client", "claude", "--uninstall",
            own_profile=True, env=dict(os.environ, HOME=str(self.home), TMPDIR=str(folder.parent)))
        self.assertEqual(result.returncode, 143, result.stderr)
        self.assertIn("interrupted by signal 15 (earlier changes rolled back)", result.stderr)
        self.assertEqual(self.contents(), before)
        self.assertNotIn(str(folder), result.stdout)
        self.assertEqual(tree_state(folder.parent), temp_before)

    def test_uninstall_retries_hook_temp_cleanup_without_a_manifest(self):
        folder = self.seed_hook_temp()
        self.assertEqual(list(self.home.iterdir()), [])
        code, out, err = self.install("--client", "all", "--uninstall")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(f"{folder}: remove (hook temporary files)\n", out)
        for extra in (("--dry-run",), ()):
            with self.subTest(extra=extra):
                code, out, err = self.install("--client", "all", "--uninstall", *extra)
                self.assertEqual((code, err), (0, ""))
                self.assertNotIn(str(folder), out)
                self.assertEqual(list(folder.parent.iterdir()), [])

    def test_install_ignores_hook_temp_in_all_modes(self):
        folder = self.seed_hook_temp()
        before = tree_state(folder.parent)
        for flags in (("--dry-run",), ("--per-client", "--dry-run"), ("--per-client",), ()):
            with self.subTest(flags=flags):
                code, out, err = self.install("--client", "all", *flags)
                self.assertEqual((code, err), (0, ""))
                self.assertNotIn(str(folder), out)
                self.assertEqual(tree_state(folder.parent), before)

    def test_hook_temp_removal_errors_are_reported_without_failing_uninstall(self):
        folder = self.seed_hook_temp()
        self.assertEqual(self.install("--client", "claude")[0], 0)
        code, dry, err = self.install("--client", "claude", "--uninstall", "--dry-run")
        self.assertEqual((code, err), (0, ""))
        unlink, rmdir = os.unlink, os.rmdir

        def busy_file(path, *, dir_fd=None):
            if path == "scratch-session":
                raise PermissionError(errno.EACCES, "Permission denied")
            return unlink(path, dir_fd=dir_fd)

        def busy_folder(path, *, dir_fd=None):
            if path == "precompact":
                raise PermissionError(errno.EACCES, "Permission denied")
            return rmdir(path, dir_fd=dir_fd)

        with mock.patch.object(os, "unlink", side_effect=busy_file):
            with mock.patch.object(os, "rmdir", side_effect=busy_folder):
                code, out, err = self.install("--client", "claude", "--uninstall")
        self.assertEqual(code, 0, err)
        self.assertEqual(out, dry.replace("would ", ""))
        for name in ("scratch-session", "precompact"):
            self.assertIn(f"could not remove {folder / name}: Permission denied; left in place\n", err)
        self.assertFalse((self.scripts / "installed.json").exists())
        self.assertCountEqual([path.name for path in folder.iterdir()], ["scratch-session", "precompact"])

    def test_cleanup_leaves_replacement_directory_in_place(self):
        folder = hook_io.private_dir(str(self.tmp))
        registry = self.write("scratch-original", "", folder)
        opened = self.tmp / "opened"
        unlink = os.unlink

        def replace_after_unlink(name, *, dir_fd):
            unlink(name, dir_fd=dir_fd)
            if name == registry.name:
                folder.rename(opened)
                folder.mkdir(mode=0o700)

        stderr = io.StringIO()
        with mock.patch.object(os, "unlink", side_effect=replace_after_unlink), \
                redirect_stdout(io.StringIO()), redirect_stderr(stderr):
            install_hooks.cleanup_hook_temp(str(folder.parent))
        self.assertEqual(stderr.getvalue(), f"could not remove {folder}: directory changed; left in place\n")
        self.assertEqual(list(folder.iterdir()), [])
        self.assertEqual(list(opened.iterdir()), [])

    def test_cleanup_lists_the_open_directory_after_its_path_is_replaced(self):
        folder = hook_io.private_dir(str(self.tmp))
        registry = self.write("scratch-original", "", folder)
        opened = self.tmp / "opened"
        replacement = self.tmp / "replacement"
        self.write("scratch-other", "replacement", replacement)
        before = tree_state(replacement)
        check = hook_io._check_private_stat

        def replace_after_check(path, st, directory):
            checked = check(path, st, directory)
            if path == folder.name:
                folder.rename(opened)
                replacement.rename(folder)
            return checked

        with mock.patch.object(hook_io, "_check_private_stat", side_effect=replace_after_check), \
                redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            install_hooks.cleanup_hook_temp(str(folder.parent))
        self.assertTrue(opened.is_dir())
        self.assertFalse((opened / registry.name).exists())
        self.assertEqual(tree_state(folder), before)

    def test_hook_temp_inspection_errors_use_dry_run_wording(self):
        folder = self.seed_hook_temp()
        entry = folder / "scratch-session"
        args = ("--client", "all", "--uninstall")
        stat_path = os.stat

        def cannot_check(name, **kwargs):
            if name == entry.name and kwargs.get("dir_fd") is not None:
                raise PermissionError(errno.EACCES, "Permission denied")
            return stat_path(name, **kwargs)

        before = tree_state(folder.parent)
        with mock.patch.object(os, "stat", side_effect=cannot_check):
            code, dry, err = self.install(*args, "--dry-run")
            self.assertEqual(code, 0, err)
            self.assertEqual(err, f"cannot check {entry}: Permission denied; would be left in place\n")
            self.assertEqual(tree_state(folder.parent), before)
            code, out, err = self.install(*args)
        self.assertEqual(code, 0, err)
        self.assertEqual(err, f"could not remove {entry}: Permission denied; left in place\n")
        self.assertEqual(out, dry.replace("would ", ""))
        self.assertEqual(list(folder.iterdir()), [entry])

    def test_hook_temp_summary_escapes_names_for_ascii_stdout(self):
        folder = self.seed_hook_temp()
        base = self.tmp / "café"
        folder.parent.rename(base)
        folder = base / folder.name
        display = str(folder).replace("é", r"\xe9")
        kept = [self.write(name, "keep", folder) for name in ("café.txt", "escape\x1b.txt", "line\nbreak.txt")]
        names = ", ".join((r"caf\xe9.txt", ascii(kept[1].name), ascii(kept[2].name)))

        def summary(dry_run=False):
            with io.TextIOWrapper(io.BytesIO(), encoding="ascii") as out:
                with redirect_stdout(out):
                    install_hooks.cleanup_hook_temp(str(base), dry_run=dry_run)
                out.flush()
                return out.buffer.getvalue().decode("ascii")

        for dry_run in (True, False):
            with self.subTest(dry_run=dry_run):
                prefix = "would " if dry_run else ""
                self.assertEqual(summary(dry_run),
                                 f"{display}: {prefix}update (hook temporary files removed; "
                                 f"kept 3 other entries: {names})\n")
        self.assertCountEqual(folder.iterdir(), kept)
        for path in kept:
            self.assertEqual(path.read_text(), "keep")
        folder.chmod(0o755)
        self.assertTrue(summary().startswith(f"{display}: unchanged ("))
        self.assertCountEqual(folder.iterdir(), kept)
        folder.chmod(0o700)
        for path in kept:
            path.unlink()
        self.assertEqual(summary(), f"{display}: remove (hook temporary files)\n")
        self.assertFalse(folder.exists())

    def test_cleanup_removes_hook_temp_with_stdout_closed(self):
        folder = self.seed_hook_temp()
        with mock.patch.object(sys, "stdout", None):
            install_hooks.cleanup_hook_temp(str(folder.parent))
        self.assertEqual(list(folder.parent.iterdir()), [])

    def test_uninstall_exits_successfully_with_stdout_closed(self):
        folder = self.seed_hook_temp()
        code, _, err = self.install("--client", "claude")
        self.assertEqual((code, err), (0, ""))
        wrapper = (
            "import sys\n"
            f"sys.path.insert(0, {str(HOOKS)!r})\n"
            "import install_hooks\n"
            f"install_hooks.account_home = lambda: {str(self.home)!r}\n"
            "sys.exit(install_hooks.main())\n"
        )
        result = subprocess.run(
            ["/bin/sh", "-c", 'exec "$@" >&-', "uninstall", sys.executable, "-B", "-c", wrapper,
             "--client", "claude", "--uninstall"],
            env=dict(os.environ, HOME=str(self.home), TMPDIR=str(folder.parent)),
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((result.stdout, result.stderr), ("", ""))
        self.assertEqual(list(folder.parent.iterdir()), [])

    def test_cleanup_rejects_missing_or_relative_temp_base(self):
        with mock.patch.object(hook_io, "private_path", side_effect=AssertionError("invalid temp base used")):
            for base in (None, "", "relative/path"):
                with self.subTest(base=base):
                    with self.assertRaises(ValueError):
                        install_hooks.cleanup_hook_temp(base)

    def test_cleanup_removes_the_files_written_by_the_hooks(self):
        base = self.tmp / "hooks-output"
        base.mkdir()
        workspace = self.tmp / "workspace"
        workspace.mkdir()
        git(workspace, "init", "-q")
        env = dict(os.environ, HOME=str(self.home), TMPDIR=str(base))
        snapshot = run_hook("precompact_snapshot.py", "claude",
                            {"session_id": "snapshot", "cwd": str(workspace)}, env)
        self.assertEqual(snapshot.returncode, 0, snapshot.stderr)
        created = run_hook("check_scratch_cleanup.py", "claude", {}, env, command=[
            sys.executable, "-B", str(SCRIPTS / "check_scratch_cleanup.py"), "--new-registry"])
        self.assertEqual(created.returncode, 0, created.stderr)
        registry = Path(created.stdout.strip())
        scratch = self.write("scratch-file.txt", "test content")
        registry.write_text(f"{scratch}\n")
        stop = run_hook("check_scratch_cleanup.py", "claude",
                        {"session_id": "stop", "cwd": str(workspace)},
                        dict(env, GONZALES_SCRATCH_REGISTRY=str(registry)))
        self.assertEqual((stop.returncode, json.loads(stop.stdout)["decision"]), (0, "block"))
        folder = registry.parent
        self.assertEqual(len([file for file in folder.rglob("*") if file.is_file()]), 3)
        out = io.StringIO()
        with redirect_stdout(out):
            install_hooks.cleanup_hook_temp(str(base))
        self.assertEqual(out.getvalue(), f"{folder}: remove (hook temporary files)\n")
        self.assertEqual(list(base.iterdir()), [])
        self.assertEqual(scratch.read_text(), "test content")

    def test_dry_run_changes_nothing_and_hides_private_settings(self):
        for client in CLIENTS:
            self.seed_third_party(client)
        before = tree_state(self.home)
        code, out, _ = self.install("--client", "all", "--dry-run")
        self.assertEqual(code, 0)
        self.assertEqual(tree_state(self.home), before)
        self.assertIn("would create", out)
        self.assertIn("would update", out)
        self.assertNotIn("secret-token-check", out)
        self.assertNotIn("opus", out)

    def test_malformed_json_is_refused_without_changes(self):
        for bad in ("{not json", '{"hooks": []}', '{"a": 1, "a": 2}', "[]"):
            with self.subTest(bad=bad):
                path = self.home / CONFIG["claude"]
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(bad)
                before = tree_state(self.home)
                code, _, err = self.install("--client", "claude", "--client", "codex")
                self.assertEqual(code, 2)
                self.assertIn("refused", err)
                self.assertEqual(tree_state(self.home), before)

    def test_symlink_and_hard_link_targets_are_refused(self):
        real = self.tmp / "dotfiles/settings.json"
        real.parent.mkdir()
        real.write_text("{}")
        (self.home / ".claude").mkdir()
        (self.home / CONFIG["claude"]).symlink_to(real)
        code, _, err = self.install("--client", "claude")
        self.assertEqual(code, 2)
        self.assertIn("symlink", err)
        (self.home / CONFIG["claude"]).unlink()
        os.link(real, self.home / CONFIG["claude"])
        code, _, err = self.install("--client", "claude")
        self.assertEqual(code, 2)
        self.assertIn("hard link", err)
        self.assertEqual(real.read_text(), "{}")
        self.assertFalse(self.scripts.exists())

    def test_symlinked_parent_folder_is_refused(self):
        (self.tmp / "elsewhere").mkdir()
        (self.home / ".codex").symlink_to(self.tmp / "elsewhere")
        code, _, err = self.install("--client", "codex")
        self.assertEqual(code, 2)
        self.assertIn("symlink", err)
        self.assertEqual(list((self.tmp / "elsewhere").iterdir()), [])

    def test_non_regular_target_is_refused(self):
        (self.home / CONFIG["antigravity"]).mkdir(parents=True)
        code, _, err = self.install("--client", "antigravity")
        self.assertEqual(code, 2)
        self.assertIn("not a regular file", err)

    def test_concurrent_modification_is_refused(self):
        path = self.seed_third_party("claude")
        concurrent = b'{"edited": "by someone else"}\n'

        def intruder(target):
            if target == path:
                path.write_bytes(concurrent)

        install_hooks.BEFORE_PUBLISH = intruder
        code, _, err = self.install("--client", "claude")
        self.assertEqual(code, 2)
        self.assertIn("changed while", err)
        self.assertEqual(path.read_bytes(), concurrent)
        self.assertFalse((self.scripts / "scripts/guard_git_policy.py").exists(),
                         "scripts created by the failed run are rolled back")

    def test_claude_attribution_is_emptied_without_overriding_user_values(self):
        code, out, _ = self.install("--client", "claude", "--empty-claude-attribution")
        self.assertEqual(code, 0)
        self.assertEqual(self.config("claude")["attribution"], {"commit": "", "pr": ""})
        path = self.home / CONFIG["claude"]
        doc = self.config("claude")
        doc["attribution"] = {"commit": "Signed by Felipe"}
        path.write_text(json.dumps(doc))
        code, out, _ = self.install("--client", "claude", "--empty-claude-attribution")
        self.assertEqual(self.config("claude")["attribution"], {"commit": "Signed by Felipe", "pr": ""})
        self.assertIn("kept existing attribution.commit", out)

    def test_disabled_managed_hook_stays_disabled_after_update(self):
        self.install("--client", "antigravity", "--client", "kiro")
        path = self.home / CONFIG["antigravity"]
        doc = json.loads(path.read_text())
        doc["gonzales-harness-check-scratch-cleanup"]["enabled"] = False
        path.write_text(json.dumps(doc))
        self.install("--client", "antigravity")
        self.assertIs(json.loads(path.read_text())["gonzales-harness-check-scratch-cleanup"]["enabled"], False)

    def test_unchanged_user_file_keeps_its_bytes_and_mtime(self):
        for client in ("claude", "codex", "antigravity"):
            self.seed_third_party(client)
        claude = self.home / CONFIG["claude"]
        doc = json.loads(claude.read_text())
        doc["hooks"]["Stop"] = []
        claude.write_text(json.dumps(doc, indent=4))
        before = tree_state(self.home)
        code, out, _ = self.install("--client", "all", "--uninstall")
        self.assertEqual(code, 0)
        self.assertEqual(tree_state(self.home), before)
        self.assertNotIn("would", out)

    def contents(self):
        """Paths and bytes under HOME (mtimes may change when a rollback restores a file)."""
        return {k: v[:2] for k, v in tree_state(self.home).items()}

    def test_failure_on_second_client_rolls_back_scripts_and_first_client(self):
        for client in ("claude", "codex"):
            self.seed_third_party(client)
        stale = self.scripts / "scripts/guard_git_policy.py"
        stale.parent.mkdir(parents=True)
        stale.write_text("# older published version\n")
        # An earlier install records itself; without it the old script is not ours.
        (self.scripts / "installed.json").write_text(json.dumps({"clients": {"claude": [
            "guard_git_policy", "validate_diagram_output", "precompact_snapshot",
            "check_scratch_cleanup"]}}))
        before = self.contents()
        codex = self.home / CONFIG["codex"]
        for failure in (OSError("disk full"), install_hooks.Refusal("simulated refusal")):
            with self.subTest(failure=type(failure).__name__):
                def explode(target, failure=failure):
                    if target == codex:
                        raise failure
                install_hooks.BEFORE_PUBLISH = explode
                code, _, err = self.install("--client", "claude", "--client", "codex")
                self.assertEqual(code, 2)
                self.assertIn("rolled back", err)
                self.assertEqual(self.contents(), before)

    # -------------------------------------------- shared scripts, signals, modes

    def test_hook_publication_honors_umask_and_preserves_existing_script_mode(self):
        original = os.umask(0o077)
        self.addCleanup(os.umask, original)
        code, _, err = self.install("--client", "claude")
        self.assertEqual(code, 0, err)
        script = self.scripts / "scripts/guard_git_policy.py"
        for path, mode in ((self.home / CONFIG["claude"], 0o600),
                           (self.scripts / "lib/hook_io.py", 0o600),
                           (self.scripts / "installed.json", 0o600), (script, 0o700)):
            with self.subTest(path=path):
                self.assertEqual(path.stat().st_mode & 0o777, mode)
        script.write_text("# previous release\n")
        script.chmod(0o700)
        os.umask(0o022)
        code, _, err = self.install("--client", "claude")
        self.assertEqual(code, 0, err)
        self.assertEqual(script.stat().st_mode & 0o777, 0o700)

    def test_publication_keeps_an_inherited_ignored_hangup(self):
        previous = signal.signal(signal.SIGHUP, signal.SIG_IGN)
        self.addCleanup(signal.signal, signal.SIGHUP, previous)
        install_hooks.BEFORE_PUBLISH = lambda _path: os.kill(os.getpid(), signal.SIGHUP)
        code, _, err = self.install("--client", "claude")
        self.assertEqual(code, 0, err)
        self.assertTrue((self.home / CONFIG["claude"]).is_file())
        self.assertEqual(signal.getsignal(signal.SIGHUP), signal.SIG_IGN)

    def test_foreign_hook_scripts_without_a_manifest_are_refused_before_any_write(self):
        foreign = self.scripts / "lib/hook_io.py"
        foreign.parent.mkdir(parents=True)
        foreign.write_bytes(b"# someone else's library\n")
        before = tree_state(self.home)
        for extra in ((), ("--per-client",), ("--dry-run",), ("--per-client", "--dry-run")):
            with self.subTest(extra=extra):
                code, _, err = self.install("--client", "all", *extra)
                self.assertEqual(code, 2)
                self.assertIn("lib/hook_io.py differs from hooks/lib/hook_io.py and no installed.json",
                              err)
                self.assertEqual(tree_state(self.home), before)
        # Uninstall without evidence of ownership keeps the foreign file.
        code, _, err = self.install("--client", "all", "--uninstall")
        self.assertEqual(code, 0, err)
        self.assertEqual(foreign.read_bytes(), b"# someone else's library\n")

    def test_identical_copies_are_adopted_and_recorded_updates_still_apply(self):
        for rel, source, _mode in install_hooks.script_sources():
            path = self.scripts / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(source.read_bytes())
        code, out, err = self.install("--client", "codex")
        self.assertEqual(code, 0, err)
        self.assertIn("lib/hook_io.py: unchanged (hook script)", out)
        self.assertEqual(list(json.loads((self.scripts / "installed.json").read_text())["clients"]),
                         ["codex"])
        stale = self.scripts / "scripts/guard_git_policy.py"
        stale.write_text("# older published version\n")
        code, out, err = self.install("--client", "codex")
        self.assertEqual(code, 0, err)
        self.assertIn("scripts/guard_git_policy.py: update (hook script)", out)
        self.assertEqual(stale.read_bytes(), (SCRIPTS / "guard_git_policy.py").read_bytes())

    def test_uninstall_without_manifest_removes_only_identical_copies(self):
        for rel, source, _mode in install_hooks.script_sources():
            path = self.scripts / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(source.read_bytes())
        edited = self.scripts / "scripts/precompact_snapshot.py"
        edited.write_text("# local edit\n")
        code, _, err = self.install("--client", "all", "--uninstall")
        self.assertEqual(code, 0, err)
        remaining = sorted(str(p.relative_to(self.scripts)) for p in self.scripts.rglob("*.py"))
        self.assertEqual(remaining, ["scripts/precompact_snapshot.py"])

    def test_unwritable_folder_is_refused_in_dry_run_and_real_run(self):
        locked = self.home / ".kiro"
        locked.mkdir()
        locked.chmod(0o555)
        self.addCleanup(locked.chmod, 0o755)
        if os.access(locked, os.W_OK):
            self.skipTest("process privileges bypass folder permissions")
        before = tree_state(self.home)
        for extra in (("--dry-run",), ()):
            with self.subTest(extra=extra):
                code, _, err = self.install("--client", "kiro", *extra)
                self.assertEqual(code, 2)
                self.assertIn(f"{locked} is not writable and searchable; cannot create", err)
                self.assertEqual(tree_state(self.home), before)

    def test_per_client_mode_plans_shared_files_once_and_isolates_failures(self):
        bad = self.home / CONFIG["codex"]
        bad.parent.mkdir(parents=True)
        bad.write_text("{not json")
        locked = self.home / ".kiro"
        locked.mkdir()
        locked.chmod(0o555)
        self.addCleanup(locked.chmod, 0o755)
        before = tree_state(self.home)
        code, out, err = self.install("--client", "all", "--per-client", "--dry-run")
        self.assertEqual(code, 2)
        self.assertEqual(tree_state(self.home), before)
        self.assertEqual(out.count("lib/hook_io.py: would create"), 1)
        self.assertEqual(out.count("installed.json: would create"), 1)
        self.assertIn("refused [codex]: ", err)
        self.assertIn("malformed JSON", err)
        if not os.access(locked, os.W_OK):
            self.assertIn("refused [kiro]: ", err)
        self.assertNotIn("refused [claude]", err)
        dry = out

        code, out, err = self.install("--client", "all", "--per-client")
        self.assertEqual(code, 2)
        self.assertEqual(out, dry.replace("would ", ""))
        self.assertEqual(bad.read_text(), "{not json")
        manifest = json.loads((self.scripts / "installed.json").read_text())
        expected = ["claude", "antigravity"] if not os.access(locked, os.W_OK) else \
            ["claude", "kiro", "antigravity"]
        self.assertEqual(list(manifest["clients"]), expected)
        self.assertTrue(self.managed_commands("claude", "PreToolUse"))

    def test_failed_retry_keeps_prior_registration(self):
        args = ("--client", "claude", "--client", "codex", "--per-client")
        self.assertEqual(self.install(*args)[0], 0)
        manifest = self.scripts / "installed.json"
        before = json.loads(manifest.read_text())["clients"]
        self.assertEqual(set(before), {"claude", "codex"})
        bad = self.home / CONFIG["codex"]
        bad.write_bytes(b"{broken")
        code, _, err = self.install(*args)
        self.assertEqual(code, 2)
        self.assertIn("refused [codex]", err)
        self.assertEqual(bad.read_bytes(), b"{broken")
        self.assertEqual(json.loads(manifest.read_text())["clients"], before)

    def test_per_client_publish_failure_restores_only_that_client(self):
        codex = self.home / CONFIG["codex"]

        def explode(target):
            if target == codex:
                raise OSError("disk full")
        install_hooks.BEFORE_PUBLISH = explode
        code, _, err = self.install("--client", "claude", "--client", "codex", "--per-client")
        self.assertEqual(code, 2)
        self.assertIn("refused [codex]: disk full", err)
        self.assertFalse(codex.exists())
        self.assertEqual(list(json.loads((self.scripts / "installed.json").read_text())["clients"]),
                         ["claude"])
        install_hooks.BEFORE_PUBLISH = lambda target: (_ for _ in ()).throw(OSError("full"))
        before = tree_state(self.home)
        code, _, err = self.install("--client", "codex", "--client", "kiro", "--per-client")
        self.assertEqual(code, 2)
        self.assertIn("rolled back", err)
        self.assertEqual({k: v[:2] for k, v in tree_state(self.home).items()},
                         {k: v[:2] for k, v in before.items()})

    def test_termination_signal_while_publishing_leaves_no_temp_and_rolls_back(self):
        for client in ("claude", "codex"):
            self.seed_third_party(client)
        before = self.contents()
        runner = self.tmp / "runner.py"
        runner.write_text(
            "import os, signal, sys\n"
            "signal.signal(signal.SIGHUP, signal.SIG_DFL)\n"
            f"sys.path.insert(0, {str(HOOKS)!r})\n"
            "import install_hooks\n"
            f"target = {str(self.home / CONFIG['codex'])!r}\n"
            "def stop(path):\n"
            "    if str(path) == target:\n"
            "        assert any(p.endswith('.tmp') for p in os.listdir(os.path.dirname(target)))\n"
            "        os.kill(os.getpid(), int(sys.argv[1]))\n"
            "install_hooks.BEFORE_PUBLISH = stop\n"
            "sys.exit(install_hooks.main(sys.argv[2:]))\n")
        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            for extra in ((), ("--per-client",)):
                with self.subTest(sig=sig.name, extra=extra):
                    result = subprocess.run(
                        [sys.executable, "-B", str(runner), str(int(sig)), "--home", str(self.home),
                         "--client", "claude", "--client", "codex", *extra],
                        env=dict(os.environ, HOME=str(self.home), TMPDIR=str(self.tmp_base)),
                        capture_output=True, text=True, timeout=60)
                    self.assertEqual(result.returncode, 128 + sig, result.stderr)
                    self.assertIn(f"interrupted by signal {int(sig)} (earlier changes rolled back)",
                                  result.stderr)
                    self.assertEqual(self.contents(), before)
                    self.assertEqual([p for p in self.home.rglob("*") if p.name.endswith(".tmp")], [])
        code, _, err = self.install("--client", "claude", "--client", "codex")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.install("--client", "claude", "--client", "codex")[1].count("unchanged"),
                         len(install_hooks.script_sources()) + 3)

    # ------------------------------------------- signals at mutation boundaries

    def boundary_runner(self, own_profile=False):
        """A real process: the AT_MUTATION seam sends SIGTERM to itself right after
        the named mutation, optionally after editing the target first."""
        runner = self.tmp / "boundary.py"
        account_override = f"install_hooks.account_home = lambda: {str(self.home)!r}\n" if own_profile else ""
        runner.write_text(
            "import os, signal, sys\n"
            f"sys.path.insert(0, {str(HOOKS)!r})\n"
            f"sys.path.insert(0, {str(ROOT / 'scripts')!r})\n"
            f"import install_hooks, install_agents\n{account_override}"
            "kind, name, edit, module = sys.argv[1:5]\n"
            "def seam(k, path):\n"
            "    base = os.path.basename(str(path))\n"
            "    if k == kind and (base == name or base.startswith('.' + name + '.')):\n"
            "        if edit == 'edit':\n"
            "            with open(path, 'a') as handle:\n"
            "                handle.write('\\n')\n"
            "        os.kill(os.getpid(), signal.SIGTERM)\n"
            "install_hooks.AT_MUTATION = seam\n"
            "main = install_agents.main if module == 'agents' else install_hooks.main\n"
            "sys.exit(main(sys.argv[5:]))\n")
        return runner

    def run_boundary(self, kind, name, *args, edit="", module="hooks", own_profile=False, env=None):
        env = dict(os.environ if env is None else env, HOME=str(self.home))
        if not pinned_tmpdir(env, self.tmp):
            env["TMPDIR"] = str(self.tmp_base)
        return subprocess.run(
            [sys.executable, "-B", str(self.boundary_runner(own_profile)), kind, name, edit or "-", module,
             "--home", str(self.home), *args], capture_output=True, text=True, timeout=60, env=env)

    def temps(self):
        return [p for p in self.home.rglob("*") if p.name.endswith(".tmp")]

    def test_signal_right_after_each_mutation_is_rolled_back_exactly(self):
        self.seed_third_party("claude")
        cases = (
            ("mkstemp", "settings.json", ("--client", "claude")),
            ("replace", "settings.json", ("--client", "claude")),
            ("replace", "hooks.json", ("--client", "claude", "--client", "codex", "--per-client")),
            ("mkstemp", "hooks.json", ("--client", "claude", "--client", "codex", "--per-client")),
            ("mkdir", ".local", ("--client", "kiro")),
            ("replace", "installed.json", ("--client", "antigravity", "--per-client")),
        )
        for kind, name, args in cases:
            with self.subTest(kind=kind, name=name, args=args):
                before = self.contents()
                result = self.run_boundary(kind, name, *args)
                self.assertEqual(result.returncode, 143, result.stderr)
                self.assertIn("interrupted by signal 15 (earlier changes rolled back)", result.stderr)
                self.assertEqual(self.contents(), before)
                self.assertEqual(self.temps(), [])

    def test_signal_right_after_an_unlink_restores_the_file(self):
        self.assertEqual(self.install("--client", "codex")[0], 0)
        before = self.contents()
        result = self.run_boundary("unlink", "guard_git_policy.py", "--client", "codex", "--uninstall")
        self.assertEqual(result.returncode, 143, result.stderr)
        self.assertEqual(self.contents(), before)
        self.assertEqual(self.temps(), [])

    def test_a_later_edit_is_kept_and_reported_after_a_signal(self):
        result = self.run_boundary("replace", "settings.json", "--client", "claude", edit="edit")
        self.assertEqual(result.returncode, 143, result.stderr)
        self.assertIn("settings.json: changed after publish; left as is", result.stderr)
        self.assertTrue((self.home / CONFIG["claude"]).read_text().endswith("\n\n"))
        self.assertFalse((self.scripts / "lib/hook_io.py").exists())
        self.assertEqual(self.temps(), [])

    def test_signal_after_a_subagent_replace_rolls_back_the_agents(self):
        for kind in ("mkstemp", "replace"):
            with self.subTest(kind=kind):
                result = self.run_boundary(kind, "researcher.md", "--client", "claude", module="agents")
                self.assertEqual(result.returncode, 143, result.stderr)
                self.assertEqual(sorted(self.home.rglob("*")), [])

    # ------------------------------------------- manifest ownership and shapes

    def test_foreign_or_invalid_manifests_never_authorize_a_change(self):
        library = self.scripts / "lib/hook_io.py"
        manifests = ('{"owner": "fixture"}', '{"clients": {}}', '{"clients": {"claude": []}}',
                     '{"clients": {"claude": ["guard_git_policy"]}}',
                     '{"clients": {"mystery": []}}', '{"clients": {"mystery": null}}',
                     '{"clients": [], "x": 1}')
        for manifest in manifests:
            for args in (("--client", "claude"), ("--client", "claude", "--dry-run"),
                         ("--client", "all", "--per-client"), ("--client", "claude", "--uninstall")):
                with self.subTest(manifest=manifest, args=args):
                    shutil.rmtree(self.home)
                    library.parent.mkdir(parents=True)
                    library.write_text("# another tool\n")
                    (self.scripts / "installed.json").write_text(manifest)
                    before = tree_state(self.home)
                    code, _, err = self.install(*args)
                    self.assertEqual(code, 2)
                    self.assertIn("installed.json: not a manifest written by this installer", err)
                    self.assertEqual(tree_state(self.home), before)

    def test_manifests_this_installer_wrote_still_allow_upgrades(self):
        self.assertEqual(self.install("--client", "claude", "--client", "kiro")[0], 0)
        stale = self.scripts / "lib/hook_io.py"
        stale.write_text("# older published version\n")
        code, out, err = self.install("--client", "claude")
        self.assertEqual(code, 0, err)
        self.assertIn("lib/hook_io.py: update (hook script)", out)
        self.assertEqual(self.install("--client", "all", "--uninstall")[0], 0)
        self.assertFalse(self.scripts.exists())

    def test_malformed_matcher_or_command_is_a_refusal_for_that_client_only(self):
        handler = {"type": "command", "command": "x"}
        cases = {
            "codex": {"hooks": {"PreToolUse": [{"matcher": ["Bash"], "hooks": [handler]}]}},
            "claude": {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
                {"type": "command", "command": ["python3", "x"]}]}]}},
            "kiro": {"version": "v1", "hooks": [{"name": ["gonzales-harness-guard-git-policy"]}]},
            "antigravity": {"gonzales-harness-guard-git-policy": {"PreToolUse": [
                {"matcher": "run_command", "hooks": [{"type": "command", "command": {"x": 1}}]}]}},
        }
        for bad, doc in cases.items():
            with self.subTest(bad=bad):
                shutil.rmtree(self.home)
                path = self.home / CONFIG[bad]
                path.parent.mkdir(parents=True)
                data = json.dumps(doc).encode()
                path.write_bytes(data)
                code, out, err = self.install("--client", bad)
                self.assertEqual(code, 2)
                self.assertIn(f"refused: ~/{CONFIG[bad]}: ", err)
                others = [c for c in CLIENTS if c != bad]
                for extra in (("--dry-run",), ()):
                    args = ["--per-client"] + [a for c in CLIENTS for a in ("--client", c)]
                    code, out, err = self.install(*args, *extra)
                    self.assertEqual(code, 2)
                    self.assertIn(f"refused [{bad}]: ~/{CONFIG[bad]}: ", err)
                    self.assertNotIn("Traceback", err)
                self.assertEqual(path.read_bytes(), data)
                manifest = json.loads((self.scripts / "installed.json").read_text())
                self.assertEqual(sorted(manifest["clients"]), sorted(others))

    def test_temp_file_is_written_before_the_final_check(self):
        path = self.seed_third_party("claude")
        seen = []

        def spy(target):
            if target == path:
                seen.extend(p.name for p in path.parent.iterdir() if p.name.endswith(".tmp"))

        install_hooks.BEFORE_PUBLISH = spy
        code, _, err = self.install("--client", "claude")
        self.assertEqual(code, 0, err)
        self.assertEqual(len(seen), 1)
        self.assertEqual([p for p in path.parent.iterdir() if p.name.endswith(".tmp")], [])

    def test_symlink_anywhere_above_home_or_scripts_dir_is_refused(self):
        real = self.tmp / "real"
        (real / "home").mkdir(parents=True)
        (self.tmp / "alias").symlink_to(real)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = install_hooks.main(["--home", str(self.tmp / "alias/home"), "--client", "claude"])
        self.assertEqual(code, 2)
        self.assertIn("symlink", err.getvalue())
        self.assertEqual(list((real / "home").iterdir()), [])
        with redirect_stdout(out), redirect_stderr(err):
            code = install_hooks.main(["--home", str(self.home), "--client", "claude",
                                       "--scripts-dir", str(self.tmp / "alias/scripts")])
        self.assertEqual(code, 2)
        self.assertFalse((self.home / ".claude").exists())
        self.assertFalse((real / "scripts").exists())

    def test_third_party_hook_with_same_script_name_is_never_owned(self):
        lookalikes = [
            {"type": "command", "command": "python3 -B /opt/other/scripts/guard_git_policy.py --client claude"},
            {"type": "command", "command": "python3 -B " + str(self.scripts / "scripts/guard_git_policy.py")
             + " --client claude --strict"},
        ]
        path = self.home / CONFIG["claude"]
        path.parent.mkdir(parents=True)
        doc = {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": lookalikes}]}}
        path.write_text(json.dumps(doc))
        self.assertEqual(self.install("--client", "claude")[0], 0)
        self.assertEqual(self.config("claude")["hooks"]["PreToolUse"][0], doc["hooks"]["PreToolUse"][0])
        self.assertEqual(self.install("--client", "claude", "--uninstall")[0], 0)
        self.assertEqual(self.config("claude"), doc)

    def test_project_scope_keeps_lookalike_project_hooks(self):
        project = self.tmp / "project"
        lookalike = {"type": "command",
                     "command": 'python3 -B "$CLAUDE_PROJECT_DIR/vendor/hooks/scripts/guard_git_policy.py" --client claude'}
        path = self.write(".claude/settings.json", json.dumps(
            {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [lookalike]}]}}), project)
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(install_hooks.main(["--client", "claude", "--project", str(project)]), 0)
            self.assertEqual(install_hooks.main(["--client", "claude", "--project", str(project),
                                                 "--uninstall"]), 0)
        self.assertEqual(json.loads(path.read_text()),
                         {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [lookalike]}]}})

    def test_unchanged_target_is_revalidated_before_the_run_ends(self):
        self.install("--client", "claude", "--client", "codex")
        stale = self.scripts / "scripts/guard_git_policy.py"
        stale.write_text("# old\n")
        codex = self.home / CONFIG["codex"]
        edit = b'{"edited": "concurrently"}\n'

        def intruder(target):
            if target == codex:
                codex.write_bytes(edit)

        install_hooks.BEFORE_PUBLISH = intruder
        code, _, err = self.install("--client", "claude", "--client", "codex")
        self.assertEqual(code, 2)
        self.assertIn("changed while", err)
        self.assertEqual(codex.read_bytes(), edit)
        self.assertEqual(stale.read_text(), "# old\n", "the updated script is rolled back")

    def test_rollback_keeps_later_edits_and_reports_them(self):
        for client in ("claude", "codex"):
            self.seed_third_party(client)
        claude, codex = self.home / CONFIG["claude"], self.home / CONFIG["codex"]
        edit = b'{"user": "edited after publish"}\n'

        def intruder(target):
            if target == codex:
                claude.write_bytes(edit)
                raise OSError("disk full")

        install_hooks.BEFORE_PUBLISH = intruder
        code, _, err = self.install("--client", "claude", "--client", "codex")
        self.assertEqual(code, 2)
        self.assertEqual(claude.read_bytes(), edit, "a later edit is never overwritten")
        self.assertIn("changed after", err)
        self.assertIn("~/.claude/settings.json", err)
        self.assertFalse((self.scripts / "scripts/guard_git_policy.py").exists(),
                         "restoration continues after a conflict")

    def test_rollback_removes_only_folders_this_run_created(self):
        (self.home / ".local").mkdir()
        claude = self.home / CONFIG["claude"]
        other = self.home / ".local/share/other-tool/data"

        def intruder(target):
            if target == claude:
                other.parent.mkdir(parents=True)
                other.write_text("not ours\n")
                raise OSError("disk full")

        install_hooks.BEFORE_PUBLISH = intruder
        code, _, err = self.install("--client", "claude")
        self.assertEqual(code, 2)
        self.assertFalse((self.home / ".claude").exists(), "the failed target's new folder is removed")
        self.assertFalse((self.home / ".local/share/gonzales-harness").exists())
        self.assertTrue((self.home / ".local").is_dir(), "pre-existing folder kept")
        self.assertEqual(other.read_text(), "not ours\n")

    def test_folder_recreated_by_another_process_is_kept(self):
        claude = self.home / CONFIG["claude"]
        root = self.home / ".local/share/gonzales-harness"

        def intruder(target):
            if target == claude:
                root.rename(root.with_name("moved-harness"))
                root.mkdir()
                raise OSError("disk full")

        install_hooks.BEFORE_PUBLISH = intruder
        code, _, err = self.install("--client", "claude")
        self.assertEqual(code, 2)
        self.assertTrue(root.is_dir(), "a folder with another identity is not ours to remove")
        self.assertIn("could not restore", err)
        self.assertIn(f"{root}: replaced by another process", err)

    def test_generated_command_in_another_event_matcher_or_type_is_not_owned(self):
        command = install_hooks.command_for("claude", "profile", "guard_git_policy", self.scripts,
                                            self.home / CONFIG["claude"])
        foreign = {"hooks": {
            "PreToolUse": [{"matcher": "Bash|Shell", "hooks": [{"type": "command", "command": command}]},
                           {"matcher": "Bash", "hooks": [{"type": "prompt", "command": command}]}],
            "PostToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": command}]}]}}
        path = self.home / CONFIG["claude"]
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(foreign))
        self.assertEqual(self.install("--client", "claude")[0], 0)
        doc = self.config("claude")
        self.assertEqual(doc["hooks"]["PreToolUse"][:2], foreign["hooks"]["PreToolUse"])
        self.assertEqual(doc["hooks"]["PostToolUse"][0], foreign["hooks"]["PostToolUse"][0])
        self.assertEqual(self.install("--client", "claude", "--uninstall")[0], 0)
        self.assertEqual(self.config("claude"), foreign)

    def test_unknown_prefixed_antigravity_key_is_kept(self):
        path = self.home / CONFIG["antigravity"]
        path.parent.mkdir(parents=True)
        mine = {"gonzales-harness-custom": {"Stop": [{"type": "command", "command": "echo mine"}]}}
        path.write_text(json.dumps(mine))
        self.assertEqual(self.install("--client", "antigravity")[0], 0)
        self.assertEqual(json.loads(path.read_text())["gonzales-harness-custom"], mine["gonzales-harness-custom"])
        self.assertEqual(self.install("--client", "antigravity", "--uninstall")[0], 0)
        self.assertEqual(json.loads(path.read_text()), mine)

    def test_colliding_antigravity_key_is_refused(self):
        path = self.home / CONFIG["antigravity"]
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"gonzales-harness-guard-git-policy": {"PreToolUse": [
            {"matcher": "run_command", "hooks": [{"type": "command", "command": "/opt/mine.sh"}]}]}}))
        before = tree_state(self.home)
        code, _, err = self.install("--client", "antigravity")
        self.assertEqual(code, 2)
        self.assertIn("not generated by this installer", err)
        self.assertEqual(tree_state(self.home), before)

    def test_kiro_file_with_unknown_prefixed_name_is_refused(self):
        path = self.home / CONFIG["kiro"]
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"version": "v1", "hooks": [
            {"name": "gonzales-harness-mine", "trigger": "Stop", "action": {"type": "command", "command": "x"}}]}))
        code, _, err = self.install("--client", "kiro")
        self.assertEqual(code, 2)
        self.assertIn("not a gonzales-harness Kiro hook file", err)

    def test_legitimate_update_of_managed_entries_still_works(self):
        self.install("--client", "antigravity", "--client", "kiro")
        agy = self.home / CONFIG["antigravity"]
        doc = json.loads(agy.read_text())
        doc["gonzales-harness-guard-git-policy"]["PreToolUse"][0]["hooks"][0]["timeout"] = 1
        agy.write_text(json.dumps(doc))
        kiro = self.home / CONFIG["kiro"]
        kdoc = json.loads(kiro.read_text())
        kdoc["hooks"][0]["timeout"] = 1
        kiro.write_text(json.dumps(kdoc))
        self.assertEqual(self.install("--client", "antigravity", "--client", "kiro")[0], 0)
        self.assertEqual(json.loads(agy.read_text())["gonzales-harness-guard-git-policy"]["PreToolUse"][0]
                         ["hooks"][0]["timeout"], 30)
        self.assertEqual(json.loads(kiro.read_text())["hooks"][0]["timeout"], 30)

    def test_foreign_file_with_kiro_managed_name_is_refused(self):
        path = self.home / CONFIG["kiro"]
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"version": "v1", "hooks": [{"name": "mine"}]}))
        code, _, err = self.install("--client", "kiro")
        self.assertEqual(code, 2)
        self.assertIn("not a gonzales-harness Kiro hook file", err)


class HookIoDialectTest(unittest.TestCase):
    def parse(self, client, payload):
        return hook_io.parse_event(client, json.dumps(payload))

    def test_shell_command_in_each_dialect(self):
        for client in CLIENTS:
            with self.subTest(client=client):
                event = self.parse(client, shell_payload(client, "git status", "/work"))
                self.assertEqual(event.kind, "shell")
                self.assertEqual(event.command, "git status")
                self.assertEqual(event.event, "PreToolUse")
                self.assertEqual(event.cwd, "/work")
                self.assertEqual(event.file_paths, [])

    def test_write_paths_in_each_dialect(self):
        for client in CLIENTS:
            with self.subTest(client=client):
                event = self.parse(client, write_payload(client, ["docs/a.md"], "/work"))
                self.assertEqual(event.kind, "write")
                self.assertEqual(event.file_paths, ["/work/docs/a.md"])
                self.assertEqual(event.command if client != "codex" else "", "")

    def test_codex_apply_patch_with_many_files_and_a_move(self):
        patch = ("apply_patch <<'EOF'\n*** Begin Patch\n*** Add File: new/created.py\n+print(1)\n"
                 "*** Update File: src/old.py\n*** Move to: src/renamed.py\n@@\n-a\n+b\n"
                 "*** Delete File: gone.txt\n*** Update File: /abs/path/x.md\n@@\n-x\n+y\n"
                 "*** End Patch\nEOF\n")
        event = self.parse("codex", {"hook_event_name": "PreToolUse", "cwd": "/repo",
                                     "tool_name": "apply_patch", "tool_input": {"command": patch}})
        self.assertEqual(event.file_paths, ["/repo/new/created.py", "/repo/src/old.py",
                                            "/repo/src/renamed.py", "/repo/gone.txt", "/abs/path/x.md"])

    def test_antigravity_camel_case_fields(self):
        event = self.parse("antigravity", {"hookEventName": "Stop", "conversationId": "conv-9",
                                           "workspacePaths": ["/ws"], "continuationActive": True})
        self.assertEqual((event.event, event.session_id, event.cwd, event.stop_active),
                         ("Stop", "conv-9", "/ws", True))
        edit = self.parse("antigravity", {"hookEventName": "PreToolUse", "cwd": "/ws", "toolCall": {
            "name": "edit_file", "args": {"Path": "a.txt", "Target": "x", "Replacement": "y"}}})
        self.assertEqual(edit.file_paths, ["/ws/a.txt"])

    def test_claude_stop_flag_and_multiedit(self):
        stop = self.parse("claude", {"hook_event_name": "Stop", "session_id": "abc",
                                     "stop_hook_active": True, "cwd": "/w"})
        self.assertTrue(stop.stop_active)
        edit = self.parse("claude", {"hook_event_name": "PreToolUse", "cwd": "/w", "tool_name": "MultiEdit",
                                     "tool_input": {"file_path": "/w/f.py", "edits": []}})
        self.assertEqual(edit.file_paths, ["/w/f.py"])
        notebook = self.parse("claude", {"hook_event_name": "PreToolUse", "cwd": "/w",
                                         "tool_name": "NotebookEdit",
                                         "tool_input": {"notebook_path": "n.ipynb"}})
        self.assertEqual(notebook.file_paths, ["/w/n.ipynb"])

    def test_output_contracts(self):
        event = lambda client, name: self.parse(client, {"hook_event_name": name, "hookEventName": name})
        ask = hook_io.pre_tool_decision(event("claude", "PreToolUse"), "ask", "why")
        self.assertEqual(json.loads(ask.stdout)["hookSpecificOutput"]["permissionDecision"], "ask")
        codex = hook_io.pre_tool_decision(event("codex", "PreToolUse"), "ask", "why")
        self.assertEqual(codex.exit_code, 2)
        self.assertIn("cannot ask", codex.stderr)
        agy = hook_io.pre_tool_decision(event("antigravity", "PreToolUse"), "deny", "why")
        self.assertEqual(json.loads(agy.stdout), {"decision": "deny", "reason": "why"})
        self.assertEqual(json.loads(hook_io.noop(event("antigravity", "PreToolUse")).stdout),
                         {"decision": "allow"})
        post = hook_io.post_tool_feedback(event("antigravity", "PostToolUse"), "bad")
        self.assertEqual((post.stdout, post.stderr), ("{}", "bad"))
        self.assertEqual(hook_io.post_tool_feedback(event("kiro", "PostToolUse"), "bad").exit_code, 1)
        self.assertEqual(json.loads(hook_io.noop(event("codex", "Stop")).stdout), {})
        self.assertEqual(json.loads(hook_io.stop_continue(event("antigravity", "Stop"), "r").stdout),
                         {"decision": "continue", "reason": "r"})

    def test_kiro_v3_builtin_tools_are_classified(self):
        for tool in ("execute_bash", "execute_pwsh", "shell"):
            with self.subTest(tool=tool):
                event = self.parse("kiro", {"hook_event_name": "PreToolUse", "cwd": "/w",
                                            "tool_name": tool, "tool_input": {"command": "git status"}})
                self.assertEqual((event.kind, event.command), ("shell", "git status"))
        for tool in ("fs_write", "fs_append", "str_replace", "delete_file", "write"):
            with self.subTest(tool=tool):
                event = self.parse("kiro", {"hook_event_name": "PreToolUse", "cwd": "/w",
                                            "tool_name": tool, "tool_input": {"path": "a/b.md"}})
                self.assertEqual((event.kind, event.file_paths), ("write", ["/w/a/b.md"]))

    def test_antigravity_ask_is_force_ask(self):
        event = self.parse("antigravity", {"hookEventName": "PreToolUse"})
        out = json.loads(hook_io.pre_tool_decision(event, "ask", "why").stdout)
        self.assertEqual(out, {"decision": "force_ask", "reason": "why"})

    def test_kiro_stop_continuation_uses_block_decision(self):
        event = self.parse("kiro", {"hook_event_name": "Stop"})
        result = hook_io.stop_continue(event, "clean up")
        self.assertEqual((result.exit_code, json.loads(result.stdout)),
                         (0, {"decision": "block", "reason": "clean up"}))
        self.assertEqual(hook_io.noop(event).stdout, "")

    def test_profile_command_is_shared_with_the_installer(self):
        config = Path("/h/.kiro/hooks/gonzales-harness-profile.json")
        command = hook_io.profile_command(Path("/h/s"), "guard_git_policy", "kiro", "PreToolUse", config)
        self.assertIn('out=$(python3 -B "$s" --client kiro); hook_status=$?', command)
        self.assertNotIn("exec python3", command)
        self.assertIn("s=/h/s/scripts/guard_git_policy.py", command)
        self.assertEqual(install_hooks.command_for("kiro", "profile", "guard_git_policy", Path("/h/s"), config),
                         command)

    def test_invalid_stdin_stays_non_blocking_outside_the_guards(self):
        for script in ("validate_diagram_output.py", "check_scratch_cleanup.py", "precompact_snapshot.py"):
            with self.subTest(script=script):
                result = subprocess.run([sys.executable, "-B", str(SCRIPTS / script), "--client", "claude"],
                                        input="not json", capture_output=True, text=True)
                self.assertEqual((result.returncode, "not JSON" in result.stderr), (1, True))
        wrapper = (f"import sys\nsys.path.insert(0, {str(HOOKS / 'lib')!r})\nimport hook_io\n"
                   "def handle(event, args):\n    raise RuntimeError('handler failure')\n"
                   "sys.exit(hook_io.run(handle, 'Stop', 'Test handler failure'))\n")
        result = subprocess.run([sys.executable, "-B", "-c", wrapper, "--client", "codex"],
                                input="{}", capture_output=True, text=True)
        self.assertEqual((result.returncode, result.stdout, "RuntimeError" in result.stderr), (1, "", True),
                         "a handler error outside the guards keeps its traceback and is not a denial")

    def test_strict_parsing_and_command_reading(self):
        for text, message in (("", "stdin is empty"), (" \n", "stdin is empty"), ("{}", NO_TOOL_NAME),
                              ('{"tool_name": 7}', NO_TOOL_NAME), ('{"tool_name": ""}', NO_TOOL_NAME)):
            with self.subTest(text=text), self.assertRaisesRegex(hook_io.HookInputError, message):
                hook_io.parse_event("claude", text, "PreToolUse", strict=True)
        self.assertEqual(hook_io.parse_event("claude", "", "Stop").tool_name, "")
        commands = [hook_io.read_command(value) for value in ({"command": 7}, {}, {"cmd": ["git", "status"]})]
        self.assertEqual((commands, hook_io.command_text({"command": 7})), ([None, None, "git status"], ""))
        for client in CLIENTS:
            ok = [self.parse(client, tool_payload(client, "Bash", value)).input_ok for value in ({}, ["ls"], "ls", None)]
            self.assertEqual(ok, [True, False, False, False], client)


class PrivateTempDirTest(TempDirTest):
    def test_private_path_does_not_create_folder(self):
        path = hook_io.private_path(str(self.tmp))
        self.assertEqual(path, self.tmp / f"gonzales-harness-{os.getuid()}")
        self.assertFalse(path.exists())

    def test_private_dir_is_created_owner_only(self):
        base = self.tmp / "t"
        base.mkdir()
        path = hook_io.private_dir(str(base))
        st = os.lstat(path)
        self.assertEqual(path, base / f"gonzales-harness-{os.getuid()}")
        self.assertEqual((st.st_uid, st.st_mode & 0o777), (os.getuid(), 0o700))
        self.assertEqual(hook_io.private_dir(str(base)), path)

    def test_unsafe_private_dir_is_rejected(self):
        base = self.tmp / "t"
        base.mkdir()
        target = base / f"gonzales-harness-{os.getuid()}"
        (self.tmp / "elsewhere").mkdir(mode=0o700)
        target.symlink_to(self.tmp / "elsewhere")
        with self.assertRaises(hook_io.UnsafePath):
            hook_io.private_dir(str(base))
        target.unlink()
        target.mkdir(mode=0o755)
        target.chmod(0o755)
        with self.assertRaises(hook_io.UnsafePath):
            hook_io.private_dir(str(base))


class PruneHookFilesTest(TempDirTest):
    def setUp(self):
        super().setUp()
        self.private = hook_io.private_dir(str(self.tmp))
        self.precompact = self.private / "precompact"
        self.precompact.mkdir(mode=0o700)

    def snapshot(self, name, data, days):
        path = self.precompact / f"{name}-20260101T000000Z.json"
        path.write_bytes(data if isinstance(data, bytes) else json.dumps(data).encode())
        return age_file(path, days)

    def test_prune_snapshots_by_age_and_recorded_folder(self):
        repo = self.tmp / "repo"
        repo.mkdir()
        missing = str(self.tmp / "gone")
        link = self.tmp / "unavailable"
        link.symlink_to(missing)
        self.assertEqual(hook_io.RETENTION_DAYS, 14)
        cases = [
            ("old", {"repository": str(repo)}, 14.5, True),
            ("recent", {"repository": str(repo)}, 13.5, False),
            ("future", {"repository": str(repo)}, -15, False),
            ("removed", {"repository": missing}, 1, True),
            ("cwd-removed", {"repository": "", "cwd": missing}, 1, True),
            ("cwd-present", {"repository": "", "cwd": str(repo)}, 1, False),
            ("subfolder-removed", {"repository": str(repo), "cwd": str(repo / "gone")}, 1, False),
            ("parent-removed", {"repository": str(self.tmp / "unmounted" / "gone")}, 1, False),
            ("path-is-file", {"repository": str(self.write("regular", ""))}, 1, False),
            ("dangling-symlink", {"repository": str(link)}, 1, False),
        ]
        snapshots = [(self.snapshot(name, dict(data, folder_present=True), days), remove)
                     for name, data, days, remove in cases]
        unfinished = self.write(".snapshot.x.tmp", json.dumps({"repository": missing, "folder_present": True}),
                                self.precompact)
        snapshots.append((age_file(unfinished, 1), False))
        removed = hook_io.prune_snapshots(self.private, check_recorded_folders=True)
        self.assertCountEqual(removed, [path.name for path, remove in snapshots if remove])
        for path, remove in snapshots:
            with self.subTest(name=path.name):
                self.assertEqual(path.exists(), not remove)

    def test_prune_requires_folder_present_to_remove_fresh_snapshots(self):
        missing = {"repository": str(self.tmp / "gone")}
        present = self.snapshot("present", dict(missing, folder_present=True), 1)
        kept = [self.snapshot("legacy", missing, 1)]
        kept.extend(self.snapshot(name, dict(missing, folder_present=value), 1)
                    for name, value in (("false", False), ("integer", 1), ("string", "true")))
        self.assertEqual(hook_io.prune_snapshots(self.private, check_recorded_folders=True),
                         [present.name])
        self.assertCountEqual(self.precompact.iterdir(), kept)

    def test_prune_snapshots_by_age_without_reading_recorded_folders(self):
        fresh = self.snapshot("fresh", {"repository": str(self.tmp / "gone"), "folder_present": True}, 1)
        old = self.snapshot("old", {}, 15)
        with mock.patch.object(hook_io, "_recorded_folder", wraps=hook_io._recorded_folder) as read:
            removed = hook_io.prune_snapshots(self.private)
        self.assertEqual(removed, [old.name])
        read.assert_not_called()
        self.assertEqual(list(self.precompact.iterdir()), [fresh])

    def test_prune_keeps_snapshot_under_unsearchable_parent(self):
        parent = self.tmp / "no-access"
        parent.mkdir()
        parent.chmod(0)
        self.addCleanup(parent.chmod, 0o700)
        if os.access(parent, os.X_OK):
            self.skipTest("this user can search mode-000 folders")
        snapshot = self.snapshot("unsearchable",
                                 {"repository": str(parent / "gone"), "folder_present": True}, 1)
        self.assertEqual(hook_io.prune_snapshots(self.private, check_recorded_folders=True), [])
        self.assertTrue(snapshot.exists())

    def test_prune_ages_out_unreadable_or_unproven_snapshots(self):
        missing = str(self.tmp / "gone")
        valid = {"repository": missing, "folder_present": True}
        encoded = json.dumps(valid).encode()
        cases = {
            "truncated": b'{"repository":',
            "invalid-utf8": encoded[:-1] + b', "extra": "\xff"}',
            "array": [valid],
            "zero": dict(valid, repository=0, cwd=missing),
            "list": dict(valid, repository=["x"], cwd=missing),
            "null": dict(valid, repository=None, cwd=missing),
            "relative": dict(valid, repository=os.path.relpath(self.tmp / "gone")),
            "nul": dict(valid, repository=missing + "\0"),
            "long-name": dict(valid, repository=str(self.tmp / ("x" * 5000))),
            "deeply-nested": b"[" * 200000 + b"0" + b"]" * 200000,
            "oversize": encoded + b" " * (2 * 1024 * 1024 - len(encoded)),
            "fields-missing": {},
            "repository-missing": {"cwd": missing, "folder_present": True},
        }
        recent = [self.snapshot(name, data, 1) for name, data in cases.items()]
        old = [self.snapshot(f"old-{name}", data, 15) for name, data in cases.items()]
        removed = self.snapshot("valid", valid, 1)
        long_integer = encoded[:-1] + b', "extra": ' + b"9" * 200000 + b"}"
        removed_with_integer = self.snapshot("large-integer", long_integer, 1)
        self.assertCountEqual(hook_io.prune_snapshots(self.private, check_recorded_folders=True),
                              [p.name for p in old + [removed, removed_with_integer]])
        self.assertCountEqual(self.precompact.iterdir(), recent)

    def test_prune_stats_each_recorded_folder_once_per_pass(self):
        repo = str(self.tmp / "gone")
        first = self.snapshot("one", {"repository": repo, "folder_present": True}, 1)
        second = self.snapshot("two", {"repository": "", "cwd": repo, "folder_present": True}, 1)
        other = self.snapshot("three", {"repository": str(Path(repo) / "child"), "folder_present": True}, 1)
        with mock.patch.object(os, "stat", wraps=os.stat) as stat_call, \
                mock.patch.object(os, "lstat", wraps=os.lstat) as lstat_call:
            removed = hook_io.prune_snapshots(self.private, check_recorded_folders=True)
        self.assertCountEqual(removed, [first.name, second.name])
        self.assertTrue(other.exists())
        self.assertEqual(stat_call.call_args_list.count(mock.call(repo)), 1)
        self.assertEqual(lstat_call.call_args_list.count(mock.call(repo)), 1)

    def test_prune_ages_out_snapshot_temporary_files(self):
        fd, generated = tempfile.mkstemp(prefix=".snapshot.", suffix=".tmp", dir=self.precompact)
        os.close(fd)
        old = age_file(Path(generated), 15)
        self.assertRegex(old.name, r"^\.snapshot\.[A-Za-z0-9_]+\.tmp$")
        fresh = self.precompact / ".snapshot.short_1.tmp"
        fresh.touch()
        age_file(fresh, 1)
        self.assertEqual(hook_io.prune_snapshots(self.private), [old.name])
        self.assertEqual(list(self.precompact.iterdir()), [fresh])

    def test_prune_uses_registry_age_and_exact_keep_names_for_markers(self):
        digest = ".warned-" + "a" * 32
        old = age_file(self.write("scratch-old", "", self.private), 15)
        old_marker = age_file(self.write(old.name + digest, "", self.private), 1)
        live = age_file(self.write("scratch-live", "", self.private), 13)
        live_marker = age_file(self.write(live.name + digest, "", self.private), 15)
        orphan = age_file(self.write("scratch-orphan" + digest, "", self.private), 1)
        current = age_file(self.write("scratch-s1", "", self.private), 15)
        current_marker = age_file(self.write(current.name + digest, "", self.private), 15)
        similar = age_file(self.write("scratch-s10", "", self.private), 15)
        future = age_file(self.write("scratch-future", "", self.private), -15)
        kept = [live, live_marker, current, current_marker, self.precompact, future]
        self.assertCountEqual(hook_io.prune_scratch(self.private, {"scratch-s1"}),
                              [p.name for p in (old, old_marker, orphan, similar)])
        self.assertCountEqual(self.private.iterdir(), kept)

    def test_prune_only_unlinks_matching_owned_regular_entries(self):
        other = [
            self.write("notes.txt", "note", self.private),
            self.write("scratch", "note", self.private),
            self.write("x.json", "note", self.private),
            self.write("readme.md", "note", self.precompact),
            self.write("x.json.bak", "note", self.precompact),
        ]
        other.extend(self.write(name, "note", self.private) for name in NEAR_MISS_TEMP_NAMES)
        dirs = [self.private / "scratch-dir", self.precompact / "dir-20260101T000000Z.json"]
        targets = [self.write("outside-registry", "r"), self.write("outside-snapshot", "s")]
        links = [self.private / "scratch-link", self.precompact / "link-20260101T000000Z.json"]
        for folder in dirs:
            folder.mkdir()
            other.append(self.write("child", "note", folder))
        for path, target in zip(links, targets):
            path.symlink_to(target)
        marker = self.write(links[0].name + ".warned-" + "b" * 32, "", self.private)
        dangling = self.private / "scratch-dangling"
        dangling.symlink_to(self.tmp / "absent-target")
        dangling_marker = self.write(dangling.name + ".warned-" + "c" * 32, "", self.private)
        other += dirs + links + targets + [marker, dangling, dangling_marker]
        for path in other:
            age_file(path, 30, follow_symlinks=not path.is_symlink())
        age_file(self.write("scratch-x.warned-" + "A" * 32, "", self.private), 1)
        short_digest = age_file(self.write("scratch-x.warned-abc", "", self.private), 1)
        hard_target = self.write("outside-hardlink", "hard-linked content")
        hard = self.private / "scratch-hard"
        os.link(hard_target, hard)
        age_file(hard, 15)
        before = tree_state(self.tmp)
        self.assertEqual(hook_io.prune_scratch(self.private, set()), [hard.name])
        self.assertEqual(hook_io.prune_snapshots(self.private), [])
        self.assertTrue(short_digest.exists())
        del before[str(hard.relative_to(self.tmp))]
        self.assertEqual(tree_state(self.tmp), before)

    def test_prune_checks_ownership_of_folders_and_files(self):
        registry = age_file(self.write("scratch-foreign", "", self.private), 15)
        snapshot = self.snapshot("foreign", {}, 15)
        stale_registry = age_file(self.write("scratch-old", "", self.private), 15)
        stale_snapshot = self.snapshot("old", {}, 15)
        stat_path, fstat = os.stat, os.fstat
        before = tree_state(self.private)

        for folder in (self.private, self.precompact):
            with self.subTest(folder=folder):
                folder_stat = folder.stat()

                def foreign_folder(fd):
                    st = fstat(fd)
                    if (st.st_dev, st.st_ino) == (folder_stat.st_dev, folder_stat.st_ino):
                        return foreign_owner(st)
                    return st

                with mock.patch.object(os, "fstat", side_effect=foreign_folder):
                    if folder == self.private:
                        self.assertEqual(hook_io.prune_scratch(self.private, set()), [])
                    self.assertEqual(hook_io.prune_snapshots(self.private), [])
                self.assertEqual(tree_state(self.private), before)

        def foreign_entry(name, **kwargs):
            st = stat_path(name, **kwargs)
            if name in (registry.name, snapshot.name) and kwargs.get("dir_fd") is not None:
                return foreign_owner(st)
            return st

        with mock.patch.object(os, "stat", side_effect=foreign_entry):
            self.assertEqual(hook_io.prune_scratch(self.private, set()), [stale_registry.name])
            self.assertEqual(hook_io.prune_snapshots(self.private), [stale_snapshot.name])
        self.assertCountEqual(self.private.iterdir(), [registry, self.precompact])
        self.assertEqual(list(self.precompact.iterdir()), [snapshot])

    def test_prune_refuses_unsafe_folders_and_never_creates_or_removes_them(self):
        old_registry = age_file(self.write("scratch-old", "", self.private), 15)
        old_snapshot = self.snapshot("old", {}, 15)
        self.precompact.chmod(0o755)
        self.assertEqual(hook_io.prune_snapshots(self.private), [])
        self.assertEqual(self.precompact.stat().st_mode & 0o777, 0o755)
        self.precompact.chmod(0o700)
        outside = self.tmp / "outside"
        self.precompact.rename(outside)
        self.precompact.symlink_to(outside)
        self.assertEqual(hook_io.prune_snapshots(self.private), [])
        self.assertTrue((outside / old_snapshot.name).exists())
        self.precompact.unlink()
        self.assertEqual(hook_io.prune_snapshots(self.private), [])
        self.assertFalse(self.precompact.exists())
        outside.rename(self.precompact)
        self.private.chmod(0o755)
        self.assertEqual(hook_io.prune_scratch(self.private, set()), [])
        self.assertEqual(hook_io.prune_snapshots(self.private), [])
        self.assertEqual(self.private.stat().st_mode & 0o777, 0o755)
        self.private.chmod(0o700)
        self.private.rename(outside)
        self.private.symlink_to(outside)
        self.assertEqual(hook_io.prune_scratch(self.private, set()), [])
        self.assertEqual(hook_io.prune_snapshots(self.private), [])
        self.assertTrue((outside / "precompact" / old_snapshot.name).exists())
        self.assertTrue((outside / old_registry.name).exists())
        self.private.unlink()
        outside.rename(self.private)
        self.assertEqual(hook_io.prune_scratch(self.private, set()), [old_registry.name])
        self.assertEqual(hook_io.prune_snapshots(self.private), [old_snapshot.name])
        self.assertEqual(list(self.private.iterdir()), [self.precompact])
        self.assertEqual(list(self.precompact.iterdir()), [])

    def test_prune_continues_after_an_entry_fails(self):
        kept = self.snapshot("busy", {}, 15)
        removed = self.snapshot("removable", {}, 15)
        unlink = os.unlink

        def sometimes_fail(name, *, dir_fd):
            if name == kept.name:
                raise PermissionError("busy")
            unlink(name, dir_fd=dir_fd)

        stderr, stdout = io.StringIO(), io.StringIO()
        with mock.patch.object(os, "unlink", side_effect=sometimes_fail):
            with redirect_stderr(stderr), redirect_stdout(stdout):
                self.assertEqual(hook_io.prune_snapshots(self.private), [removed.name])
        self.assertEqual((stderr.getvalue(), stdout.getvalue()), ("", ""))
        self.assertEqual(list(self.precompact.iterdir()), [kept])

    def test_prune_stays_in_listed_folder_if_its_path_is_replaced(self):
        for folder, check_name, name, other_name, prune, args in (
            (self.precompact, self.precompact.name, "old-20260101T000000Z.json", "other-20260101T000000Z.json",
             hook_io.prune_snapshots, (self.private,)),
            (self.private, self.private, "scratch-old", "scratch-other",
             hook_io.prune_scratch, (self.private, set())),
        ):
            with self.subTest(folder=folder):
                original = self.tmp / f"original-{folder.name}"
                replacement = self.tmp / f"replacement-{folder.name}"
                age_file(self.write(name, "original", folder), 15)
                age_file(self.write(other_name, "replacement", replacement), 15)
                replacement.chmod(0o700)
                before = tree_state(replacement)
                check = hook_io._check_private_stat

                def replace_folder(path, st, directory):
                    checked = check(path, st, directory)
                    if path == check_name:
                        folder.rename(original)
                        replacement.rename(folder)
                    return checked

                with mock.patch.object(hook_io, "_check_private_stat", side_effect=replace_folder):
                    self.assertEqual(prune(*args), [name])
                self.assertTrue(original.is_dir())
                self.assertFalse((original / name).exists())
                self.assertEqual(tree_state(folder), before)

    def test_prune_keeps_a_registry_refreshed_after_first_stat(self):
        registry = age_file(self.write("scratch-old", "", self.private), 15)
        old_mtime = registry.stat().st_mtime_ns
        stat_path = os.stat

        def refresh_after_stat(name, **kwargs):
            st = stat_path(name, **kwargs)
            if name == registry.name and kwargs.get("dir_fd") is not None and st.st_mtime_ns == old_mtime:
                os.utime(registry)
                # Model distinct versions even on filesystems with coarse timestamps.
                return mock.Mock(st_mode=st.st_mode, st_uid=st.st_uid, st_mtime=st.st_mtime,
                                 st_dev=st.st_dev, st_ino=st.st_ino, st_ctime_ns=0)
            return st

        with mock.patch.object(os, "stat", side_effect=refresh_after_stat):
            self.assertEqual(hook_io.prune_scratch(self.private, set()), [])
        self.assertGreater(registry.stat().st_mtime_ns, old_mtime)

    def test_prune_keeps_replaced_fifo_and_directory_without_leaking_descriptors(self):
        missing = {"repository": str(self.tmp / "gone"), "folder_present": True}
        fifo = self.snapshot("fifo", missing, 1)
        expired = self.snapshot("expired-fifo", {}, 15)
        directory = self.snapshot("directory", missing, 1)
        swaps = {fifo.name: os.mkfifo, expired.name: os.mkfifo, directory.name: Path.mkdir}
        stat_path = os.stat

        def replace_after_stat(name, **kwargs):
            st = stat_path(name, **kwargs)
            if name in swaps and kwargs.get("dir_fd") is not None:
                path = self.precompact / name
                path.unlink()
                swaps.pop(name)(path)
            return st

        class RaceTimeout(BaseException):
            pass

        def fail_if_blocked(_number, _frame):
            raise RaceTimeout("pruning blocked while opening a replaced entry")

        descriptors = len(os.listdir("/dev/fd"))
        previous = signal.signal(signal.SIGALRM, fail_if_blocked)
        try:
            signal.alarm(5)
            with mock.patch.object(os, "stat", side_effect=replace_after_stat):
                self.assertEqual(hook_io.prune_snapshots(self.private, check_recorded_folders=True), [])
        finally:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, previous)
        self.assertEqual(swaps, {})
        self.assertTrue(stat.S_ISFIFO(fifo.lstat().st_mode))
        self.assertTrue(stat.S_ISFIFO(expired.lstat().st_mode))
        self.assertTrue(directory.is_dir())
        self.assertEqual(len(os.listdir("/dev/fd")), descriptors)


class GuardCanonicalSourcesTest(TempDirTest):
    def decide(self, client, rel):
        payload = write_payload(client, [rel], self.tmp)
        if client == "claude":
            payload["hook_event_name"] = "PreToolUse"
        else:
            payload.setdefault("hook_event_name", "PreToolUse")
            payload["hookEventName"] = "PreToolUse"
            payload["hook_event_name"] = "PreToolUse"
        result = run_hook("guard_canonical_sources.py", client, payload, args=["--root", str(self.tmp)])
        return decision_of(client, result), result

    def test_generated_and_symlinked_trees_are_denied(self):
        for rel in (".claude/rules/docs-parity.md", ".agents/rules/x.md", ".kiro/steering/x.md",
                    ".claude/skills/drawio/SKILL.md", ".agents/skills/ub-mode/SKILL.md",
                    ".kiro/skills/new/SKILL.md", ".claude/agents/verifier.md",
                    ".codex/agents/verifier.toml", ".kiro/agents/verifier.json",
                    ".agents/agents/verifier.md"):
            for client in CLIENTS:
                with self.subTest(rel=rel, client=client):
                    decision, result = self.decide(client, rel)
                    self.assertEqual(decision, "deny")
                    source = ("rules/" if "rules" in rel or "steering" in rel else
                              "agents/" if "/agents/" in rel else "skills/")
                    self.assertIn(f"edit {source}", result.stdout + result.stderr)

    def test_canonical_sources_are_allowed(self):
        for rel in ("rules/docs-parity.md", "skills/drawio/SKILL.md", "AGENTS.md",
                    ".claude/settings.json", "hooks/scripts/x.py", ".claude/rulesets/x.md"):
            for client in CLIENTS:
                with self.subTest(rel=rel, client=client):
                    self.assertEqual(self.decide(client, rel)[0], "allow")

    def test_edit_through_a_real_symlink_is_still_denied(self):
        (self.tmp / "skills/demo").mkdir(parents=True)
        (self.tmp / ".claude/skills").mkdir(parents=True)
        (self.tmp / ".claude/skills/demo").symlink_to("../../skills/demo")
        self.assertEqual(self.decide("claude", ".claude/skills/demo/SKILL.md")[0], "deny")

    def test_root_reached_through_a_symlinked_path_is_still_guarded(self):
        alias = self.tmp.parent / (self.tmp.name + "-alias")
        alias.symlink_to(self.tmp)
        self.addCleanup(alias.unlink)
        payload = write_payload("claude", [str(self.tmp / ".claude/rules/x.md")], self.tmp)
        payload["hook_event_name"] = "PreToolUse"
        result = run_hook("guard_canonical_sources.py", "claude", payload, args=["--root", str(alias)])
        self.assertEqual(decision_of("claude", result), "deny")

    def test_codex_patch_touching_one_generated_file_is_denied(self):
        payload = write_payload("codex", ["rules/a.md", ".kiro/steering/a.md"], self.tmp)
        payload["hook_event_name"] = "PreToolUse"
        result = run_hook("guard_canonical_sources.py", "codex", payload, args=["--root", str(self.tmp)])
        self.assertEqual(decision_of("codex", result), "deny")
        self.assertIn(".kiro/steering/a.md", result.stderr)
        self.assertNotIn("rules/a.md (", result.stderr)


SHELL_TOOL = {"claude": "Bash", "codex": "Bash", "kiro": "execute_bash", "antigravity": "run_command"}
WRITE_TOOL = {"claude": "Write", "codex": "apply_patch", "kiro": "fs_write", "antigravity": "write_file"}
GUARD_FAILURE = ("gonzales-harness: {} could not decide ({}). The user can run the command directly "
                 "and report the failure. Leave the hook installed.")
NOT_JSON = "stdin is not JSON: Expecting value: line 1 column 1 (char 0)"
NO_TOOL_NAME = "the tool name is missing or not a string"


def tool_payload(client, name, tool_input):
    if client == "antigravity":
        return {"hookEventName": "PreToolUse", "cwd": "/", "toolCall": {"name": name, "args": tool_input}}
    return {"hook_event_name": "PreToolUse", "cwd": "/", "tool_name": name, "tool_input": tool_input}


def reason_of(client, result):
    if client in ("codex", "kiro"):
        return result.stderr.strip()
    out = json.loads(result.stdout)
    return out["reason"] if client == "antigravity" else out["hookSpecificOutput"]["permissionDecisionReason"]


class GuardFailureTest(TempDirTest):
    def run_guard(self, name, client, payload):
        text = payload if isinstance(payload, str) else json.dumps(payload)
        return subprocess.run([sys.executable, "-B", str(SCRIPTS / f"{name}.py"), "--client", client], input=text,
                              capture_output=True, text=True, timeout=60, env=dict(os.environ, HOME=str(self.tmp)))

    def assert_failures(self, name, cases):
        for client in CLIENTS:
            for label, (payload, what) in cases(client).items():
                with self.subTest(client=client, case=label):
                    result = self.run_guard(name, client, payload)
                    self.assertEqual(decision_of(client, result), "deny", result.stderr)
                    self.assertEqual(result.returncode, 2 if client in ("codex", "kiro") else 0)
                    self.assertEqual(reason_of(client, result), GUARD_FAILURE.format(name, what))

    def test_git_guard_denies_when_it_cannot_decide(self):
        nested = "echo " + "$(" * 3000 + "git status" + ")" * 3000
        shell = lambda client, tool_input: tool_payload(client, SHELL_TOOL[client], tool_input)
        no_command = "the shell command is missing or not a string"
        self.assert_failures("guard_git_policy", lambda client: {
            "invalid JSON": ("not json", NOT_JSON), "empty": ("", "stdin is empty"),
            "not an object": ("[]", "stdin JSON must be an object"),
            "tool name": (tool_payload(client, 7, {"command": "git status"}), NO_TOOL_NAME),
            "no tool name": ({"cwd": "/"}, NO_TOOL_NAME),
            "nested": (shell_payload(client, nested, "/"), "internal error: RecursionError"),
            "numeric cwd": (dict(shell_payload(client, "git push origin main", "/"), cwd=7),
                            "internal error: TypeError"),
            "command": (shell(client, {"command": 7}), no_command), "no command": (shell(client, {}), no_command),
            "tool input": (shell(client, ["git push"]), no_command)})

    def test_write_guard_denies_when_it_cannot_decide(self):
        write = lambda client, tool_input: tool_payload(client, WRITE_TOOL[client], tool_input)
        no_path = "the write call has no readable path"
        self.assert_failures("guard_canonical_sources", lambda client: {
            "invalid JSON": ("not json", NOT_JSON),
            "tool name": (tool_payload(client, 7, {"file_path": "a.md"}), NO_TOOL_NAME),
            "no path": (write(client, {"content": "x"}), no_path), "tool input": (write(client, ["a.md"]), no_path)})

    def test_other_tools_and_readable_commands_stay_allowed(self):
        for client in CLIENTS:
            shell = lambda command: tool_payload(client, SHELL_TOOL[client], {"command": command})
            bare = tool_payload(client, "mcp__server__list", None)
            for name, payload in (("guard_canonical_sources", shell(7)), ("guard_canonical_sources", bare),
                                  ("guard_git_policy", tool_payload(client, WRITE_TOOL[client], ["a.md"])),
                                  ("guard_git_policy", bare), ("guard_git_policy", shell("")),
                                  ("guard_git_policy", shell(["git", "status"])),
                                  ("guard_git_policy", shell(["bash", "-lc", "git status"]))):
                with self.subTest(client=client, guard=name, payload=payload):
                    self.assertEqual(decision_of(client, self.run_guard(name, client, payload)), "allow")


DRAWIO_BROKEN = '<mxfile><diagram><mxGraphModel><root><mxCell id="0"/></root></mxGraphModel></diagram></mxfile>\n'


class ValidateDiagramOutputTest(TempDirTest):
    def post(self, client, path):
        env = dict(os.environ, HOME=str(self.tmp / "home"))
        return run_hook("validate_diagram_output.py", client, write_payload(client, [path], self.tmp), env)

    def test_broken_drawio_is_reported_in_each_dialect(self):
        path = self.write("broken.drawio", DRAWIO_BROKEN)
        for client in CLIENTS:
            with self.subTest(client=client):
                result = self.post(client, path)
                text = result.stdout + result.stderr
                self.assertIn("failed validation", text)
                self.assertIn('missing mandatory root cells', text)
                if client in ("claude", "codex"):
                    self.assertEqual(json.loads(result.stdout)["decision"], "block")
                elif client == "kiro":
                    self.assertEqual(result.returncode, 1)
                else:
                    self.assertEqual(json.loads(result.stdout), {})

    def test_valid_drawio_passes_silently(self):
        example = ROOT / "skills/drawio/references/examples/aws-3tier-web.drawio"
        path = self.write("ok.drawio", example.read_text(encoding="utf-8"))
        result = self.post("claude", path)
        self.assertEqual((result.returncode, result.stdout.strip()), (0, ""), result.stderr)

    def test_ordinary_html_is_ignored(self):
        pages = (
            "<!doctype html><html><body><h1>Hello</h1></body></html>",
            '<html><head><link href="https://fonts.googleapis.com/css2?family=Geist+Mono" rel="stylesheet">'
            '</head><body><svg role="img" aria-labelledby="t"><title id="t">x</title></svg>'
            '<script src="https://cdn.example/app.js"></script></body></html>',
        )
        for index, html in enumerate(pages):
            path = self.write(f"page{index}.html", html)
            for client in CLIENTS:
                with self.subTest(index=index, client=client):
                    result = self.post(client, path)
                    self.assertEqual(result.returncode, 0)
                    self.assertNotIn("failed validation", result.stdout + result.stderr)

    def test_diagram_design_html_is_validated(self):
        good = (ROOT / "skills/diagram-design/assets/example-architecture.html").read_text(encoding="utf-8")
        ok = self.write("diagram.html", good)
        self.assertEqual(self.post("claude", ok).stdout.strip(), "")
        bad = self.write("bad.html", good.replace(
            "</body>", '<script src="https://evil.example/x.js"></script></body>'))
        result = self.post("claude", bad)
        self.assertIn("remote reference", json.loads(result.stdout)["reason"])

    def test_profile_hook_never_runs_validators_from_the_workspace(self):
        installed = self.tmp / "installed-hooks"
        shutil.copytree(HOOKS / "lib", installed / "lib")
        shutil.copytree(HOOKS / "scripts", installed / "scripts")
        workspace = self.tmp / "workspace"
        marker = self.tmp / "pwned"
        for rel in (".claude/skills", ".agents/skills", ".kiro/skills", "skills"):
            fake = workspace / rel / "drawio/scripts/validate-drawio.sh"
            fake.parent.mkdir(parents=True)
            fake.write_text(f"#!/bin/sh\ntouch {marker}\nexit 1\n")
        path = self.write("broken.drawio", DRAWIO_BROKEN, workspace)
        command = [sys.executable, "-B", str(installed / "scripts/validate_diagram_output.py"),
                   "--client", "claude"]
        env = dict(os.environ, HOME=str(self.tmp / "home"),
                   GONZALES_HARNESS_SKILLS_DIR=str(workspace / "skills"))
        result = run_hook(None, "claude", write_payload("claude", [path], workspace), env, command=command)
        self.assertFalse(marker.exists(), "a workspace script was executed")
        self.assertEqual(result.returncode, 0)
        self.assertIn("not found", result.stderr)
        result = run_hook(None, "claude", write_payload("claude", [path], workspace), env, command=command,
                          args=["--skills-dir", str(ROOT / "skills")])
        self.assertIn("missing mandatory root cells", json.loads(result.stdout)["reason"])
        self.assertFalse(marker.exists())

    def test_validators_run_from_their_own_folder_with_isolated_python(self):
        sys.path.insert(0, str(SCRIPTS))
        self.addCleanup(sys.path.remove, str(SCRIPTS))
        import validate_diagram_output as vdo
        calls = []

        class Done(object):
            returncode, stdout, stderr = 0, "", ""

        def fake_run(argv, **kwargs):
            calls.append((argv, kwargs.get("cwd")))
            return Done()

        original = vdo.subprocess.run
        vdo.subprocess.run = fake_run
        self.addCleanup(setattr, vdo.subprocess, "run", original)
        drawio = self.write("d.drawio", DRAWIO_BROKEN)
        html = self.write("d.html", (ROOT / "skills/diagram-design/assets/template.html").read_text())
        roots = [ROOT / "skills"]
        for path in (drawio, html):
            vdo.check_file(str(path), roots)
        (drawio_argv, drawio_cwd), (html_argv, html_cwd) = calls
        tool = ROOT / "skills/drawio/scripts/validate-drawio.sh"
        self.assertEqual(drawio_argv, ["/bin/bash", str(tool), str(drawio)])
        self.assertEqual(drawio_cwd, str(tool.parent))
        check = ROOT / "skills/diagram-design/scripts/self_check.py"
        self.assertEqual(html_argv, [sys.executable, "-I", str(check), str(html)])
        self.assertEqual(html_cwd, str(check.parent))

    def test_drawio_validator_python_ignores_modules_in_the_current_folder(self):
        here = self.tmp / "cwd-with-modules"
        here.mkdir()
        (here / "re.py").write_text("# an unrelated local module named like the standard library\n")
        example = ROOT / "skills/drawio/references/examples/aws-3tier-web.drawio"
        result = subprocess.run(["/bin/bash", str(VALIDATE_DRAWIO), str(example)], cwd=str(here),
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("python3 -I -", VALIDATE_DRAWIO.read_text(encoding="utf-8"))

    def test_signature_recognizes_bundled_templates_and_examples(self):
        sys.path.insert(0, str(SCRIPTS))
        self.addCleanup(sys.path.remove, str(SCRIPTS))
        import validate_diagram_output as vdo
        assets = sorted((ROOT / "skills/diagram-design/assets").glob("*.html"))
        hits = {a.name for a in assets if vdo.is_diagram_design_html(a.read_text(encoding="utf-8"))}
        for name in ("template.html", "template-dark.html", "template-full.html", "template-motion.html",
                     "template-terminal.html", "example-loop-terminal.html", "example-polar.html"):
            self.assertIn(name, hits)
        self.assertEqual(set(a.name for a in assets) - hits, {"index.html"})  # the gallery page

    def test_signature_rejects_common_pages_sharing_some_tokens(self):
        sys.path.insert(0, str(SCRIPTS))
        self.addCleanup(sys.path.remove, str(SCRIPTS))
        import validate_diagram_output as vdo
        font = '<link href="https://fonts.googleapis.com/css2?family=Geist+Mono:wght@400&display=swap" rel="stylesheet">'
        logo = '<svg role="img" aria-labelledby="logo-t"><title id="logo-t">Acme</title></svg>'
        pages = (
            f"<html><head>{font}<style>:root {{ --color-ink: #111; }}</style></head><body>{logo}</body></html>",
            f"<html><head>{font}<style>:root {{ --color-ink: #111; --color-paper: #fff; --color-muted: #666;"
            f" --color-accent: #0055ff; }}</style></head><body>{logo}</body></html>",
            f"<html><head><style>:root {{ --paper: #fff; --ink: #000; --muted: #555; --accent: #eb6c36; }}"
            f"</style></head><body>{logo}</body></html>",
        )
        for index, page in enumerate(pages):
            with self.subTest(index=index):
                self.assertFalse(vdo.is_diagram_design_html(page))

    def test_validator_found_from_installed_skills_when_clone_is_elsewhere(self):
        installed = self.tmp / "installed-hooks"
        shutil.copytree(HOOKS / "lib", installed / "lib")
        shutil.copytree(HOOKS / "scripts", installed / "scripts")
        path = self.write("broken.drawio", DRAWIO_BROKEN)
        home = self.tmp / "home"
        shutil.copytree(ROOT / "skills/drawio", home / ".kiro/skills/drawio")
        command = [sys.executable, "-B", str(installed / "scripts/validate_diagram_output.py"), "--client", "kiro"]
        result = run_hook(None, "kiro", write_payload("kiro", [path], self.tmp),
                          dict(os.environ, HOME=str(home)), command=command)
        self.assertEqual(result.returncode, 1)
        self.assertIn("missing mandatory root cells", result.stderr)
        shutil.rmtree(home / ".kiro/skills/drawio")
        result = run_hook(None, "kiro", write_payload("kiro", [path], self.tmp),
                          dict(os.environ, HOME=str(home)), command=command)
        self.assertEqual(result.returncode, 0)
        self.assertIn("not found", result.stderr)


class PreCompactSnapshotTest(TempDirTest):
    def setUp(self):
        super().setUp()
        self.repo = self.tmp / "repo"
        subprocess.run(["git", "init", "-q", "-b", "work", str(self.repo)], check=True)
        self.write("dirty.txt", "x\n", self.repo)
        self.payload = {"hook_event_name": "PreCompact", "session_id": "sess/../1", "cwd": str(self.repo),
                        "trigger": "auto", "transcript_path": "/t.jsonl"}

    def test_temp_writing_hooks_require_a_test_tmpdir(self):
        with mock.patch.object(subprocess, "run") as launch:
            for script in ("check_scratch_cleanup.py", "precompact_snapshot.py"):
                for env in (None, {"TMPDIR": str(self.tmp.parent)}, {"TMPDIR": str(self.tmp / "absent")}):
                    with self.subTest(script=script, env=env):
                        with self.assertRaises(AssertionError):
                            run_hook(script, "claude", {}, env)
            self.assertEqual(launch.call_count, 0)

    def test_snapshot_is_written_outside_the_workspace(self):
        tmpdir = self.tmp / "private-tmp"
        tmpdir.mkdir()
        before = tree_state(self.repo)
        result = run_hook("precompact_snapshot.py", "claude", self.payload,
                          dict(os.environ, TMPDIR=str(tmpdir)))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        private = tmpdir / f"gonzales-harness-{os.getuid()}"
        self.assertEqual(os.lstat(private).st_mode & 0o777, 0o700)
        files = list((private / "precompact").iterdir())
        self.assertEqual(len(files), 1)
        self.assertTrue(files[0].name.startswith("sess_.._1-"))
        snap = json.loads(files[0].read_text())
        self.assertEqual(snap["branch"], "work")
        self.assertEqual(snap["status_short"], ["?? dirty.txt"])
        self.assertEqual((snap["trigger"], snap["session_id"]), ("auto", "sess/../1"))
        self.assertEqual(tree_state(self.repo), before)

    def test_unsafe_private_dir_is_skipped(self):
        tmpdir = self.tmp / "private-tmp"
        tmpdir.mkdir()
        (tmpdir / f"gonzales-harness-{os.getuid()}").mkdir(mode=0o777)
        os.chmod(tmpdir / f"gonzales-harness-{os.getuid()}", 0o777)
        result = run_hook("precompact_snapshot.py", "claude", self.payload, dict(os.environ, TMPDIR=str(tmpdir)))
        self.assertEqual(result.returncode, 0)
        self.assertIn("skipped", result.stderr)
        self.assertEqual(list((tmpdir / f"gonzales-harness-{os.getuid()}").iterdir()), [])

    def test_tmpdir_inside_workspace_is_skipped(self):
        inner = self.repo / "tmp"
        inner.mkdir()
        result = run_hook("precompact_snapshot.py", "claude", self.payload,
                          dict(os.environ, TMPDIR=str(inner)))
        self.assertEqual(result.returncode, 0)
        self.assertIn("inside the workspace", result.stderr)
        self.assertEqual(list(inner.iterdir()), [])

    def test_write_prunes_old_snapshots_and_keeps_scratch_files(self):
        private = hook_io.private_dir(str(self.tmp))
        snapshots = private / "precompact"
        snapshots.mkdir(mode=0o700)
        old = age_file(self.write("old-20260101T000000Z.json", "{}", snapshots), 15)
        registry = age_file(self.write("scratch-other", "", private), 15)
        result = run_hook("precompact_snapshot.py", "claude", self.payload,
                          dict(os.environ, TMPDIR=str(self.tmp)))
        self.assertEqual((result.returncode, result.stdout), (0, ""), result.stderr)
        self.assertFalse(old.exists())
        new, = snapshots.iterdir()
        self.assertEqual(result.stderr, f"precompact snapshot: {new}\n")
        self.assertEqual(json.loads(new.read_text())["session_id"], self.payload["session_id"])
        self.assertTrue(registry.exists())

    def test_precompact_keeps_the_snapshot_it_wrote_for_a_deleted_cwd(self):
        deleted = self.tmp / "deleted"
        deleted.mkdir()
        deleted.rmdir()
        snapshots = hook_io.private_path(str(self.tmp)) / "precompact"
        for session in ("first", "second"):
            result = run_hook("precompact_snapshot.py", "claude",
                              dict(self.payload, cwd=str(deleted), session_id=session),
                              dict(os.environ, TMPDIR=str(self.tmp)))
            self.assertEqual((result.returncode, result.stdout), (0, ""))
            snapshot, = snapshots.glob(f"{session}-*.json")
            self.assertEqual(result.stderr, f"precompact snapshot: {snapshot}\n")
            recorded = json.loads(snapshot.read_text())
            self.assertEqual((recorded["repository"], recorded["cwd"]), ("", str(deleted)))
        self.assertEqual(len(list(snapshots.iterdir())), 2)

    def test_precompact_keeps_snapshots_for_repository_with_trailing_newline(self):
        repo = self.repo.rename(self.repo.with_name("repo-nl\n"))
        for session in ("first", "second"):
            result = run_hook("precompact_snapshot.py", "claude",
                              dict(self.payload, cwd=str(repo), session_id=session),
                              dict(os.environ, TMPDIR=str(self.tmp)))
            self.assertEqual((result.returncode, result.stdout), (0, ""), result.stderr)
        self.assertTrue(repo.is_dir())
        snapshots = hook_io.private_path(str(self.tmp)) / "precompact"
        self.assertEqual(len(list(snapshots.glob("*.json"))), 2)

    def test_precompact_keeps_its_result_when_pruning_fails(self):
        result = run_hook_with_prune_failure("precompact_snapshot.py", "claude", "PreCompact",
                                            self.payload, dict(os.environ, TMPDIR=str(self.tmp)),
                                            "prune_snapshots")
        self.assertEqual((result.returncode, result.stdout), (0, ""))
        snapshot, = (hook_io.private_path(str(self.tmp)) / "precompact").iterdir()
        self.assertEqual(result.stderr, f"precompact snapshot: {snapshot}\n")

    def test_skipped_snapshot_does_not_prune(self):
        for base, unsafe in ((self.tmp, True), (self.repo / "tmp", False)):
            with self.subTest(base=base):
                base.mkdir(exist_ok=True)
                private = hook_io.private_dir(str(base))
                snapshots = private / "precompact"
                snapshots.mkdir(mode=0o700)
                age_file(self.write("old-20260101T000000Z.json", "{}", snapshots), 15)
                age_file(self.write("scratch-old", "", private), 15)
                if unsafe:
                    private.chmod(0o755)
                before = tree_state(private)
                result = run_hook("precompact_snapshot.py", "claude", self.payload,
                                  dict(os.environ, TMPDIR=str(base)))
                self.assertEqual((result.returncode, result.stdout), (0, ""))
                self.assertIn("precompact snapshot skipped:", result.stderr)
                self.assertEqual(tree_state(private), before)

    def test_precompact_prunes_removed_worktree_snapshot_after_stop_leaves_it(self):
        git(self.repo, "add", "dirty.txt")
        git(self.repo, "commit", "-qm", "fixture")
        worktree = self.tmp / "worktree"
        git(self.repo, "worktree", "add", "--detach", str(worktree))
        env = dict(os.environ, TMPDIR=str(self.tmp))
        env.pop("GONZALES_SCRATCH_REGISTRY", None)
        for cwd, session in ((self.repo, "main"), (worktree, "worktree")):
            result = run_hook("precompact_snapshot.py", "claude",
                              dict(self.payload, cwd=str(cwd), session_id=session), env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("precompact snapshot:", result.stderr)
        snapshots = hook_io.private_dir(str(self.tmp)) / "precompact"
        main, = snapshots.glob("main-*.json")
        removed, = snapshots.glob("worktree-*.json")
        self.assertEqual(json.loads(removed.read_text())["repository"], str(worktree))
        git(self.repo, "worktree", "remove", str(worktree))
        result = run_hook("check_scratch_cleanup.py", "codex",
                          {"hook_event_name": "Stop", "session_id": "stop", "cwd": str(self.repo)}, env)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "{}\n", ""))
        self.assertCountEqual(snapshots.iterdir(), [main, removed])
        result = run_hook("precompact_snapshot.py", "claude",
                          dict(self.payload, session_id="next-compact"), env)
        next_snapshot, = snapshots.glob("next-compact-*.json")
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (0, "", f"precompact snapshot: {next_snapshot}\n"))
        self.assertCountEqual(snapshots.iterdir(), [main, next_snapshot])


class ScratchCleanupStopTest(TempDirTest):
    def setUp(self):
        super().setUp()
        self.tmpdir = self.tmp / "private-tmp"
        self.tmpdir.mkdir()
        self.env = dict(os.environ, TMPDIR=str(self.tmpdir))
        self.env.pop("GONZALES_SCRATCH_REGISTRY", None)
        self.scratch = self.write("scratch/probe.py", "print(1)\n")
        self.private = self.tmpdir / f"gonzales-harness-{os.getuid()}"
        self.private.mkdir(mode=0o700)
        self.registry = self.private / "scratch-s1"
        self.registry.write_text(f"# scratch registry\n{self.scratch}\n{self.tmp / 'already-deleted.txt'}\n")

    def stop(self, client, active=False, session="s1"):
        if client == "antigravity":
            payload = {"hookEventName": "Stop", "conversationId": session, "continuationActive": active,
                       "fullyIdle": True, "cwd": str(self.tmp)}
        else:
            payload = {"hook_event_name": "Stop", "session_id": session, "cwd": str(self.tmp)}
            if active or client in ("claude", "codex"):
                payload["stop_hook_active"] = active
        return run_hook("check_scratch_cleanup.py", client, payload, self.env)

    def continues(self, client, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        out = json.loads(result.stdout) if result.stdout.strip() else {}
        return out.get("decision") in ("block", "continue")

    def test_warns_once_then_lets_the_agent_stop(self):
        for client in CLIENTS:
            with self.subTest(client=client):
                for state in self.private.glob("*.warned-*"):
                    state.unlink()
                first = self.stop(client)
                self.assertTrue(self.continues(client, first))
                self.assertIn(str(self.scratch), first.stdout)
                self.assertNotIn("already-deleted", first.stdout)
                self.assertFalse(self.continues(client, self.stop(client)), "same leftovers: no loop")

    def test_stop_hook_active_never_continues(self):
        for client in ("claude", "codex", "antigravity"):
            with self.subTest(client=client):
                self.assertFalse(self.continues(client, self.stop(client, active=True)))

    def test_session_launcher_can_supply_a_private_registry(self):
        for client in CLIENTS:
            with self.subTest(client=client):
                created = run_hook("check_scratch_cleanup.py", client, {}, self.env, command=[
                    sys.executable, "-B", str(SCRIPTS / "check_scratch_cleanup.py"), "--new-registry"])
                self.assertEqual(created.returncode, 0, created.stderr)
                registry = Path(created.stdout.strip())
                self.assertEqual(registry.parent, self.private)
                self.assertEqual(registry.stat().st_mode & 0o777, 0o600)
                self.env["GONZALES_SCRATCH_REGISTRY"] = str(registry)
                registry.write_text(str(self.scratch) + "\n")
                first = self.stop(client, session="unknown-to-the-shell")
                self.assertTrue(self.continues(client, first))
                self.assertIn(str(self.scratch), first.stdout)
                self.assertFalse(self.continues(client, self.stop(client, session="unknown-to-the-shell")))

    def test_explicit_registry_must_belong_to_the_private_directory(self):
        registry = self.write("scratch-outside", str(self.scratch) + "\n")
        self.env["GONZALES_SCRATCH_REGISTRY"] = str(registry)
        result = self.stop("claude", session="other")
        self.assertFalse(self.continues("claude", result))
        self.assertIn("ignored", result.stderr)

    def test_no_registry_or_clean_registry_stops_quietly(self):
        self.assertFalse(self.continues("claude", self.stop("claude", session="other")))
        self.scratch.unlink()
        self.assertFalse(self.continues("codex", self.stop("codex")))

    def test_unsafe_registry_or_private_dir_is_ignored(self):
        real = self.private / "elsewhere"
        real.write_text(f"{self.scratch}\n")
        self.registry.unlink()
        self.registry.symlink_to(real)
        age_file(self.write("scratch-old", "", self.private), 15)
        age_file(self.write("precompact/old-20260101T000000Z.json", "{}", self.private), 15)
        (self.private / "precompact").chmod(0o700)
        before = tree_state(self.private)
        result = self.stop("claude")
        self.assertFalse(self.continues("claude", result))
        self.assertIn("ignored", result.stderr)
        self.assertEqual(tree_state(self.private), before)
        self.registry.unlink()
        self.registry.write_text(f"{self.scratch}\n")
        os.chmod(self.private, 0o755)
        result = self.stop("claude")
        self.assertFalse(self.continues("claude", result))
        self.assertIn("ignored", result.stderr)

    def test_registry_refresh_keeps_the_symlink_targets_mtime(self):
        target = age_file(self.write("registry-target", ""), 15)
        mtime = target.stat().st_mtime_ns
        payload = {"hook_event_name": "Stop", "session_id": "s1", "cwd": str(self.tmp)}
        wrapper = (
            "import sys\n"
            f"sys.path.insert(0, {str(HOOKS)!r})\n"
            "from scripts import check_scratch_cleanup as hook\n"
            "check = hook.hook_io.check_private\n"
            "def replace_registry(path, directory):\n"
            "    st = check(path, directory)\n"
            "    if not directory:\n"
            "        path.unlink()\n"
            f"        path.symlink_to({str(target)!r})\n"
            "    return st\n"
            "hook.hook_io.check_private = replace_registry\n"
            "sys.exit(hook.hook_io.run(hook.handle, 'Stop', 'Test registry replacement'))\n"
        )
        result = run_hook("check_scratch_cleanup.py", "codex", payload, self.env,
                          command=[sys.executable, "-B", "-c", wrapper, "--client", "codex"])
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "{}\n", ""))
        self.assertEqual(self.registry.readlink(), target)
        self.assertEqual(target.stat().st_mtime_ns, mtime)

    def test_warned_marker_is_not_followed_through_a_symlink(self):
        first = self.stop("claude")
        self.assertTrue(self.continues("claude", first))
        state = next(self.private.glob("scratch-s1.warned-*"))
        target = self.tmp / "victim"
        state.unlink()
        state.symlink_to(target)
        result = self.stop("claude")
        self.assertFalse(self.continues("claude", result))
        self.assertFalse(target.exists())

    def test_bounded_even_if_called_repeatedly(self):
        results = [self.continues("kiro", self.stop("kiro")) for _ in range(5)]
        self.assertEqual(results, [True, False, False, False, False])

    def test_stop_prunes_old_files_for_each_client(self):
        snapshots = self.private / "precompact"
        snapshots.mkdir(mode=0o700)
        missing = json.dumps({"repository": str(self.tmp / "gone"), "folder_present": True})
        fresh = age_file(self.write("fresh-20260101T000000Z.json", missing, snapshots), 1)
        fresh_temp = age_file(self.write(".snapshot.fresh.tmp", "", snapshots), 1)
        quiet = {"claude": "", "codex": "{}\n", "kiro": "",
                 "antigravity": '{"decision": "stop"}\n'}
        for client in CLIENTS:
            with self.subTest(client=client):
                old = age_file(self.write("scratch-old", "", self.private), 15)
                snapshot = age_file(self.write("old-20260101T000000Z.json", "{}", snapshots), 15)
                old_temp = age_file(self.write(".snapshot.old.tmp", "", snapshots), 15)
                result = self.stop(client, session="other")
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, quiet[client], ""))
                self.assertFalse(old.exists())
                self.assertFalse(snapshot.exists())
                self.assertFalse(old_temp.exists())
                self.assertCountEqual(snapshots.iterdir(), [fresh, fresh_temp])

    def test_poisoned_temp_entries_keep_stop_output_for_all_clients(self):
        snapshots = self.private / "precompact"
        for client in CLIENTS:
            for warning in (False, True):
                with self.subTest(client=client, warning=warning):
                    session = "s1" if warning else "other"
                    clean = self.stop(client, session=session)
                    self.assertEqual(self.continues(client, clean), warning)
                    for poison in ("entries", "symlink"):
                        with self.subTest(poison=poison):
                            for marker in self.private.glob("scratch-s1.warned-*"):
                                marker.unlink()
                            child = snapshots if poison == "entries" else self.tmp / "snapshots"
                            child.mkdir(mode=0o700)
                            old = age_file(self.write("old-20260101T000000Z.json", "{}", child), 15)
                            fifo_registry = self.private / "scratch-fifo"
                            os.mkfifo(fifo_registry)
                            age_file(fifo_registry, 15)
                            if warning:
                                registry = age_file(self.write("scratch-old", "", self.private), 15)
                                orphan = self.write("scratch-orphan.warned-" + "a" * 32, "", self.private)
                            if poison == "entries":
                                fifo_snapshot = child / "fifo-20260101T000000Z.json"
                                os.mkfifo(fifo_snapshot)
                                age_file(fifo_snapshot, 15)
                                invalid = self.write("bad-20260101T000000Z.json", "{", child)
                            else:
                                snapshots.symlink_to(child)
                            result = self.stop(client, session=session)
                            fifo_registry_kept = fifo_registry.exists()
                            old_kept = old.exists()
                            if poison == "entries":
                                poison_kept = fifo_snapshot.exists() and invalid.exists()
                            else:
                                poison_kept = snapshots.is_symlink()
                                snapshots.unlink()
                            fifo_registry.unlink(missing_ok=True)
                            shutil.rmtree(child)
                            self.assertEqual((result.returncode, result.stdout, result.stderr),
                                             (clean.returncode, clean.stdout, clean.stderr))
                            self.assertTrue(fifo_registry_kept)
                            self.assertTrue(poison_kept)
                            self.assertEqual(old_kept, poison == "symlink")
                            if warning:
                                self.assertFalse(registry.exists())
                                self.assertFalse(orphan.exists())
                    for marker in self.private.glob("scratch-s1.warned-*"):
                        marker.unlink()

    def test_stop_keeps_its_reminder_when_pruning_fails(self):
        clean = self.stop("codex")
        self.assertTrue(self.continues("codex", clean))
        payload = {"hook_event_name": "Stop", "session_id": "s1", "cwd": str(self.tmp)}
        for prune in ("prune_scratch", "prune_snapshots"):
            with self.subTest(prune=prune):
                marker, = self.private.glob("scratch-s1.warned-*")
                marker.unlink()
                result = run_hook_with_prune_failure("check_scratch_cleanup.py", "codex", "Stop",
                                                     payload, self.env, prune)
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (clean.returncode, clean.stdout, clean.stderr))

    def test_interrupted_pruning_leaves_the_reminder_for_the_next_stop(self):
        payload = {"hook_event_name": "Stop", "session_id": "s1", "cwd": str(self.tmp)}
        for prune in ("prune_scratch", "prune_snapshots"):
            with self.subTest(prune=prune):
                for marker in self.private.glob("*.warned-*"):
                    marker.unlink()
                interrupted = run_hook_with_prune_failure("check_scratch_cleanup.py", "codex", "Stop",
                                                          payload, self.env, prune, exit_code=137)
                self.assertEqual((interrupted.returncode, interrupted.stdout, interrupted.stderr),
                                 (137, "", ""))
                self.assertEqual(list(self.private.glob("*.warned-*")), [])
                retry = self.stop("codex")
                self.assertTrue(self.continues("codex", retry))
                self.assertIn(str(self.scratch), retry.stdout)

    def test_active_stop_and_ignored_registry_skip_pruning(self):
        snapshots = self.private / "precompact"
        snapshots.mkdir(mode=0o700)
        age_file(self.write("old-20260101T000000Z.json", "{}", snapshots), 15)
        age_file(self.write("scratch-old", "", self.private), 15)
        before = tree_state(self.private)
        for client in CLIENTS:
            with self.subTest(client=client):
                result = self.stop(client, active=True)
                self.assertFalse(self.continues(client, result))
                self.assertEqual(result.stderr, "")
                self.assertEqual(tree_state(self.private), before)
        self.env["GONZALES_SCRATCH_REGISTRY"] = str(self.tmp / "scratch-outside")
        result = self.stop("claude")
        self.assertFalse(self.continues("claude", result))
        self.assertEqual(result.stderr, "scratch registry ignored: "
                         f"GONZALES_SCRATCH_REGISTRY must name a scratch file inside {self.private}\n")
        self.assertEqual(tree_state(self.private), before)

    def test_stop_keeps_supplied_and_session_registries_and_their_markers(self):
        launcher = self.write("scratch-launcher", "", self.private)
        self.env["GONZALES_SCRATCH_REGISTRY"] = str(launcher)
        marker = ".warned-" + "1" * 32
        keep = [self.registry, launcher, self.write(self.registry.name + marker, "", self.private),
                self.write(launcher.name + marker, "", self.private)]
        similar = age_file(self.write("scratch-s10", "", self.private), 15)
        for path in keep:
            age_file(path, 15)
        result = self.stop("codex")
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "{}\n", ""))
        self.assertFalse(similar.exists())
        self.assertCountEqual(self.private.iterdir(), keep)
        launcher.unlink()
        keep.remove(launcher)
        result = self.stop("codex")
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "{}\n", ""))
        self.assertCountEqual(self.private.iterdir(), keep)

    def test_stop_keeps_current_registry_with_a_marker_like_name(self):
        session = "s1.warned-" + "3" * 32
        registry = self.private / f"scratch-{session}"
        self.registry.rename(registry)
        age_file(registry, 15)
        result = self.stop("claude", session=session)
        self.assertTrue(self.continues("claude", result))
        self.assertTrue(registry.is_file())

    def test_kiro_refreshes_old_registry_and_preserves_its_warning(self):
        age_file(self.registry, 15)
        recent = time.time() - 60
        first = self.stop("kiro")
        self.assertTrue(self.continues("kiro", first))
        self.assertGreater(self.registry.stat().st_mtime, recent)
        marker, = self.private.glob("scratch-s1.warned-*")
        age_file(self.registry, 15)
        age_file(marker, 15)
        second = self.stop("kiro")
        self.assertEqual((second.returncode, second.stdout, second.stderr), (0, "", ""))
        self.assertGreater(self.registry.stat().st_mtime, recent)
        self.assertTrue(marker.is_file())

    def test_concurrent_stops_prune_over_two_hundred_stale_files(self):
        snapshots = self.private / "precompact"
        snapshots.mkdir(mode=0o700)
        for n in range(105):
            age_file(self.write(f"scratch-old-{n}", "", self.private), 15)
            age_file(self.write(f"old-{n}-20260101T000000Z.json", "{}", snapshots), 15)
        with ThreadPoolExecutor(max_workers=8) as threads:
            calls = [threads.submit(self.stop, "codex", session=f"worker-{n}") for n in range(8)]
            for call in calls:
                result = call.result()
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "{}\n", ""))
        self.assertCountEqual(self.private.iterdir(), [snapshots, self.registry])
        self.assertEqual(list(snapshots.iterdir()), [])


class ProfileDeferralTest(TempDirTest):
    """The project guard stays silent only when the live profile config runs it."""

    AI_COMMIT = 'git commit -m "x" -m "Co-Authored-By: Claude <noreply@anthropic.com>"'

    def setUp(self):
        super().setUp()
        self.home = self.tmp / "home"
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(install_hooks.main(["--client", "all", "--home", str(self.home)]), 0)

    def project_decision(self, client, **extra_env):
        env = dict(os.environ, HOME=str(self.home))
        env.pop("CLAUDE_CONFIG_DIR", None)  # never inherit the developer's real config dir
        env.update(extra_env)
        result = run_hook("guard_git_policy.py", client, shell_payload(client, self.AI_COMMIT, self.tmp),
                          env, ["--defer-to-profile"])
        return decision_of(client, result)

    def edit(self, rel, change):
        path = self.home / rel
        doc = json.loads(path.read_text())
        change(doc)
        path.write_text(json.dumps(doc))

    def test_only_claude_defers_to_an_active_profile(self):
        for client, expected in (("claude", "allow"), ("kiro", "deny"),
                                 ("antigravity", "deny"), ("codex", "deny")):
            with self.subTest(client=client):
                self.assertEqual(self.project_decision(client), expected)
        env = dict(os.environ, HOME=str(self.home))
        env.pop("CLAUDE_CONFIG_DIR", None)
        unreadable = dict(shell_payload("claude", "", self.tmp), tool_input={"command": 7})
        result = run_hook("guard_git_policy.py", "claude", unreadable, env, ["--defer-to-profile"])
        self.assertEqual(decision_of("claude", result), "deny", "an unreadable command is denied before deferral")

    def test_only_the_current_registration_with_the_failure_key_defers(self):
        path, problem = self.home / CONFIG["claude"], install_hooks.profile_guard_problem
        original = path.read_bytes()
        old = install_hooks.command_for("claude", "profile", "guard_git_policy",
                                        self.home / hook_io.DEFAULT_SCRIPTS_DIR, path, fail_closed=False)
        with mock.patch.dict(os.environ, {"HOME": str(self.home)}):
            os.environ.pop("CLAUDE_CONFIG_DIR", None)
            self.assertEqual((self.project_decision("claude"), problem("claude")), ("allow", None))
            for change in (lambda h: h.pop("onFailure"), lambda h: h.update(command=old),
                           lambda h: h.update(onFailure="continue")):
                with self.subTest(change=change):
                    self.edit(CONFIG["claude"], lambda d: change(d["hooks"]["PreToolUse"][0]["hooks"][0]))
                    self.assertEqual(self.project_decision("claude"), "deny")
                    self.assertIn("does not register the profile git guard", problem("claude"))
                    path.write_bytes(original)

    def test_claude_deferral_reads_the_active_config_dir(self):
        self.assertEqual(self.project_decision("claude", CLAUDE_CONFIG_DIR=str(self.home / ".claude")), "allow")
        other = self.tmp / "other-claude-config"
        other.mkdir()
        self.assertEqual(self.project_decision("claude", CLAUDE_CONFIG_DIR=str(other)), "deny",
                         "the profile install in ~/.claude is not the active configuration")
        shutil.copy(self.home / CONFIG["claude"], other / "settings.json")
        self.assertEqual(self.project_decision("claude", CLAUDE_CONFIG_DIR=str(other)), "deny",
                         "its launcher checks ~/.claude/settings.json, not the active file")

    def test_disabled_or_removed_profile_hook_does_not_defer(self):
        self.edit(CONFIG["antigravity"],
                  lambda d: d["gonzales-harness-guard-git-policy"].update(enabled=False))
        self.edit(CONFIG["kiro"], lambda d: d["hooks"][0].update(enabled=False))
        self.edit(CONFIG["claude"], lambda d: d.update(disableAllHooks=True))
        for client in ("claude", "kiro", "antigravity"):
            with self.subTest(client=client):
                self.assertEqual(self.project_decision(client), "deny")

    def test_incomplete_or_ambiguous_profile_entry_does_not_defer(self):
        cases = (
            lambda d: d["hooks"]["PreToolUse"][0]["hooks"][0].update(type="prompt"),
            lambda d: d["hooks"]["PreToolUse"][0].update(matcher="Bash|Write"),
            lambda d: d["hooks"].update(PostToolUse=d["hooks"].pop("PreToolUse")),
            lambda d: d.update(disableAllHooks=True),
        )
        path = self.home / CONFIG["claude"]
        for change in cases:
            with self.subTest(change=change):
                original = path.read_bytes()
                self.edit(CONFIG["claude"], change)
                self.assertEqual(self.project_decision("claude"), "deny")
                path.write_bytes(original)
                self.assertEqual(self.project_decision("claude"), "allow")

    def test_both_published_files_must_be_readable(self):
        lib = self.home / ".local/share/gonzales-harness/hooks/lib/hook_io.py"
        lib.rename(lib.with_suffix(".bak"))
        self.assertEqual(self.project_decision("claude"), "deny")
        lib.with_suffix(".bak").rename(lib)
        self.assertEqual(self.project_decision("claude"), "allow")
        if os.getuid() != 0:
            script = self.home / ".local/share/gonzales-harness/hooks/scripts/guard_git_policy.py"
            script.chmod(0o000)
            self.addCleanup(script.chmod, 0o644)
            self.assertEqual(self.project_decision("claude"), "deny")

    def test_manifest_alone_is_not_trusted(self):
        self.edit(CONFIG["claude"], lambda d: d["hooks"].pop("PreToolUse"))
        self.assertTrue((self.home / ".local/share/gonzales-harness/hooks/installed.json").exists())
        self.assertEqual(self.project_decision("claude"), "deny")
        (self.home / ".local/share/gonzales-harness/hooks/scripts/guard_git_policy.py").unlink()
        self.assertEqual(self.project_decision("antigravity"), "deny")



DE880B3_PROFILE = "python3 -B {script} --client {client}"
DE880B3_PROJECT = {
    "claude": 'python3 -B "$CLAUDE_PROJECT_DIR/hooks/scripts/{name}.py" --client claude{extra}',
    "other": 'python3 -B "$(git rev-parse --show-toplevel)/hooks/scripts/{name}.py" --client {client}{extra}',
}


E944E1C_PROJECT = ROOT / "tests/fixtures/project-hooks-e944e1c"  # git show e944e1c:<project hook file>
E944E1C_OTHER_EVENTS = "0ba836c5ad906f0d45ca93b3daad87d123f3d69035c1e3b19582b483b07b073e"


def as_e944e1c(value, old):
    """A hook file as the installer at e944e1c wrote it: earlier lines, no onFailure key."""
    if isinstance(value, dict):
        return {k: as_e944e1c(v, old) for k, v in value.items() if k != "onFailure"}
    if isinstance(value, list):
        return [as_e944e1c(v, old) for v in value]
    return old.get(value, value) if isinstance(value, str) else value


class LauncherTest(TempDirTest):
    """Generated commands run the hook, handle failures, or step aside."""

    AI_COMMIT = 'git commit -m "x" -m "Co-Authored-By: Claude <noreply@anthropic.com>"'

    def make_project(self):
        project = self.tmp / "project"
        subprocess.run(["git", "init", "-q", str(project)], check=True)
        shutil.copytree(HOOKS / "lib", project / "hooks/lib")
        shutil.copytree(HOOKS / "scripts", project / "hooks/scripts")
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(install_hooks.main(["--client", "all", "--project", str(project)]), 0)
        return project

    def run_command(self, command, client, payload, cwd, **env):
        full = dict(os.environ, HOME=str(self.tmp / "empty-home"), TMPDIR=str(self.tmp_base))
        full.pop("CLAUDE_CONFIG_DIR", None)
        full.update(env)
        return subprocess.run(["/bin/sh", "-c", command], input=json.dumps(payload), text=True,
                              capture_output=True, cwd=str(cwd), env=full)

    def project_command(self, project, client, name="guard_git_policy", event="PreToolUse"):
        return [e[3] for e in install_hooks.entries(client, "project", None)
                if e[0] == name and e[1] == event][0]

    def test_project_guard_runs_then_steps_aside_when_the_checkout_drops_it(self):
        project = self.make_project()
        for client in CLIENTS:
            with self.subTest(client=client):
                command = self.project_command(project, client)
                payload = shell_payload(client, self.AI_COMMIT, project)
                env = {"CLAUDE_PROJECT_DIR": str(project)}
                self.assertEqual(decision_of(client, self.run_command(command, client, payload, project, **env)),
                                 "deny")
        shutil.rmtree(project / "hooks")
        for rel in PROJECT_FILES:
            (project / rel).unlink()
        for client in CLIENTS:
            with self.subTest(client=client, state="checkout without hooks"):
                command = self.project_command(project, client)
                result = self.run_command(command, client, shell_payload(client, self.AI_COMMIT, project),
                                          project, CLAUDE_PROJECT_DIR=str(project))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(decision_of(client, result), "allow")

    def test_damaged_active_project_install_keeps_protection_with_a_diagnostic(self):
        project = self.make_project()
        (project / "hooks/lib/hook_io.py").unlink()
        for client in CLIENTS:
            with self.subTest(client=client):
                command = self.project_command(project, client)
                result = self.run_command(command, client, shell_payload(client, "git status", project),
                                          project, CLAUDE_PROJECT_DIR=str(project))
                self.assertEqual(decision_of(client, result), "deny")
                self.assertIn("guard_git_policy", result.stderr)
                self.assertIn("restore", result.stderr)

    def test_damaged_non_guard_hook_never_blocks_or_loops(self):
        project = self.tmp / "unused"
        home = self.tmp / "home"
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(install_hooks.main(["--client", "all", "--home", str(home)]), 0)
        shutil.rmtree(home / ".local/share/gonzales-harness/hooks/scripts")
        for client in CLIENTS:
            config = home / CONFIG[client]
            for name, event, _m, command, _t in install_hooks.entries(
                    client, "profile", home / ".local/share/gonzales-harness/hooks", config):
                if event == "PreToolUse":
                    continue
                with self.subTest(client=client, hook=name):
                    payload = {"hook_event_name": event, "hookEventName": event, "cwd": str(self.tmp)}
                    result = self.run_command(command, client, payload, self.tmp)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn(name, result.stderr)
                    self.assertNotIn("block", result.stdout)
                    self.assertNotIn("continue", result.stdout)

    def test_damaged_profile_guard_denies_and_uninstalled_profile_steps_aside(self):
        home = self.tmp / """Clara's "profile" \\ local"""
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(install_hooks.main(["--client", "all", "--home", str(home)]), 0)
        commands = {}
        for client in CLIENTS:
            commands[client] = json.dumps(json.loads((home / CONFIG[client]).read_text()))
        scripts = home / ".local/share/gonzales-harness/hooks/scripts/guard_git_policy.py"
        scripts.rename(scripts.with_suffix(".bak"))
        for client in CLIENTS:
            command = install_hooks.command_for(client, "profile", "guard_git_policy",
                                                home / ".local/share/gonzales-harness/hooks",
                                                home / CONFIG[client])
            with self.subTest(client=client, state="damaged"):
                result = self.run_command(command, client, shell_payload(client, "git status", self.tmp),
                                          self.tmp, HOME=str(home))
                self.assertEqual(decision_of(client, result), "deny")
                self.assertIn("install_hooks.py", result.stderr)
        scripts.with_suffix(".bak").rename(scripts)
        with redirect_stdout(out):
            self.assertEqual(install_hooks.main(["--client", "all", "--home", str(home), "--uninstall"]), 0)
        for client in CLIENTS:
            command = install_hooks.command_for(client, "profile", "guard_git_policy",
                                                home / ".local/share/gonzales-harness/hooks",
                                                home / CONFIG[client])
            with self.subTest(client=client, state="uninstalled, session still running"):
                result = self.run_command(command, client, shell_payload(client, "git status", self.tmp),
                                          self.tmp, HOME=str(home))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(decision_of(client, result), "allow")

    def test_uninstalling_one_profile_retires_its_cached_launcher(self):
        home = self.tmp / "home"
        scripts = home / hook_io.DEFAULT_SCRIPTS_DIR
        with redirect_stdout(io.StringIO()):
            self.assertEqual(install_hooks.main(["--client", "all", "--home", str(home)]), 0)
            command = install_hooks.command_for("codex", "profile", "guard_git_policy",
                                                scripts, home / CONFIG["codex"])
            self.assertEqual(install_hooks.main(["--client", "codex", "--home", str(home),
                                                 "--uninstall"]), 0)
        self.assertTrue((scripts / "scripts/guard_git_policy.py").is_file())
        result = self.run_command(command, "codex", shell_payload("codex", self.AI_COMMIT, self.tmp),
                                  self.tmp, HOME=str(home))
        self.assertEqual(decision_of("codex", result), "allow")

    def bare_path(self, python=""):
        """A PATH folder that holds git and grep, plus an optional python3 stub."""
        folder = self.tmp / "bin"
        folder.mkdir(exist_ok=True)
        for tool in ("git", "grep"):
            (folder / tool).exists() or os.symlink(shutil.which(tool), folder / tool)
        if python:
            self.write("bin/python3", "#!/bin/sh\n" + python).chmod(0o755)
        return str(folder)

    def test_guard_lines_deny_and_other_events_do_not_without_python3(self):
        project, home = self.make_project(), self.tmp / "home"
        with redirect_stdout(io.StringIO()):
            self.assertEqual(install_hooks.main(["--client", "all", "--home", str(home)]), 0)
        env = {"PATH": self.bare_path(), "HOME": str(home), "CLAUDE_PROJECT_DIR": str(project)}
        for shell in ("/bin/sh", "/bin/bash"):
            for client in CLIENTS:
                entries = (install_hooks.entries(client, "profile", home / hook_io.DEFAULT_SCRIPTS_DIR, home / CONFIG[client])
                           + install_hooks.entries(client, "project", None))
                self.assertEqual([entry[1] for entry in entries].count("PreToolUse"), 3)
                for name, event, _matcher, command, _timeout in entries:
                    with self.subTest(shell=shell, client=client, name=name):
                        result = subprocess.run([shell, "-c", command], input="{}", text=True,
                                                capture_output=True, cwd=str(project), env=env)
                        if event != "PreToolUse":
                            self.assertEqual((result.returncode, result.stdout), (127, ""))
                            continue
                        self.assertEqual(decision_of(client, result), "deny")
                        for part in (f"gonzales-harness: {name} could not run because python3 was not found",
                                     "python3 3.9 or later", "docs/hooks.md#turn-hooks-off", "Leave the hook installed."):
                            self.assertIn(part, reason_of(client, result))
        self.assertIn("\n## Turn hooks off\n", (ROOT / "docs/hooks.md").read_text(encoding="utf-8"))

    def test_script_result_passes_through_and_a_stopped_interpreter_is_one_denial(self):
        project = self.make_project()
        stopped = hook_io.guard_failure("codex", "guard_git_policy", hook_io.INTERPRETER_STOPPED).stderr
        self.assertIn("could not decide (python3 stopped before the hook decided)", stopped)
        for client in CLIENTS:
            def run(payload, **env):
                return self.run_command(self.project_command(project, client), client, payload, project,
                                        CLAUDE_PROJECT_DIR=str(project), **env)
            with self.subTest(client=client):
                allowed, failed = run(shell_payload(client, "git status", project)), run([])
                self.assertEqual((allowed.returncode, allowed.stdout),
                                 (0, '{"decision": "allow"}\n' if client == "antigravity" else ""))
                self.assertEqual(decision_of(client, failed), "deny")
                self.assertIn("could not decide (stdin JSON must be an object)", reason_of(client, failed))
            with self.subTest(client=client, status=0):
                silent = run({}, PATH=self.bare_path("exit 0\n"))
                if client == "antigravity":
                    self.assertEqual(decision_of(client, silent), "deny")
                    self.assertIn(stopped, reason_of(client, silent))
                else:
                    self.assertEqual((silent.returncode, silent.stdout), (0, ""))
            for status in (1, 2, 126):
                with self.subTest(client=client, status=status):
                    result = run({}, PATH=self.bare_path(f"echo noise\necho trace >&2\nexit {status}\n"))
                    self.assertEqual(decision_of(client, result), "deny")
                    self.assertNotIn("noise", result.stdout)
                    if status == 2 and client in ("codex", "kiro"):
                        self.assertEqual(result.stderr, "trace\n", "the script's own denial passes through")
                    else:
                        self.assertIn(stopped, reason_of(client, result))

    def test_other_events_keep_the_lines_generated_at_e944e1c(self):
        scripts, config, kept = Path("/h/s"), Path("/h/c.json"), []
        for client in CLIENTS:
            for name, event, _matcher, command, _timeout in install_hooks.entries(client, "profile", scripts, config):
                old = install_hooks.command_for(client, "profile", name, scripts, config, fail_closed=False)
                self.assertEqual((command == old, "exec python3" in command, "exec python3 -B" in old),
                                 (event != "PreToolUse", event != "PreToolUse", True), (client, name))
                self.assertNotIn("'\"'\"'", command, "an apostrophe in a reason makes the line unreadable")
                kept += [command] if event != "PreToolUse" else []
        self.assertEqual((len(kept), hashlib.sha256("\n".join(kept).encode()).hexdigest()), (9, E944E1C_OTHER_EVENTS))


class E944e1cUpgradeTest(TempDirTest):
    """Files written by the installer at e944e1c are replaced on install and emptied on uninstall."""

    def test_install_replaces_and_uninstall_removes_the_e944e1c_lines(self):
        for flag, base, scope, rels in (("--home", self.tmp / "home", "profile", tuple(CONFIG.values())),
                                        ("--project", self.tmp / "project", "project", PROJECT_FILES)):
            def installer(*extra):
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(install_hooks.main(["--client", "all", flag, str(base), *extra]), 0)
            scripts = base / hook_io.DEFAULT_SCRIPTS_DIR if scope == "profile" else None
            installer()
            current = [(base / rel).read_bytes() for rel in rels]
            self.assertEqual([data.count(b"onFailure") for data in current], [1 if scope == "profile" else 2, 0, 0, 0])
            guards = json.loads(current[0])["hooks"]["PreToolUse"]
            self.assertEqual([h.get("onFailure") for g in guards for h in g["hooks"]], ["block"] * len(guards))
            for uninstall in ((), ("--uninstall",)):
                for client, rel in zip(CLIENTS, rels):
                    path = base / rel if scope == "profile" else None
                    old = {e[3]: install_hooks.command_for(client, scope, e[0], scripts, path, fail_closed=False)
                           for e in install_hooks.entries(client, scope, scripts, path)}
                    (base / rel).write_bytes(install_hooks.dump_json(as_e944e1c(json.loads((base / rel).read_text()), old)))
                    if scope == "project":
                        self.assertEqual((base / rel).read_bytes(), (E944E1C_PROJECT / f"{client}.json").read_bytes())
                installer(*uninstall)
                if not uninstall:
                    self.assertEqual([(base / rel).read_bytes() for rel in rels], current)
            self.assertEqual([p for p in base.rglob("*") if p.is_file() and "gonzales-harness" in p.read_text()], [])


class LegacyCommandUpgradeTest(TempDirTest):
    """Command lines generated by de880b3 are upgraded and removed; lookalikes stay."""

    def test_profile_upgrade_and_uninstall(self):
        home = self.tmp / "home"
        scripts = home / ".local/share/gonzales-harness/hooks"
        third = {"type": "command", "command": "python3 -B /opt/other/guard_git_policy.py --client claude"}
        old = DE880B3_PROFILE.format(script=scripts / "scripts/guard_git_policy.py", client="claude")
        doc = {"hooks": {"PreToolUse": [
            {"matcher": "Bash", "hooks": [third]},
            {"matcher": "Bash", "hooks": [{"type": "command", "command": old, "timeout": 30}]}]}}
        path = self.write(".claude/settings.json", json.dumps(doc), home)
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(install_hooks.main(["--client", "claude", "--home", str(home)]), 0)
        text = path.read_text()
        self.assertNotIn(json.dumps(old)[1:-1], text)
        groups = json.loads(text)["hooks"]["PreToolUse"]
        self.assertEqual(groups[0], {"matcher": "Bash", "hooks": [third]})
        self.assertEqual(sum("guard_git_policy" in h["command"] for g in groups[1:] for h in g["hooks"]), 1)
        doc["hooks"]["PreToolUse"][1]["hooks"][0]["command"] = old
        path.write_text(json.dumps(doc))
        with redirect_stdout(out):
            self.assertEqual(install_hooks.main(["--client", "claude", "--home", str(home), "--uninstall"]), 0)
        self.assertEqual(json.loads(path.read_text()), {"hooks": {"PreToolUse": [{"matcher": "Bash",
                                                                                   "hooks": [third]}]}})

    def test_project_upgrade_for_every_client(self):
        project = self.tmp / "project"
        for client in CLIENTS:
            name, extra = "guard_git_policy", " --defer-to-profile"
            template = DE880B3_PROJECT["claude" if client == "claude" else "other"]
            old = template.format(name=name, client=client, extra=extra)
            matcher = hook_io.MATCHERS[client]["shell"]
            handler = {"type": "command", "command": old, "timeout": 30}
            if client == "antigravity":
                doc = {"gonzales-harness-guard-git-policy": {"PreToolUse": [{"matcher": matcher,
                                                                             "hooks": [handler]}]},
                       "team": {"Stop": [{"type": "command", "command": "echo team"}]}}
            elif client == "kiro":
                doc = {"version": "v1", "hooks": [{"name": "gonzales-harness-guard-git-policy",
                                                   "trigger": "PreToolUse", "matcher": matcher,
                                                   "action": {"type": "command", "command": old},
                                                   "timeout": 30}]}
            else:
                doc = {"hooks": {"PreToolUse": [{"matcher": matcher, "hooks": [handler]},
                                                {"matcher": matcher, "hooks": [
                                                    {"type": "command", "command": "echo team"}]}]}}
            rel = {"claude": ".claude/settings.json", "codex": ".codex/hooks.json",
                   "kiro": ".kiro/hooks/gonzales-harness-project.json", "antigravity": ".agents/hooks.json"}[client]
            self.write(rel, json.dumps(doc), project)
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(install_hooks.main(["--client", "all", "--project", str(project)]), 0)
        for client, rel in zip(CLIENTS, PROJECT_FILES):
            with self.subTest(rel=rel):
                commands = re.findall(r'"command":\s*("(?:[^"\\]|\\.)*")', (project / rel).read_text())
                commands = [json.loads(c) for c in commands]
                current = install_hooks.command_for(client, "project", "guard_git_policy", None, None)
                self.assertEqual(commands.count(current), 1, "the de880b3 line became one current entry")
                self.assertFalse([c for c in commands if c.startswith("python3 -B ")],
                                 "no de880b3 command line is left")
        self.assertIn("echo team", (project / ".codex/hooks.json").read_text())
        self.assertIn("echo team", (project / ".agents/hooks.json").read_text())
        with redirect_stdout(out):
            self.assertEqual(install_hooks.main(["--client", "all", "--project", str(project), "--uninstall"]), 0)
        self.assertEqual(json.loads((project / ".codex/hooks.json").read_text()), {"hooks": {"PreToolUse": [
            {"matcher": "Bash", "hooks": [{"type": "command", "command": "echo team"}]}]}})
        self.assertEqual(json.loads((project / ".agents/hooks.json").read_text()),
                         {"team": {"Stop": [{"type": "command", "command": "echo team"}]}})
        self.assertFalse((project / ".kiro/hooks/gonzales-harness-project.json").exists())


PROJECT_FILES = (".claude/settings.json", ".codex/hooks.json",
                 ".kiro/hooks/gonzales-harness-project.json", ".agents/hooks.json")


class ProjectHooksTest(TempDirTest):
    def test_committed_project_hook_files_match_the_installer(self):
        for rel in PROJECT_FILES:
            self.write(rel, (ROOT / rel).read_text(encoding="utf-8"))
        out = io.StringIO()
        with redirect_stdout(out):
            code = install_hooks.main(["--client", "all", "--project", str(self.tmp), "--dry-run"])
        self.assertEqual(code, 0)
        self.assertEqual(out.getvalue().count("unchanged"), 4, out.getvalue())

    def test_project_hooks_are_valid_and_point_at_existing_scripts(self):
        for rel in PROJECT_FILES:
            with self.subTest(rel=rel):
                text = (ROOT / rel).read_text(encoding="utf-8")
                json.loads(text)
                names = set(re.findall(r"hooks/scripts/(\w+)\.py", text))
                self.assertEqual(names, {"guard_git_policy", "guard_canonical_sources"})
                for name in names:
                    self.assertTrue((SCRIPTS / f"{name}.py").is_file())
                self.assertIn('out=$(python3 -B \\"$s\\" --client', text)
                self.assertNotIn("exec python3", text)
                self.assertIn("--defer-to-profile", text)
                self.assertNotIn(".local/share", text)

    def test_project_and_profile_sets_do_not_run_twice(self):
        for client in CLIENTS:
            profile = {e[0] for e in install_hooks.entries(client, "profile", Path("/x"), Path("/c"))}
            project = {e[0] for e in install_hooks.entries(client, "project", None)}
            self.assertEqual(profile & project, {"guard_git_policy"})
            self.assertNotIn("guard_canonical_sources", profile)
            for entry in install_hooks.entries(client, "project", None):
                self.assertEqual("--defer-to-profile" in entry[3], entry[0] == "guard_git_policy")

    def test_project_guard_defers_when_profile_registered_it(self):
        home = self.tmp / "home"
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(install_hooks.main(["--client", "claude", "--home", str(home)]), 0)
        command = json.loads((ROOT / ".claude/settings.json").read_text())["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        payload = shell_payload("claude", 'git commit -m "x" -m "Co-Authored-By: Claude <noreply@anthropic.com>"',
                                self.tmp)
        env = dict(os.environ, HOME=str(home), CLAUDE_PROJECT_DIR=str(ROOT))
        env.pop("CLAUDE_CONFIG_DIR", None)  # This fixture uses each temporary HOME's default settings.
        result = subprocess.run(["/bin/sh", "-c", command], input=json.dumps(payload), text=True,
                                capture_output=True, env=env)
        self.assertEqual(decision_of("claude", result), "allow", "profile copy runs instead")
        env["HOME"] = str(self.tmp / "empty-home")
        result = subprocess.run(["/bin/sh", "-c", command], input=json.dumps(payload), text=True,
                                capture_output=True, env=env)
        self.assertEqual(decision_of("claude", result), "deny")

    def test_antigravity_project_command_runs_from_the_agents_folder(self):
        project = self.tmp / "project"
        subprocess.run(["git", "init", "-q", str(project)], check=True)
        shutil.copytree(HOOKS / "lib", project / "hooks/lib")
        shutil.copytree(HOOKS / "scripts", project / "hooks/scripts")
        shutil.copy(ROOT / ".agents/hooks.json", self.write(".agents/hooks.json", "", project))
        doc = json.loads((project / ".agents/hooks.json").read_text(encoding="utf-8"))
        handler = doc["gonzales-harness-guard-git-policy"]["PreToolUse"][0]["hooks"][0]
        payload = shell_payload("antigravity", ProfileDeferralTest.AI_COMMIT, project)
        env = dict(os.environ, HOME=str(self.tmp / "empty-home"))
        env.pop("GIT_DIR", None)
        result = subprocess.run(["/bin/sh", "-c", handler["command"]], input=json.dumps(payload), text=True,
                                capture_output=True, cwd=str(project / ".agents"), env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["decision"], "deny")

    def test_post_edit_template_is_opt_in_and_valid(self):
        template = json.loads((HOOKS / "templates/ub-mode-post-edit.json").read_text(encoding="utf-8"))
        self.assertEqual(set(template) - {"description"}, set(CLIENTS))
        self.assertIn("Opt-in", template["description"])
        self.assertNotIn("templates", (HOOKS / "install_hooks.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
