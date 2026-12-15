import json
import os
from pathlib import Path
import pty
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
import unittest


ROOT = Path(__file__).resolve().parents[1]
START = b"<!-- project-guidelines:start -->"
END = b"<!-- project-guidelines:end -->"
DESTINATIONS = {
    "claude": ("Claude Code", ".claude/skills", ".claude/rules/project-guidelines.md"),
    "codex": ("Codex", ".agents/skills", ".codex/AGENTS.md"),
    "kiro": ("Kiro", ".kiro/skills", ".kiro/steering/project-guidelines.md"),
    "antigravity": ("Antigravity", ".gemini/config/skills", ".gemini/AGENTS.md"),
}
ANTHROPIC_SOURCE = "anthropics/claude-plugins-official"
ANTHROPIC_MARKET = "claude-plugins-official"
CODEX_ANTHROPIC_PLUGINS = (
    "code-review", "context7", "frontend-design", "playwright", "ralph-loop", "terraform",
)
NATIVE_PLUGINS = {
    "agy": ("plugin", "antigravity-plugins-partners", ("context7", "superpowers")),
    "kiro-cli": ("powers", "", ("context7", "terraform")),
}
NATIVE_PROBES = {
    "agy": ["agy", "plugin", "--help"],
    "kiro-cli": ["kiro-cli", "powers", "install", "--help"],
}
VENDORS = ("claude", "codex", "agy", "kiro-cli")
AGENT_NAMES = ("adversarial-reviewer", "change-reviewer", "coding-worker",
               "interface-designer", "researcher", "verifier")
# client -> (committed project projection, profile agent file, profile hook file)
LAYERS = {
    "claude": (".claude/agents/{}.md", ".claude/agents/{}.md", ".claude/settings.json"),
    "codex": (".codex/agents/{}.toml", ".codex/agents/{}.toml", ".codex/hooks.json"),
    "kiro": (".kiro/agents/{}.json", ".kiro/agents/{}.json",
             ".kiro/hooks/gonzales-harness-profile.json"),
    "antigravity": (".agents/agents/{}.md", ".gemini/config/agents/{}.md",
                    ".gemini/config/hooks.json"),
}
HOOK_SCRIPTS = Path(".local/share/gonzales-harness/hooks")
AI_COMMIT = "git commit -m 'x' -m 'Co-Authored-By: Claude <noreply@anthropic.com>'"
DRAWIO_BROKEN = '<mxfile><diagram><mxGraphModel><root><mxCell id="0"/></root></mxGraphModel></diagram></mxfile>\n'


def registered_commands(client, doc, event, name):
    """Commands the profile hook file registers for one managed hook."""
    if client == "kiro":
        return [h["action"]["command"] for h in doc["hooks"]
                if h["trigger"] == event and h["name"] == f"gonzales-harness-{name.replace('_', '-')}"]
    if client == "antigravity":
        block = doc.get(f"gonzales-harness-{name.replace('_', '-')}", {})
        return [h["command"] for group in block.get(event, []) for h in group.get("hooks", [group])]
    return [h["command"] for group in doc.get("hooks", {}).get(event, [])
            for h in group["hooks"] if f"/scripts/{name}.py" in h["command"]]


def shell_payload(client, command, cwd):
    if client == "antigravity":
        return {"hookEventName": "PreToolUse", "conversationId": "c1", "cwd": str(cwd),
                "toolCall": {"id": "t1", "name": "run_command",
                             "args": {"CommandLine": command, "Cwd": str(cwd)}}}
    tool = {"claude": "Bash", "codex": "Bash", "kiro": "execute_bash"}[client]
    return {"hook_event_name": "PreToolUse", "session_id": "s1", "cwd": str(cwd),
            "tool_name": tool, "tool_input": {"command": command}}


def write_payload(client, path, cwd):
    if client == "antigravity":
        return {"hookEventName": "PostToolUse", "conversationId": "c1", "cwd": str(cwd),
                "toolCall": {"name": "write_file", "args": {"Path": str(path), "Content": "x"}}}
    if client == "codex":
        return {"hook_event_name": "PostToolUse", "session_id": "s1", "cwd": str(cwd),
                "tool_name": "apply_patch",
                "tool_input": {"command": f"*** Begin Patch\n*** Update File: {path}\n@@\n-a\n+b\n"
                                          "*** End Patch\n"}}
    tool, key = {"claude": ("Write", "file_path"), "kiro": ("fs_write", "path")}[client]
    return {"hook_event_name": "PostToolUse", "session_id": "s1", "cwd": str(cwd),
            "tool_name": tool, "tool_input": {key: str(path), "content": "x"}}


def denied(client, result):
    """True when a PreToolUse result denies in the client's own contract.

    An allow is exit 0 with no output (Claude) or exit 0 (Codex, Kiro)."""
    if not result.stdout.strip() and result.returncode == 0:
        return False
    if client == "claude":
        return json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"
    if client == "antigravity":
        return json.loads(result.stdout)["decision"] == "deny"
    return result.returncode == 2 and bool(result.stderr.strip())


def native_installs(cli):
    group, catalog, ids = NATIVE_PLUGINS[cli]
    return [[cli, group, "install", f"{plugin}@{catalog}" if catalog else plugin]
            for plugin in ids]


def all_catalog_calls():
    claude_ids = (*CODEX_ANTHROPIC_PLUGINS, "superdesign", "superpowers")
    return [
        ["claude", "plugin", "marketplace", "add", ANTHROPIC_SOURCE, "--scope", "user"],
        *[["claude", "plugin", "install", f"{plugin}@{ANTHROPIC_MARKET}", "--scope", "user", "-y"]
          for plugin in claude_ids],
        ["codex", "plugin", "marketplace", "add", ANTHROPIC_SOURCE],
        *[["codex", "plugin", "add", f"{plugin}@{ANTHROPIC_MARKET}"]
          for plugin in CODEX_ANTHROPIC_PLUGINS],
        ["codex", "plugin", "marketplace", "add", "superdesigndev/superdesign-skill"],
        ["codex", "plugin", "add", "superdesign@superdesign"],
        ["codex", "plugin", "add", "superpowers@openai-api-curated"],
        *NATIVE_PROBES.values(),
        *native_installs("agy"), *native_installs("kiro-cli"),
    ]


class SetupTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        # Physical path: the hook installer refuses a symlinked folder above HOME
        # (macOS /var is a link to /private/var).
        self.work = Path(work.name).resolve()
        self.profile = self.work / "profile"
        self.bin = self.work / "bin"
        self.profile.mkdir()
        self.bin.mkdir()
        commands = (
            "awk basename bash cat chmod cmp cp date diff dirname find grep head "
            "mkdir mktemp mv readlink rm rmdir sed stat tail tr wc"
        )
        for name in commands.split():
            (self.bin / name).symlink_to(shutil.which(name, path=os.defpath))
        # The subagent and hook installers need Python 3.9+ (setup.sh checks it).
        (self.bin / "python3").symlink_to(sys.executable)
        self.env = {
            "HOME": str(self.profile),
            "PATH": str(self.bin),
            "TMPDIR": str(self.work),
            "LC_ALL": "C",
            "CALL_LOG": str(self.work / "calls.jsonl"),
            "CLAUDE_CONFIG_DIR": str(self.profile / ".claude"),
            "CODEX_HOME": str(self.profile / ".codex"),
            "XDG_CONFIG_HOME": str(self.profile / ".config"),
            "XDG_DATA_HOME": str(self.profile / ".local/share"),
            "XDG_CACHE_HOME": str(self.profile / ".cache"),
            "XDG_STATE_HOME": str(self.profile / ".local/state"),
        }

    def isolated_env(self, home=None):
        """self.env with HOME and the client config folders inside the same profile."""
        home = Path(home or self.env["HOME"])
        env = dict(self.env, HOME=str(home))
        env.update(CLAUDE_CONFIG_DIR=str(home / ".claude"), CODEX_HOME=str(home / ".codex"))
        return env

    def setup_cli(self, *args, input_text=""):
        return subprocess.run(
            [str(ROOT / "setup.sh"), *args], cwd=ROOT, env=self.isolated_env(),
            input=input_text, capture_output=True, text=True, timeout=30,
        )

    def snapshot_profile(self):
        snapshot = {}
        for path in (self.profile, *self.profile.rglob("*")):
            info = path.lstat()
            data = None
            if path.is_symlink():
                data = os.readlink(path)
            elif path.is_file():
                data = path.read_bytes()
            snapshot[path.relative_to(self.profile)] = (info.st_mode, info.st_mtime_ns, data)
        return snapshot

    def fake_vendor(self, name):
        path = self.bin / name
        path.write_text("#!" + sys.executable + "\n" + """
import json, os, sys
from pathlib import Path

call = [Path(sys.argv[0]).name, *sys.argv[1:]]
with open(os.environ["CALL_LOG"], "a") as stream:
    stream.write(json.dumps(call) + "\\n")
if call == json.loads(os.environ.get("FAIL_CALL", "null")):
    print(os.environ.get("FAIL_REASON", "catalog unavailable"), file=sys.stderr)
    sys.exit(1)
if call == ["agy", "plugin", "--help"]:
    print("  list    List installed plugins", file=sys.stderr)
    if not os.environ.get("AGY_WITHOUT_INSTALL"):
        print("  install <target>   Install a plugin", file=sys.stderr)
""")
        path.chmod(0o755)

    def plugin_calls(self):
        log = Path(self.env["CALL_LOG"])
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

    def test_malformed_guidelines(self):
        dest = self.profile / ".codex/AGENTS.md"
        dest.parent.mkdir()
        cases = (
            END + b"\n" + START,
            START,
            END,
            START + b"\n" + END + b"\n" + START + b"\n" + END,
            START + b"\n" + START + b"\n" + END,
            b"texto " + START + b"\n" + END,
            b"texto\x00" + START + b"\ntexto\x00" + END,
        )
        for markers in cases:
            for flags in ((), ("--dry-run",)):
                with self.subTest(markers=markers, flags=flags):
                    original = b"antes\r\n" + markers + b"\ndepois sem quebra"
                    dest.write_bytes(original)
                    result = self.setup_cli("--codex", "--no-plugins", *flags)
                    self.assertEqual(dest.read_bytes(), original)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(str(dest), result.stderr)
                    self.assertIn("marcador", result.stderr)

    def test_valid_guidelines(self):
        dest = self.profile / ".codex/AGENTS.md"
        args = ("--codex", "--no-plugins")
        result = self.setup_cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        block = dest.read_bytes()
        self.assertTrue(block.startswith(START + b"\n"))
        self.assertTrue(block.endswith(END + b"\n"))
        self.assertIn((ROOT / "guidelines/AGENTS.md").read_bytes(), block)

        unmarked = "anotações\r\nsem quebra".encode()
        prefix = "notas e acentuação\r\n".encode()
        old_block = START + b"\r\nantigo\r\n" + END
        cases = [(unmarked, unmarked + b"\n\n" + block)]
        cases += [
            (prefix + old_block + suffix, prefix + block[:-1] + suffix)
            for suffix in (b"\r\ntexto", b"\ntexto\n", b"")
        ]
        binary_prefix = b"user\x00notes\xff\r\n"
        binary_suffix = b"\r\nmore\x00notes\xff"
        cases.append((binary_prefix + old_block + binary_suffix,
                      binary_prefix + block[:-1] + binary_suffix))
        dest.chmod(0o640)
        for original, expected in cases:
            with self.subTest(original=original):
                dest.write_bytes(original)
                result = self.setup_cli(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")
                self.assertEqual(dest.read_bytes(), expected)
                self.assertEqual(stat.S_IMODE(dest.stat().st_mode), 0o640)
                before = dest.stat().st_mtime_ns
                result = self.setup_cli(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(dest.stat().st_mtime_ns, before)
                self.assertEqual(dest.read_bytes(), expected)

        original = prefix + old_block + b"\n" + b"x" * 262144
        dest.write_bytes(original)
        snapshot = self.snapshot_profile()
        result = self.setup_cli(*args, "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("(substituir o bloco existente)", result.stdout)
        self.assertEqual(self.snapshot_profile(), snapshot)

    def test_guidelines_source_without_final_newline_is_reinstallable(self):
        repo = self.work / "checkout"
        (repo / "guidelines").mkdir(parents=True)
        (repo / "skills").mkdir()
        script = shutil.copy2(ROOT / "setup.sh", repo / "setup.sh")
        source = b"first rule\nlast rule without newline"
        (repo / "guidelines/AGENTS.md").write_bytes(source)
        # This checkout has no agents/ or hooks/, only the two layers under test.
        args = [script, "--all", "--no-plugins", "--no-agents", "--no-hooks"]
        result = subprocess.run(args, env=self.env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        for _, _, rules in DESTINATIONS.values():
            self.assertTrue((self.profile / rules).read_bytes().endswith(source + b"\n" + END + b"\n"))
        snapshot = self.snapshot_profile()
        result = subprocess.run(args, env=self.env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.snapshot_profile(), snapshot)

    def test_interrupt_during_staging_preserves_notes_and_removes_temps(self):
        original = b"personal notes\n"
        for name in ("cp", "cat"):
            with self.subTest(phase=name), tempfile.TemporaryDirectory(dir=self.work) as home:
                profile = Path(home)
                dest = profile / DESTINATIONS["codex"][2]
                dest.parent.mkdir()
                dest.write_bytes(original)
                command = self.bin / name
                real_command = os.readlink(command)
                command.unlink()
                # Each setup runs in its own process group, as if interrupted from a terminal.
                command.write_text(
                    "#!/bin/bash\n"
                    'case "$*" in *"/.install."*|*"/project-guidelines."*) kill -INT 0; exit 130 ;; esac\n'
                    f'exec "{real_command}" "$@"\n'
                )
                command.chmod(0o755)
                try:
                    result = subprocess.run(
                        [str(ROOT / "setup.sh"), "--codex", "--no-plugins"],
                        env=dict(self.env, HOME=home, TMPDIR=home), capture_output=True, text=True,
                        start_new_session=True, timeout=30,
                        preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL),
                    )
                finally:
                    command.unlink()
                    command.symlink_to(real_command)
                self.assertIn(result.returncode, (-signal.SIGINT, 128 + signal.SIGINT))
                self.assertEqual(dest.read_bytes(), original)
                for pattern in (".install.*", ".guidelines.*", "project-guidelines.*"):
                    self.assertEqual(list(profile.rglob(pattern)), [])

    def test_guidelines_clean_temps_with_a_configured_tmpdir(self):
        temp = self.work / "allowed temporary files"
        temp.mkdir()
        self.env["TMPDIR"] = str(temp)
        mktemp = self.bin / "mktemp"
        mktemp.unlink()
        mktemp.write_text('#!/bin/bash\n[ "$#" -gt 0 ] || exit 1\nexec /usr/bin/mktemp "$@"\n')
        mktemp.chmod(0o755)
        result = self.setup_cli("--codex", "--no-plugins", "--no-agents", "--no-hooks")
        self.assertEqual(result.returncode, 0, result.stderr)
        dest = self.profile / ".codex/AGENTS.md"
        self.assertTrue(dest.is_file())
        self.assertEqual(list(dest.parent.iterdir()), [dest])
        self.assertEqual(list(temp.iterdir()), [])

    def test_guideline_copy_and_publish_failures_keep_original_and_continue(self):
        faults = (
            ("cat", 75, '''
if [[ "$1" == "$TMPDIR"/project-guidelines.* ]] && grep -q '^personal notes' "$1"; then
    echo "simulated final copy error" >&2
    exit 75
fi
'''),
            ("mv", 76, '''
case "${!#}" in
    "$HOME/.codex"|"$HOME/.codex/"|"$HOME/.codex/AGENTS.md")
        echo "simulated publish error" >&2
        exit 76
        ;;
esac
'''),
        )
        for name, status, stub in faults:
            with self.subTest(command=name), tempfile.TemporaryDirectory(dir=self.work) as home:
                self.env["HOME"] = home
                dest = Path(home) / DESTINATIONS["codex"][2]
                dest.parent.mkdir()
                original = b"personal notes to preserve\r\n"
                dest.write_bytes(original)
                dest.chmod(0o640)
                before = dest.stat()
                command = self.bin / name
                real_command = os.readlink(command)
                command.unlink()
                command.write_text("#!/bin/bash\n" + stub + f'exec "{real_command}" "$@"\n')
                command.chmod(0o755)
                try:
                    result = self.setup_cli("--codex", "--kiro", "--no-plugins", "--no-agents", "--no-hooks")
                finally:
                    command.unlink()
                    command.symlink_to(real_command)

                self.assertEqual(dest.read_bytes(), original)
                self.assertEqual(dest.stat().st_mode, before.st_mode)
                self.assertEqual(dest.stat().st_mtime_ns, before.st_mtime_ns)
                self.assertEqual(list(dest.parent.iterdir()), [dest])
                self.assertEqual(list(self.work.glob("project-guidelines.*")), [])
                self.assertEqual(result.returncode, 1)
                summary = result.stderr.partition("Falhas na configuração")[2]
                self.assertIn(f"Codex / {dest} — status {status}", summary)
                self.assertIn("simulated", summary)
                self.assertTrue((Path(home) / DESTINATIONS["kiro"][2]).is_file())

    def test_guidelines_follow_relative_file_and_directory_links(self):
        dest = self.profile / DESTINATIONS["antigravity"][2]
        dest.parent.mkdir()
        rules = self.profile / "Instruções pessoais"
        rules.mkdir()
        target = rules / "Minhas regras.md"
        original = "anotações pessoais sem quebra".encode()
        target.write_bytes(original)
        target.chmod(0o640)
        dest.symlink_to(Path("..") / rules.name / target.name)
        link = dest.lstat()
        config = self.profile / "Configuração compartilhada"
        config.mkdir()
        (dest.parent / "config").symlink_to(Path("..") / config.name)
        dest.parent.chmod(0o555)
        self.addCleanup(dest.parent.chmod, 0o755)

        # Subagents and hooks refuse symlinked folders (see the test below).
        args = ("--antigravity", "--no-plugins", "--no-agents", "--no-hooks")
        snapshot = self.snapshot_profile()
        result = self.setup_cli(*args, "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.snapshot_profile(), snapshot)
        result = self.setup_cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((config / "skills/teach/SKILL.md").is_file())
        self.assertTrue(target.read_bytes().startswith(original + b"\n\n" + START))
        self.assertEqual(target.read_bytes(), dest.read_bytes())
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o640)
        self.assertEqual(dest.lstat().st_ino, link.st_ino)
        self.assertEqual(os.readlink(dest), f"../{rules.name}/{target.name}")
        snapshot = self.snapshot_profile()
        result = self.setup_cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.snapshot_profile(), snapshot)

    def test_dangling_guidelines_link_is_preserved(self):
        args = ("--codex", "--no-plugins")
        result = self.setup_cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        dest = self.profile / DESTINATIONS["codex"][2]
        dest.unlink()
        dest.symlink_to("missing.md")
        snapshot = self.snapshot_profile()
        for flags in (("--dry-run",), ()):
            with self.subTest(flags=flags):
                result = self.setup_cli(*args, *flags)
                self.assertEqual(result.returncode, 1)
                self.assertIn(str(dest), result.stderr)
                self.assertEqual(self.snapshot_profile(), snapshot)

    def test_guidelines_with_hard_links_are_kept_together(self):
        args = ("--codex", "--no-plugins")
        result = self.setup_cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        dest = self.profile / DESTINATIONS["codex"][2]
        other = self.profile / "other.md"
        os.link(dest, other)
        for changed in (False, True):
            if changed:
                dest.write_bytes(b"personal notes to preserve")
            snapshot = self.snapshot_profile()
            for flags in (("--dry-run",), ()):
                with self.subTest(changed=changed, flags=flags):
                    result = self.setup_cli(*args, *flags)
                    self.assertEqual(result.returncode, int(changed), result.stderr)
                    if changed:
                        self.assertIn(str(dest), result.stderr)
                        self.assertIn("hard links", result.stderr)
                    self.assertEqual(self.snapshot_profile(), snapshot)
                    self.assertTrue(dest.samefile(other))

    def test_new_guidelines_respect_umask(self):
        result = subprocess.run(
            ["/bin/bash", "-c", 'umask 027; exec "$@"', "setup",
             str(ROOT / "setup.sh"), "--codex", "--no-plugins"],
            cwd=ROOT, env=self.env, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        dest = self.profile / DESTINATIONS["codex"][2]
        self.assertEqual(stat.S_IMODE(dest.stat().st_mode), 0o640)

    def test_antigravity_basic(self):
        result = self.setup_cli("--antigravity", "--no-plugins")
        self.assertEqual(result.returncode, 0, result.stderr)
        skills = self.profile / ".gemini/config/skills"
        expected = {
            source.name for source in (ROOT / "skills").iterdir()
            if (source / "SKILL.md").is_file()
        }
        self.assertEqual(len(expected), 15)
        self.assertIn("reflect", expected)
        self.assertEqual({path.name for path in skills.iterdir()}, expected)
        for name in expected:
            copy = skills / name
            source = ROOT / "skills" / name
            self.assertFalse(copy.is_symlink())
            self.assertEqual((copy / "SKILL.md").read_bytes(), (source / "SKILL.md").read_bytes())
            self.assertEqual((copy / ".installed-from").read_text(), f"{source}\n")
        for path in (
            "diagram-design/references/svg-layout.md",
            "diagram-design/references/pre-output-checklist.md",
            "diagram-design/references/export.md",
            "skill-creator/references/evaluation-workflow.md",
            "skill-creator/references/description-optimization.md",
            "skill-creator/scripts/package_skill.py",
            "diagram-design/references/visual-type-guide.md",
            "diagram-design/references/anti-patterns.md",
            "drawio/references/aws-styles.md",
            "skill-creator/references/writing-guide.md",
            "skill-creator/references/improving-skills.md",
            "skill-creator/references/environments.md",
            "ub-mode/references/quality-gates.md",
            "reflect/agents/openai.yaml",
        ):
            with self.subTest(path=path):
                self.assertTrue((skills / path).is_file())
                self.assertEqual((skills / path).read_bytes(), (ROOT / "skills" / path).read_bytes())
        self.assertEqual((self.profile / ".gemini/AGENTS.md").read_bytes().count(START), 1)
        self.assertFalse((self.profile / ".kiro").exists())

    def test_selection(self):
        cases = (
            (("--kiro", "--antigravity", "--no-plugins"), "", {"kiro", "antigravity"}),
            (("--all",), "", set(DESTINATIONS)),
            (("--no-plugins",), "4\n", set(DESTINATIONS)),
            (("--no-plugins",), "5\n", {"antigravity"}),
        )
        for flags, input_text, selected in cases:
            with self.subTest(flags=flags, input_text=input_text):
                with tempfile.TemporaryDirectory(dir=self.work) as profile:
                    self.env["HOME"] = profile
                    result = self.setup_cli(*flags, input_text=input_text)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertNotIn("Instalar os plugins", result.stderr + result.stdout)
                    summary = next(line for line in result.stdout.splitlines()
                                   if line.startswith("Selecionado:"))
                    for flag, (label, skills, rules) in DESTINATIONS.items():
                        self.assertEqual(label in summary, flag in selected)
                        self.assertEqual((Path(profile) / skills).is_dir(), flag in selected)
                        self.assertEqual((Path(profile) / rules).is_file(), flag in selected)

    GATE_LABELS = ("complexidade (crapper)", "duplicação (dryer ou jscpd)", "mutação (mutator)")

    def test_ub_tools_are_opt_in_and_preview_once_without_running_git(self):
        self.fake_vendor("git")
        flags = ("--claude", "--codex", "--no-hooks", "--no-agents", "--no-plugins")
        self.assertIn("--with-ub-tools", self.setup_cli("--help").stdout)
        result = self.setup_cli(*flags, "--with-ub-tools", "--dry-run")
        if sys.version_info < (3, 11):
            self.assertEqual(result.returncode, 1)
            self.assertIn("3.11", result.stderr)
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
            for name in ("crapper", "dryer", "mutator"):
                self.assertEqual(result.stdout.count(f"~/.local/bin/{name}: would create"), 1)
            self.assertIn("tree-sitter-language-pack==1.29.0", result.stdout)
        self.assertEqual(list(self.profile.iterdir()), [])
        result = self.setup_cli(*flags)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.profile / ".local/share/ub-mode").exists())
        self.assertEqual(self.plugin_calls(), [])

    def test_ub_tools_failure_keeps_client_install_and_does_not_publish(self):
        args = ("--codex", "--no-plugins", "--no-hooks", "--no-agents", "--with-ub-tools")
        result = self.setup_cli(*args)
        self.assertEqual(result.returncode, 1)
        self.assertIn("ub-mode", result.stderr)
        self.assertIn("git" if sys.version_info >= (3, 11) else "3.11", result.stderr)
        self.assertTrue((self.profile / ".codex/AGENTS.md").exists())
        self.assertFalse((self.profile / ".local/share/ub-mode").exists())
        self.assertFalse((self.profile / ".local/bin/crapper").exists())

    def gate_stub(self, name, mode=0o755):
        """A command that leaves a mark when something runs it."""
        (self.bin / name).write_text('#!/bin/sh\necho "$0" >> "$TMPDIR/gate-ran"\n')
        (self.bin / name).chmod(mode)

    def expected_gate_notice(self, *labels):
        return [f"Gates do ub-mode sem ferramenta no PATH: {', '.join(labels)}.",
                "Sem ferramenta, o ub-mode aplica esses gates por revisão, sem medição, "
                "salvo se o projeto tiver a sua.",
                "Como instalar: docs/plugins.md#install-the-gate-tools."] if labels else []

    def gate_notice(self, *flags):
        """What a run that succeeds with an empty stderr prints after its last closing line."""
        result = self.setup_cli("--all", "--no-plugins", *flags)
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertFalse((self.work / "gate-ran").exists())
        lines = result.stdout.splitlines()
        self.assertIn("Pronto.", lines)
        return lines[lines.index("Comandos em docs/plugins.md#suggested-not-installed.") + 1:]

    def test_gate_notice_lists_every_gate_without_a_tool(self):
        if __package__:
            from .test_docs import heading_anchors
        else:
            from test_docs import heading_anchors
        expected = self.expected_gate_notice(*self.GATE_LABELS)
        self.assertEqual(self.gate_notice("--dry-run"), expected)
        self.assertEqual(list(self.profile.iterdir()), [])
        self.assertEqual(self.gate_notice(), expected)
        snapshot = self.snapshot_profile()
        self.assertEqual(self.gate_notice("--dry-run"), expected)
        self.assertEqual(self.snapshot_profile(), snapshot)
        page, _, fragment = expected[2][len("Como instalar: "):-1].partition("#")
        self.assertIn(fragment, heading_anchors((ROOT / page).read_text(encoding="utf-8")))
        guide = (ROOT / "docs/installer.md").read_text(encoding="utf-8").splitlines()
        self.assertEqual([line for line in expected if line not in guide], [])

    def test_gate_notice_follows_the_commands_on_path(self):
        complexity, duplication, mutation = self.GATE_LABELS
        cases = ((("crapper", "dryer", "jscpd", "mutator"), ()), (("crapper", "dryer", "mutator"), ()),
                 (("jscpd",), (complexity, mutation)), (("dryer",), (complexity, mutation)),
                 (("crapper", "mutator"), (duplication,)), (("crapper",), (duplication, mutation)),
                 (("mutator",), (complexity, duplication)), (("crapper", "dryer"), (mutation,)),
                 (("dryer", "mutator"), (complexity,)), (("crapper", "jscpd", "mutator"), ()))
        for stubs, missing in cases:
            with self.subTest(stubs=stubs):
                for name in cases[0][0]:
                    (self.bin / name).unlink(missing_ok=True)
                for name in stubs:
                    self.gate_stub(name)
                self.assertEqual(self.gate_notice("--dry-run"), self.expected_gate_notice(*missing))
        self.assertEqual(self.gate_notice(), [])

    def test_gate_notice_ignores_names_that_cannot_run(self):
        self.gate_stub("crapper", mode=0o644)
        (self.bin / "mutator").mkdir()
        (self.bin / "jscpd").symlink_to(self.work / "absent")
        self.assertEqual(self.gate_notice("--dry-run"), self.expected_gate_notice(*self.GATE_LABELS))

    def test_gate_notice_is_absent_from_a_failed_run(self):
        (self.profile / ".codex").mkdir()
        (self.profile / ".codex/AGENTS.md").write_bytes(START)
        result = self.setup_cli("--codex", "--no-plugins")
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("Gates do ub-mode", result.stdout + result.stderr)

    def test_help_includes_antigravity(self):
        result = self.setup_cli("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--antigravity", result.stdout)

    def test_installer_documentation(self):
        for cli in VENDORS:
            self.fake_vendor(cli)
        plugins_headings = (ROOT / "docs/plugins.md").read_text(encoding="utf-8").splitlines()
        self.assertIn("## Install the catalog plugins", plugins_headings)
        self.assertIn("## Suggested, not installed", plugins_headings)
        with self.subTest("header"):
            script_text = (ROOT / "setup.sh").read_text(encoding="utf-8")
            self.assertIn("# Setup script for gonzales-skills-harness.", script_text.splitlines()[:5])
            self.assertNotIn("gonzales-skills-hardness", script_text)
        with self.subTest("help"):
            help_text = self.setup_cli("--help")
            self.assertEqual(help_text.returncode, 0, help_text.stderr)
            row = next(line for line in help_text.stdout.splitlines()
                       if "--antigravity --no-plugins" in line)
            for label in ("skills", "guidelines", "subagents", "hooks"):
                self.assertIn(label, row)
        for flag in ("--no-plugins", "--with-plugins"):
            with self.subTest(flag=flag):
                view = self.setup_cli("--dry-run", flag, input_text="5\n")
                self.assertEqual(view.returncode, 0, view.stderr)
                self.assertEqual(view.stdout.splitlines()[0], "gonzales-skills-harness — setup")
                self.assertNotIn("gonzales-skills-hardness — setup", view.stdout)
                self.assertIn("Comandos em docs/plugins.md#suggested-not-installed.", view.stdout)
                self.assertIn("humanizer", view.stdout)
                self.assertIn("Sugestão não instalada automaticamente", view.stdout)
                self.assertNotIn("README.md", view.stdout)
                if flag == "--no-plugins":
                    self.assertIn(
                        "Plugins não instalados. Consulte docs/plugins.md#install-the-catalog-plugins.",
                        view.stdout,
                    )
                    self.assertNotIn("agy plugin install", view.stdout)
                else:
                    self.assertNotIn("docs/plugins.md#install-the-catalog-plugins", view.stdout)
                    self.assertIn("agy plugin install context7@antigravity-plugins-partners", view.stdout)
                    self.assertNotIn("humanizer@", view.stdout)
                self.assertEqual(self.plugin_calls(), [])
                self.assertEqual(list(self.profile.iterdir()), [])

    def test_interactive_selection_prompts_once(self):
        master, slave = pty.openpty()
        try:
            process = subprocess.Popen(
                [str(ROOT / "setup.sh"), "--kiro", "--antigravity"], cwd=ROOT,
                env=self.env, stdin=slave, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, text=True,
            )
            os.write(master, b"\n")
            try:
                stdout, stderr = process.communicate(timeout=30)
            except subprocess.TimeoutExpired:
                process.kill()
                process.communicate()
                raise
        finally:
            os.close(master)
            os.close(slave)
        self.assertEqual(process.returncode, 0, stderr)
        self.assertEqual((stdout + stderr).count("Instalar os plugins"), 1)

    def test_reversed_markers_in_every_destination(self):
        original = END + b"\r\n" + START + b"\r\n" + "texto preservado".encode()
        for flag, (_, _, rules) in DESTINATIONS.items():
            dest = self.profile / rules
            dest.parent.mkdir(parents=True)
            dest.write_bytes(original)
            for flags in ((), ("--dry-run",)):
                with self.subTest(tool=flag, flags=flags):
                    result = self.setup_cli(f"--{flag}", "--no-plugins", *flags)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(str(dest), result.stderr)
                    self.assertEqual(dest.read_bytes(), original)

    def test_malformed_guidelines_keep_other_destinations_and_plugins_running(self):
        for cli in VENDORS:
            self.fake_vendor(cli)
        self.env["TMPDIR"] = str(self.profile)
        dest = self.profile / ".codex/AGENTS.md"
        dest.parent.mkdir()
        original = b"antes\r\n" + END + b"\r\n" + START + b"\r\ndepois sem quebra"
        dest.write_bytes(original)
        before = dest.stat().st_mtime_ns
        for flags in (("--dry-run",), ()):
            with self.subTest(flags=flags):
                snapshot = self.snapshot_profile()
                result = self.setup_cli("--all", "--with-plugins", *flags)
                self.assertEqual(dest.read_bytes(), original)
                self.assertEqual(dest.stat().st_mtime_ns, before)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn("Pronto.", result.stdout)
                if flags:
                    self.assertEqual(self.snapshot_profile(), snapshot)
                    self.assertEqual(self.plugin_calls(), [])
                    prefixes = tuple(f"  [dry-run] {cli} " for cli in VENDORS)
                    planned = [line.split("] ", 1)[1] for line in result.stdout.splitlines()
                               if line.startswith(prefixes)]
                    self.assertCountEqual(planned, [" ".join(call) for call in all_catalog_calls()
                                                    if "--help" not in call])
                else:
                    self.assertCountEqual(self.plugin_calls(), all_catalog_calls())
                for flag, (_, skills, rules) in DESTINATIONS.items():
                    self.assertIn(str(self.profile / skills), result.stdout)
                    if flag == "codex":
                        continue
                    path = self.profile / rules
                    if flags:
                        self.assertIn(f"[dry-run] guidelines -> {path} (criar o arquivo)", result.stdout)
                    else:
                        self.assertEqual(path.read_bytes().count(START), 1)
                        self.assertEqual(path.read_bytes().count(END), 1)
                summary = result.stderr.partition("Falhas na configuração")[2]
                self.assertIn(f"Codex / {dest}", summary)
                self.assertIn("marcador de fechamento fora de ordem", summary)

    def test_creation_failures_keep_other_destinations_running(self):
        blockers = [self.profile / path for path in (".claude/rules", ".kiro/skills")]
        for blocker in blockers:
            blocker.parent.mkdir()
            blocker.write_bytes(b"arquivo do usuario")
        result = self.setup_cli("--all", "--no-plugins")
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("Pronto.", result.stdout)
        for blocker in blockers:
            self.assertEqual(blocker.read_bytes(), b"arquivo do usuario")
        for flag in ("codex", "kiro", "antigravity"):
            self.assertTrue((self.profile / DESTINATIONS[flag][2]).is_file())
        summary = result.stderr.partition("Falhas na configuração")[2]
        self.assertIn(f"Claude Code / {self.profile / DESTINATIONS['claude'][2]}", summary)
        self.assertIn(f"Kiro / {blockers[1]}", summary)
        self.assertIn(str(blockers[0]), summary)

    def test_dry_run_reports_both_claude_directory_blockers_and_continues(self):
        self.fake_vendor("claude")
        self.fake_vendor("codex")
        for path in (".claude/skills", ".claude/rules"):
            blocker = self.profile / path
            blocker.parent.mkdir(exist_ok=True)
            blocker.write_bytes(b"arquivo do usuario")
        snapshot = self.snapshot_profile()
        result = self.setup_cli("--claude", "--codex", "--with-plugins", "--dry-run")
        self.assertEqual(self.snapshot_profile(), snapshot)
        self.assertEqual(self.plugin_calls(), [])
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Pronto.", result.stdout)
        summary = result.stderr.partition("Falhas na configuração")[2]
        for path in DESTINATIONS["claude"][1:]:
            self.assertIn(f"Claude Code / {self.profile / path}", summary)
        self.assertIn(str(self.profile / ".claude/rules"), summary)
        self.assertIn("[dry-run] teach: instalar", result.stdout)
        self.assertIn(f"[dry-run] guidelines -> {self.profile / DESTINATIONS['codex'][2]}",
                      result.stdout)

    def test_dry_run_checks_search_permission_of_existing_ancestor(self):
        blocked = self.profile / ".gemini/config"
        blocked.mkdir(parents=True)
        blocked.chmod(0o600)
        self.addCleanup(blocked.chmod, 0o700)
        if os.access(blocked, os.X_OK):
            self.skipTest("process privileges bypass directory search permissions")
        snapshot = self.snapshot_profile()
        result = self.setup_cli("--antigravity", "--dry-run")
        self.assertEqual(self.snapshot_profile(), snapshot)
        self.assertEqual(result.returncode, 1)
        summary = result.stderr.partition("Falhas na configuração")[2]
        self.assertIn(f"Antigravity / {blocked / 'skills'}", summary)
        self.assertIn(f"travessia: {blocked}", summary)
        self.assertIn(f"[dry-run] guidelines -> {self.profile / DESTINATIONS['antigravity'][2]}",
                      result.stdout)

    def test_dry_run_requires_writable_parents_only_for_changes(self):
        args = ("--codex", "--no-plugins")
        result = self.setup_cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        _, skills, rules = DESTINATIONS["codex"]
        skills_root = self.profile / skills
        dest = self.profile / rules
        for parent in (skills_root, dest.parent):
            parent.chmod(0o555)
            self.addCleanup(parent.chmod, 0o755)
        dest.chmod(0o444)
        self.env["TMPDIR"] = str(dest.parent)
        snapshot = self.snapshot_profile()
        for flags in (("--dry-run",), ()):
            with self.subTest(flags=flags):
                result = self.setup_cli(*args, *flags)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("= teach (já instalado, sem mudanças)", result.stdout)
                self.assertIn("= guidelines (já instalado, sem mudanças)", result.stdout)
                self.assertEqual(self.snapshot_profile(), snapshot)

        with self.subTest(changed=True):
            if os.access(skills_root, os.W_OK) or os.access(dest.parent, os.W_OK):
                self.skipTest("process privileges bypass read-only directory permissions")
            skill = skills_root / "teach"
            (skill / "SKILL.md").write_bytes(b"outdated local copy")
            dest.chmod(0o644)
            dest.write_bytes(b"personal notes")
            snapshot = self.snapshot_profile()
            result = self.setup_cli(*args, "--dry-run")
            self.assertEqual(self.snapshot_profile(), snapshot)
            self.assertEqual(result.returncode, 1)
            summary = result.stderr.partition("Falhas na configuração")[2]
            self.assertIn(f"Codex / {skill}", summary)
            self.assertIn(f"Codex / {dest}", summary)
            self.assertIn("= handoff (já instalado, sem mudanças)", result.stdout)

    def test_removal_is_checked_only_for_managed_skill_updates(self):
        args = ("--codex", "--no-plugins")
        result = self.setup_cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        root = self.profile / DESTINATIONS["codex"][1]
        managed = root / "teach"
        blocked = managed / "readonly"
        blocked.mkdir()
        (blocked / "notes").touch()
        blocked.chmod(0o555)
        self.addCleanup(blocked.chmod, 0o755)
        if os.access(blocked, os.W_OK):
            self.skipTest("process privileges bypass read-only directory permissions")
        unowned = root / "handoff"
        (unowned / ".installed-from").unlink()
        unowned.chmod(0o555)
        self.addCleanup(unowned.chmod, 0o755)
        snapshot = self.snapshot_profile()
        result = self.setup_cli(*args, "--dry-run")
        self.assertEqual(self.snapshot_profile(), snapshot)
        self.assertEqual(result.returncode, 1)
        summary = result.stderr.partition("Falhas na configuração")[2]
        self.assertIn(f"Codex / {managed}", summary)
        self.assertIn(str(blocked), summary)
        self.assertIn("[dry-run] handoff: mover", result.stdout)
        result = self.setup_cli(*args)
        self.assertEqual(result.returncode, 1)
        self.assertIn(str(blocked), result.stderr)
        after = self.snapshot_profile()
        managed_path = managed.relative_to(self.profile)
        for path, state in snapshot.items():
            if path == managed_path or managed_path in path.parents:
                self.assertEqual(after.get(path), state, str(path))
        # The folder setup did not install moves to one backup with its mode and content.
        self.assertNotIn(f"Codex / {unowned}", result.stderr)
        self.assertTrue((unowned / ".installed-from").is_file(), result.stderr)
        backups = [path.relative_to(self.profile) for path in root.glob("handoff.bak-*")]
        self.assertEqual(len(backups), 1, result.stderr)
        unowned_path = unowned.relative_to(self.profile)
        for path, state in snapshot.items():
            if path == unowned_path or unowned_path in path.parents:
                moved = after.get(backups[0] / path.relative_to(unowned_path))
                self.assertEqual(moved and (moved[0], moved[2]), (state[0], state[2]), str(path))

    def refuse_mv(self, condition):
        """Replace mv in the command folder with one that refuses when the Bash test holds."""
        mv = self.bin / "mv"
        real_mv = os.readlink(mv)
        mv.unlink()
        mv.write_text(f'#!/bin/bash\nif [ {condition} ]; then\n'
                      '    echo "mv: rename $1 to $2: Permission denied" >&2\n    exit 1\nfi\n'
                      f'exec "{real_mv}" "$@"\n')
        mv.chmod(0o755)

    def test_refused_backup_move_is_reported_and_leaves_the_folder(self):
        args = ("--codex", "--kiro", "--no-plugins")
        skill = self.profile / DESTINATIONS["codex"][1] / "handoff"
        skill.mkdir(parents=True)
        (skill / "nota.txt").write_bytes(b"original")
        self.refuse_mv(f'"$1" = "{skill}"')
        snapshot = self.snapshot_profile()
        result = self.setup_cli(*args, "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("[dry-run] handoff: mover", result.stdout)
        self.assertEqual(self.snapshot_profile(), snapshot)
        result = self.setup_cli(*args)
        self.assertEqual(result.returncode, 1)
        summary = result.stderr.partition("Falhas na configuração")[2]
        self.assertIn(f"Codex / {skill} — status 1 — mv: rename {skill} to ", summary)
        self.assertEqual(len(summary.strip().splitlines()), 1, summary)
        after = self.snapshot_profile()
        kept = skill.relative_to(self.profile)
        self.assertEqual({path: state for path, state in after.items() if kept in (path, *path.parents)},
                         {path: state for path, state in snapshot.items() if kept in (path, *path.parents)})
        self.assertEqual(list(skill.parent.glob("*.bak-*")) + list(skill.parent.glob(".*")), [])
        self.assertTrue((skill.parent / "teach/.installed-from").is_file())
        self.assertTrue((self.profile / DESTINATIONS["kiro"][1] / "handoff/.installed-from").is_file())
        self.assertTrue((self.profile / DESTINATIONS["codex"][2]).is_file())

    def test_refused_final_move_keeps_the_backup(self):
        skill = self.profile / DESTINATIONS["codex"][1] / "handoff"
        skill.mkdir(parents=True)
        (skill / "nota.txt").write_bytes(b"original")
        real_mv = os.readlink(self.bin / "mv")
        self.refuse_mv(f'"$2" = "{skill}"')
        result = self.setup_cli("--codex", "--no-plugins", "--no-agents", "--no-hooks")
        self.assertEqual(result.returncode, 1)
        summary = result.stderr.partition("Falhas na configuração")[2]
        self.assertIn(f"Codex / {skill} — status 1 — mv: rename ", summary)
        self.assertEqual(len(summary.strip().splitlines()), 1, summary)
        self.assertNotIn(".bak-", summary)
        self.assertFalse(skill.exists())
        backups = list(skill.parent.glob("handoff.bak-*"))
        self.assertEqual([[path.name for path in backup.iterdir()] for backup in backups], [["nota.txt"]])
        self.assertEqual((backups[0] / "nota.txt").read_bytes(), b"original")
        self.assertEqual(list(skill.parent.glob(".*")), [])
        self.assertTrue((skill.parent / "teach/.installed-from").is_file())
        # A second run, once the system allows the move, installs the skill and keeps the backup.
        (self.bin / "mv").unlink()
        (self.bin / "mv").symlink_to(real_mv)
        result = self.setup_cli("--codex", "--no-plugins", "--no-agents", "--no-hooks")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((skill / ".installed-from").is_file())
        self.assertEqual([path.name for path in skill.parent.glob("handoff.bak-*")],
                         [backup.name for backup in backups])
        self.assertEqual((backups[0] / "nota.txt").read_bytes(), b"original")

    def test_nonsearchable_nonempty_skill_directory_keeps_managed_copy(self):
        args = ("--antigravity", "--no-plugins")
        self.assertEqual(self.setup_cli(*args).returncode, 0)
        managed = self.profile / ".gemini/config/skills/teach"
        blocked = managed / "nested" / "readonly"
        blocked.mkdir(parents=True)
        original_mode = stat.S_IMODE(blocked.stat().st_mode)
        notes = blocked / ".notes"
        notes.write_bytes(b"keep these notes")
        snapshot = self.snapshot_profile()

        for flags in (("--dry-run",), ()):
            with self.subTest(flags=flags):
                blocked.chmod(0o444)
                try:
                    if os.access(blocked, os.X_OK):
                        self.skipTest("process privileges bypass directory search permissions")
                    result = self.setup_cli(*args, *flags)
                finally:
                    blocked.chmod(original_mode)
                self.assertEqual(result.returncode, 1)
                self.assertIn(str(blocked), result.stderr)
                self.assertEqual(self.snapshot_profile(), snapshot)

        notes.unlink()
        blocked.chmod(0o555)
        try:
            for flags in (("--dry-run",), ()):
                result = self.setup_cli(*args, *flags)
                self.assertEqual(result.returncode, 0, result.stderr)
        finally:
            if blocked.exists():
                blocked.chmod(original_mode)
        self.assertFalse(blocked.exists())
        self.assertTrue((managed / ".installed-from").is_file())

    def test_guideline_write_failure_keeps_original_and_reports_error(self):
        dest = self.profile / DESTINATIONS["codex"][2]
        dest.parent.mkdir()
        original = START + b"\nantigo\n" + END + b"\n"
        dest.write_bytes(original)
        dest.chmod(0o444)
        if os.access(dest, os.W_OK):
            self.skipTest("process privileges bypass the file's read-only permissions")
        before = dest.stat()
        snapshot = self.snapshot_profile()
        result = self.setup_cli("--codex", "--kiro", "--no-plugins", "--dry-run")
        self.assertEqual(self.snapshot_profile(), snapshot)
        self.assertEqual(result.returncode, 1)
        self.assertIn(str(dest), result.stderr)
        self.assertIn(f"[dry-run] guidelines -> {self.profile / DESTINATIONS['kiro'][2]}",
                      result.stdout)
        result = self.setup_cli("--codex", "--kiro", "--no-plugins")
        self.assertEqual(dest.read_bytes(), original)
        self.assertEqual(dest.stat().st_mode, before.st_mode)
        self.assertEqual(dest.stat().st_mtime_ns, before.st_mtime_ns)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(list(self.work.glob("project-guidelines.*")), [])
        self.assertTrue((self.profile / DESTINATIONS["kiro"][2]).is_file())
        self.assertNotIn("  + guidelines: atualizado", result.stdout)
        summary = result.stderr.partition("Falhas na configuração")[2]
        self.assertIn(str(dest), summary)
        self.assertIn("permissão de escrita", summary)

    def test_guideline_read_failure_keeps_original_and_continues(self):
        head = self.bin / "head"
        head.unlink()
        head.write_text('#!/bin/bash\necho "simulated read error" >&2\nexit 43\n')
        head.chmod(0o755)
        dest = self.profile / DESTINATIONS["codex"][2]
        dest.parent.mkdir()
        original = b"notes\n" + START + b"\nantigo\n" + END + b"\n"
        dest.write_bytes(original)
        before = dest.stat()
        self.env["TMPDIR"] = str(self.profile)
        snapshot = self.snapshot_profile()
        kiro = self.profile / DESTINATIONS["kiro"][2]
        for flags in (("--dry-run",), ()):
            with self.subTest(flags=flags):
                result = self.setup_cli("--codex", "--kiro", "--no-plugins", *flags)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(dest.read_bytes(), original)
                self.assertEqual(dest.stat().st_mode, before.st_mode)
                self.assertEqual(dest.stat().st_mtime_ns, before.st_mtime_ns)
                self.assertEqual(list(self.profile.glob("project-guidelines.*")), [])
                if flags:
                    self.assertEqual(self.snapshot_profile(), snapshot)
                    self.assertNotIn(f"[dry-run] guidelines -> {dest}", result.stdout)
                    self.assertIn(f"[dry-run] guidelines -> {kiro}", result.stdout)
                else:
                    self.assertTrue(kiro.is_file())
                summary = result.stderr.partition("Falhas na configuração")[2]
                self.assertIn(f"Codex / {dest}", summary)
                self.assertIn("simulated read error", summary)
                self.assertIn("status 43", summary)

    def test_all_copies_and_guidelines_are_reused_and_managed_updates_are_refreshed(self):
        args = ("--all", "--no-plugins")
        result = self.setup_cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        snapshot = self.snapshot_profile()
        for _, skills, rules in DESTINATIONS.values():
            self.assertEqual(len(list((self.profile / skills).glob("*/.installed-from"))), 15)
            self.assertEqual((self.profile / rules).read_bytes().count(START), 1)
            self.assertEqual((self.profile / rules).read_bytes().count(END), 1)
        result = self.setup_cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.snapshot_profile(), snapshot)

        skill = self.profile / ".gemini/config/skills/frontend-design/SKILL.md"
        skill.write_bytes(b"outdated local copy")
        result = self.setup_cli("--antigravity", "--no-plugins")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(skill.read_bytes(), (ROOT / "skills/frontend-design/SKILL.md").read_bytes())

    def test_unmanaged_skill_is_backed_up_once(self):
        skill = self.profile / ".gemini/config/skills/frontend-design"
        skill.mkdir(parents=True)
        original = b"original\r\n"
        (skill / "nota.txt").write_bytes(original)
        for _ in range(2):
            result = self.setup_cli("--antigravity", "--no-plugins")
            self.assertEqual(result.returncode, 0, result.stderr)
        backups = list(skill.parent.glob("frontend-design.bak-*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual((backups[0] / "nota.txt").read_bytes(), original)
        self.assertTrue((skill / ".installed-from").is_file())

    def test_backup_preserves_a_previous_backup_from_the_same_second(self):
        date = self.bin / "date"
        date.unlink()
        date.write_text("#!/bin/bash\nprintf '123\\n'\n")
        date.chmod(0o755)
        skill = self.profile / ".agents/skills/frontend-design"
        skill.parent.mkdir(parents=True)
        skill.write_bytes(b"current user data")
        earlier = skill.with_suffix(".bak-123")
        earlier.write_bytes(b"earlier user data")
        result = self.setup_cli("--codex", "--no-plugins")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(earlier.read_bytes(), b"earlier user data")
        backed_up = set(skill.parent.glob("frontend-design.bak-*")) - {earlier}
        self.assertEqual([path.read_bytes() for path in backed_up], [b"current user data"])
        self.assertTrue((skill / "SKILL.md").is_file())

    def test_copy_failure_leaves_unmanaged_skill_in_place(self):
        cp = self.bin / "cp"
        cp.unlink()
        cp.write_text("""#!/bin/bash
if [[ "$2" == */frontend-design && "$3" == "$HOME/.agents/skills/"* ]]; then
    echo "simulated copy error" >&2
    exit 42
fi
exec /bin/cp "$@"
""")
        cp.chmod(0o755)
        skill = self.profile / ".agents/skills/frontend-design"
        skill.mkdir(parents=True)
        (skill / "nota.txt").write_bytes(b"original")
        result = self.setup_cli("--codex", "--kiro", "--no-plugins")
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue((skill / "nota.txt").is_file())
        self.assertEqual((skill / "nota.txt").read_bytes(), b"original")
        self.assertEqual(list(skill.parent.glob("*.bak-*")), [])
        self.assertEqual(list(skill.parent.glob(".*")), [])
        self.assertTrue((skill.parent / "teach/SKILL.md").is_file())
        self.assertTrue((self.profile / DESTINATIONS["codex"][2]).is_file())
        self.assertTrue((self.profile / DESTINATIONS["kiro"][2]).is_file())
        summary = result.stderr.partition("Falhas na configuração")[2]
        self.assertIn(str(skill), summary)
        self.assertIn("simulated copy error", summary)
        self.assertIn("status 42", summary)

    def test_dry_run_keeps_empty_and_existing_profiles_unchanged(self):
        self.env["TMPDIR"] = str(self.profile)
        for installed in (False, True):
            with self.subTest(installed=installed):
                if installed:
                    result = self.setup_cli("--all", "--no-plugins")
                    self.assertEqual(result.returncode, 0, result.stderr)
                snapshot = self.snapshot_profile()
                result = self.setup_cli("--all", "--dry-run")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(self.snapshot_profile(), snapshot)
                for _, skills, rules in DESTINATIONS.values():
                    self.assertIn(str(self.profile / skills), result.stdout)
                    self.assertIn(str(self.profile / rules), result.stdout)
                if installed:
                    expected = [
                        f"= {skill.name} (já instalado, sem mudanças)"
                        for _, skills, _ in DESTINATIONS.values()
                        for skill in (self.profile / skills).iterdir()
                    ]
                    self.assertEqual(len(expected), 60)
                    expected += ["= guidelines (já instalado, sem mudanças)"] * 4
                    unchanged = [line.strip() for line in result.stdout.splitlines()
                                 if "sem mudanças" in line]
                    self.assertCountEqual(unchanged, expected)
                else:
                    self.assertIn("criar o arquivo", result.stdout)

    def test_individual_plugin_failure_keeps_other_installs_running_and_supports_retry(self):
        cases = (
            ("claude", "Claude Code", "install", ["--scope", "user", "-y"],
             f"terraform@{ANTHROPIC_MARKET}"),
            ("codex", "Codex", "add", [], "superdesign@superdesign"),
        )
        for cli, label, action, scope, later_id in cases:
            with self.subTest(cli=cli):
                log = Path(self.env["CALL_LOG"])
                log.unlink(missing_ok=True)
                self.fake_vendor(cli)
                failed = [cli, "plugin", action, f"context7@{ANTHROPIC_MARKET}", *scope]
                self.env["FAIL_CALL"] = json.dumps(failed)
                result = self.setup_cli(f"--{cli}", "--with-plugins")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(f"{label} / context7", result.stderr)
                self.assertIn("catalog unavailable", result.stderr)
                self.assertNotIn("Pronto.", result.stdout)
                calls = self.plugin_calls()
                expected = [call for call in all_catalog_calls() if call[0] == cli]
                self.assertCountEqual(calls, expected)
                self.assertIn([cli, "plugin", action, later_id, *scope], calls[calls.index(failed) + 1:])

                snapshot = self.snapshot_profile()
                del self.env["FAIL_CALL"]
                log.unlink()
                result = self.setup_cli(f"--{cli}", "--with-plugins")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertCountEqual(self.plugin_calls(), expected)
                self.assertEqual(self.snapshot_profile(), snapshot)

    def test_marketplace_failure_skips_only_dependent_plugins(self):
        self.fake_vendor("codex")
        self.env["FAIL_CALL"] = json.dumps(["codex", "plugin", "marketplace", "add", ANTHROPIC_SOURCE])
        result = self.setup_cli("--codex", "--with-plugins")
        self.assertNotEqual(result.returncode, 0)
        calls = self.plugin_calls()
        for plugin in CODEX_ANTHROPIC_PLUGINS:
            self.assertIn(f"Codex / {plugin} —", result.stderr)
            self.assertNotIn(["codex", "plugin", "add", f"{plugin}@{ANTHROPIC_MARKET}"], calls)
        self.assertIn(["codex", "plugin", "add", "superdesign@superdesign"], calls)
        self.assertIn("Codex / superdesign", result.stdout)

    def test_native_catalogs(self):
        for cli in NATIVE_PLUGINS:
            self.fake_vendor(cli)
        result = self.setup_cli("--antigravity", "--kiro", "--with-plugins")
        self.assertEqual(result.returncode, 0, result.stderr)
        expected = native_installs("agy") + native_installs("kiro-cli")
        self.assertCountEqual(self.plugin_calls(), [*NATIVE_PROBES.values(), *expected])

    def test_native_catalog_selection_is_isolated(self):
        for cli in VENDORS:
            self.fake_vendor(cli)
        for flag, cli in (("antigravity", "agy"), ("kiro", "kiro-cli")):
            with self.subTest(flag=flag), tempfile.TemporaryDirectory(dir=self.work) as profile:
                Path(self.env["CALL_LOG"]).unlink(missing_ok=True)
                self.env["HOME"] = profile
                result = self.setup_cli(f"--{flag}", "--with-plugins")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertCountEqual(self.plugin_calls(), [NATIVE_PROBES[cli], *native_installs(cli)])
                for client, (_, skills, rules) in DESTINATIONS.items():
                    self.assertEqual((Path(profile) / skills).is_dir(), client == flag)
                    self.assertEqual((Path(profile) / rules).is_file(), client == flag)

    def test_unavailable_native_cli_or_subcommand(self):
        for cli, flag in (("agy", "antigravity"), ("kiro-cli", "kiro")):
            other = "kiro-cli" if cli == "agy" else "agy"
            label, _, _ = DESTINATIONS[flag]
            faults = ("missing CLI", "help exits nonzero")
            if cli == "agy":
                faults += ("missing subcommand",)
            for fault in faults:
                with self.subTest(cli=cli, fault=fault):
                    Path(self.env["CALL_LOG"]).unlink(missing_ok=True)
                    self.fake_vendor(other)
                    self.fake_vendor(cli)
                    if fault == "missing CLI":
                        (self.bin / cli).unlink()
                    elif fault == "missing subcommand" and cli == "agy":
                        self.env["AGY_WITHOUT_INSTALL"] = "1"
                    else:
                        self.env["FAIL_CALL"] = json.dumps(NATIVE_PROBES[cli])
                    result = self.setup_cli("--antigravity", "--kiro", "--with-plugins")
                    self.env.pop("AGY_WITHOUT_INSTALL", None)
                    self.env.pop("FAIL_CALL", None)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("indisponível", result.stderr)
                    for plugin in NATIVE_PLUGINS[cli][2]:
                        self.assertIn(f"{label} / {plugin}", result.stderr)
                    calls = [NATIVE_PROBES[other], *native_installs(other)]
                    if fault != "missing CLI":
                        calls.append(NATIVE_PROBES[cli])
                    self.assertCountEqual(self.plugin_calls(), calls)

    def test_native_plugin_failure_reports_reason_and_supports_retry(self):
        for cli in NATIVE_PLUGINS:
            self.fake_vendor(cli)
        expected = native_installs("agy") + native_installs("kiro-cli")
        cases = (
            ("agy", "authentication required"),
            ("agy", "unknown marketplace: antigravity-plugins-partners"),
            ("kiro-cli", "catalog unavailable"),
        )
        for cli, reason in cases:
            with self.subTest(cli=cli, reason=reason):
                Path(self.env["CALL_LOG"]).unlink(missing_ok=True)
                self.env["FAIL_CALL"] = json.dumps(native_installs(cli)[0])
                self.env["FAIL_REASON"] = reason
                result = self.setup_cli("--antigravity", "--kiro", "--with-plugins")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(reason, result.stderr)
                label = "Antigravity" if cli == "agy" else "Kiro"
                self.assertIn(f"{label} / context7", result.stderr)
                if cli == "agy":
                    summary = result.stderr.partition("Falhas na configuração")[2]
                    self.assertIn("login no agy", summary)
                    self.assertIn("catálogo do Antigravity", summary)
                self.assertNotIn("Pronto.", result.stdout)
                calls = self.plugin_calls()
                self.assertCountEqual(calls, [*NATIVE_PROBES.values(), *expected])
                failed, following = native_installs(cli)
                self.assertIn(following, calls[calls.index(failed) + 1:])
                for flag in ("antigravity", "kiro"):
                    _, skills, rules = DESTINATIONS[flag]
                    self.assertEqual(len(list((self.profile / skills).iterdir())), 15)
                    self.assertEqual((self.profile / rules).read_bytes().count(START), 1)

        Path(self.env["CALL_LOG"]).unlink(missing_ok=True)
        del self.env["FAIL_CALL"]
        result = self.setup_cli("--antigravity", "--kiro", "--with-plugins")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertCountEqual(self.plugin_calls(), [*NATIVE_PROBES.values(), *expected])

    def test_plugins_are_never_called_when_skipped_or_simulated(self):
        for cli in VENDORS:
            self.fake_vendor(cli)
        for flags in (("--no-plugins",), ("--dry-run",), ("--dry-run", "--with-plugins")):
            with self.subTest(flags=flags):
                result = self.setup_cli("--all", *flags)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(self.plugin_calls(), [])
                for command in native_installs("agy") + native_installs("kiro-cli"):
                    self.assertEqual(" ".join(command) in result.stdout, "--with-plugins" in flags)

    def test_all_clients_use_their_own_catalogs(self):
        for cli in VENDORS:
            self.fake_vendor(cli)
        result = self.setup_cli("--all", "--with-plugins")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertCountEqual(self.plugin_calls(), all_catalog_calls())


    # ------------------------------------------------------------ all layers

    def hook_doc(self, client, home=None):
        return json.loads((Path(home or self.profile) / LAYERS[client][2]).read_text())

    def run_registered(self, command, payload, home, cwd):
        """Run a registered hook command the way a client does: sh -c, JSON on stdin."""
        env = {"HOME": str(home), "PATH": str(self.bin), "TMPDIR": str(self.work), "LC_ALL": "C",
               "CLAUDE_CONFIG_DIR": str(Path(home) / ".claude"), "CLAUDE_PROJECT_DIR": str(cwd)}
        return subprocess.run(["/bin/sh", "-c", command], input=json.dumps(payload), cwd=cwd,
                              env=env, capture_output=True, text=True, timeout=60)

    def link_git(self):
        (self.bin / "git").symlink_to(shutil.which("git"))

    def test_all_layers_install_in_every_client_then_rerun_changes_nothing(self):
        result = self.setup_cli("--all", "--no-plugins")
        self.assertEqual(result.returncode, 0, result.stderr)
        for client, (project, agent, hook_file) in LAYERS.items():
            with self.subTest(client=client):
                for name in AGENT_NAMES:
                    self.assertEqual((self.profile / agent.format(name)).read_bytes(),
                                     (ROOT / project.format(name)).read_bytes())
                doc = self.hook_doc(client)
                pre = registered_commands(client, doc, "PreToolUse", "guard_git_policy")
                post = registered_commands(client, doc, "PostToolUse", "validate_diagram_output")
                self.assertEqual((len(pre), len(post)), (1, 1))
                self.assertIn(str(self.profile / HOOK_SCRIPTS / "scripts"), pre[0])
        manifest = json.loads((self.profile / HOOK_SCRIPTS / "installed.json").read_text())
        self.assertEqual(sorted(manifest["clients"]), sorted(LAYERS))
        for script in (ROOT / "hooks/scripts").glob("*.py"):
            self.assertEqual((self.profile / HOOK_SCRIPTS / "scripts" / script.name).read_bytes(),
                             script.read_bytes())
        self.assertIn("Codex: revise e confie nos hooks em /hooks", result.stdout)

        snapshot = self.snapshot_profile()
        again = self.setup_cli("--all", "--no-plugins")
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual(self.snapshot_profile(), snapshot)
        self.assertEqual(again.stdout.count(": unchanged (subagent)"), len(LAYERS) * len(AGENT_NAMES))
        for line in again.stdout.splitlines():
            if line.startswith("  ~/"):
                self.assertIn(": unchanged (", line)

    def test_setup_preserves_existing_hook_temporary_files(self):
        folder = Path(self.env["TMPDIR"]) / f"gonzales-harness-{os.getuid()}"
        folder.mkdir(mode=0o700)
        registry = folder / "scratch-existing"
        registry.write_text("registry\n")
        old = time.time() - 15 * 86400
        os.utime(registry, (old, old))
        before = registry.read_bytes(), registry.stat().st_mtime_ns
        for flags in (("--dry-run",), ()):
            with self.subTest(flags=flags):
                result = self.setup_cli("--all", "--no-plugins", *flags)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual((registry.read_bytes(), registry.stat().st_mtime_ns), before)
                self.assertEqual(list(folder.iterdir()), [registry])
                self.assertNotIn(str(folder), result.stdout)

    def test_dry_run_reports_every_layer_without_writes_or_vendor_calls(self):
        for cli in VENDORS:
            self.fake_vendor(cli)
        repo_before = sorted(str(p) for p in ROOT.rglob("__pycache__"))
        for installed in (False, True):
            with self.subTest(installed=installed):
                if installed:
                    self.assertEqual(self.setup_cli("--all", "--no-plugins").returncode, 0)
                    (self.profile / LAYERS["codex"][1].format("verifier")).write_text("# drift\n")
                snapshot = self.snapshot_profile()
                result = self.setup_cli("--all", "--dry-run", "--with-plugins")
                # The foreign file is refused in the dry run exactly as in a real run.
                self.assertEqual(result.returncode, 1 if installed else 0, result.stderr)
                self.assertEqual(self.snapshot_profile(), snapshot)
                self.assertEqual(self.plugin_calls(), [])
                if installed:
                    self.assertIn("~/.claude/agents/researcher.md: unchanged (subagent)", result.stdout)
                    self.assertIn("refused: ~/.codex/agents/verifier.toml exists and was not installed",
                                  result.stderr)
                    self.assertIn("~/.claude/settings.json: unchanged (4 managed hook(s))",
                                  result.stdout)
                else:
                    self.assertEqual(result.stdout.count(": would create (subagent)"),
                                     len(LAYERS) * len(AGENT_NAMES))
                    for client in LAYERS:
                        self.assertIn(f"~/{LAYERS[client][2]}: would create", result.stdout)
        self.assertEqual(sorted(str(p) for p in ROOT.rglob("__pycache__")), repo_before)

    def test_no_agents_skips_the_agent_layer_while_other_layers_install(self):
        empty = self.snapshot_profile()
        dry = self.setup_cli("--all", "--no-plugins", "--no-agents", "--dry-run")
        self.assertEqual(dry.returncode, 0, dry.stderr)
        self.assertEqual(self.snapshot_profile(), empty)
        self.assertIn("Camadas: skills, guidelines, hooks\n", dry.stdout)
        self.assertNotIn("== Subagentes:", dry.stdout)
        self.assertNotIn("(subagent)", dry.stdout)
        for client in LAYERS:
            self.assertIn(f"~/{LAYERS[client][2]}: would create", dry.stdout)

        result = self.setup_cli("--all", "--no-plugins", "--no-agents")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Camadas: skills, guidelines, hooks\n", result.stdout)
        self.assertNotIn("== Subagentes:", result.stdout)
        self.assertNotIn("(subagent)", result.stdout)
        for client, (_, skills, rules) in DESTINATIONS.items():
            with self.subTest(client=client):
                self.assertEqual(len(list((self.profile / skills).glob("*/SKILL.md"))), 15)
                self.assertEqual((self.profile / rules).read_bytes().count(START), 1)
                doc = self.hook_doc(client)
                pre = registered_commands(client, doc, "PreToolUse", "guard_git_policy")
                post = registered_commands(client, doc, "PostToolUse", "validate_diagram_output")
                self.assertEqual((len(pre), len(post)), (1, 1))
                agent_dir = (self.profile / LAYERS[client][1].format(AGENT_NAMES[0])).parent
                self.assertFalse(agent_dir.exists(), str(agent_dir))

        installed = self.snapshot_profile()
        for flags in (("--dry-run",), ()):
            with self.subTest(repeat_flags=flags):
                again = self.setup_cli("--all", "--no-plugins", "--no-agents", *flags)
                self.assertEqual(again.returncode, 0, again.stderr)
                self.assertEqual(self.snapshot_profile(), installed)
                self.assertNotIn("== Subagentes:", again.stdout)

    def use_perl_only(self):
        """No python3 on PATH; Perl (core Fcntl) is the lock helper."""
        (self.bin / "python3").unlink()
        (self.bin / "perl").symlink_to(shutil.which("perl"))

    def test_without_python_skills_and_guidelines_still_install(self):
        self.use_perl_only()
        result = self.setup_cli("--all", "--no-plugins", "--no-agents", "--no-hooks")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Camadas: skills, guidelines\n", result.stdout)
        for _, skills, rules in DESTINATIONS.values():
            self.assertEqual(len(list((self.profile / skills).glob("*/SKILL.md"))), 15)
            self.assertTrue((self.profile / rules).is_file())
        for path in (".claude/agents", ".claude/settings.json", ".local"):
            self.assertFalse((self.profile / path).exists(), path)
        snapshot = self.snapshot_profile()
        self.assertEqual(self.setup_cli("--all", "--no-plugins", "--no-agents", "--no-hooks")
                         .returncode, 0)
        self.assertEqual(self.snapshot_profile(), snapshot)

        for flags in ((), ("--dry-run",)):
            with self.subTest(flags=flags):
                result = self.setup_cli("--codex", "--no-plugins", *flags)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(self.failures(result.stderr), [
                    f"Codex / {self.profile / '.codex/agents'}",
                    f"Codex / {self.profile / '.codex/hooks.json'}"])
                self.assertIn("python3 não encontrado no PATH; subagentes e hooks precisam",
                              result.stderr)
        self.assertTrue((self.profile / ".codex/AGENTS.md").is_file())

    def test_without_any_lock_helper_a_real_run_stops_before_writing(self):
        (self.bin / "python3").unlink()
        result = self.setup_cli("--all", "--no-plugins", "--no-agents", "--no-hooks")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Trava do perfil indisponível, nada foi alterado: nenhum de python3, perl ou flock",
                      result.stderr)
        self.assertEqual(list(self.profile.iterdir()), [])
        dry = self.setup_cli("--all", "--no-plugins", "--no-agents", "--no-hooks", "--dry-run")
        self.assertEqual(dry.returncode, 0, dry.stderr)
        self.assertEqual(list(self.profile.iterdir()), [])

    def test_old_python_fails_only_the_python_layers(self):
        self.use_perl_only()
        fake = self.bin / "python3"
        fake.write_text("#!/bin/bash\n"
                        'case "$*" in *version_info*) exit 1 ;; *version.split*) echo "python3 3.8.18" ;; '
                        '*) echo "unexpected call: $*" >&2; exit 9 ;; esac\n')
        fake.chmod(0o755)
        for flags in ((), ("--dry-run",)):
            with self.subTest(flags=flags):
                result = self.setup_cli("--kiro", "--no-plugins", *flags)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(self.failures(result.stderr), [
                    f"Kiro / {self.profile / dest}" for dest in (".kiro/agents", LAYERS["kiro"][2])])
                self.assertIn("python3 3.8.18 é anterior a 3.9", result.stderr)
                self.assertNotIn("unexpected call", result.stderr)
        self.assertTrue((self.profile / ".kiro/steering/project-guidelines.md").is_file())
        self.assertEqual(len(list((self.profile / ".kiro/skills").glob("*/SKILL.md"))), 15)
        result = self.setup_cli("--kiro", "--no-plugins", "--no-agents", "--no-hooks")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_third_party_hooks_survive_and_a_corrupt_file_blocks_only_its_client(self):
        settings = self.profile / ".claude/settings.json"
        settings.parent.mkdir()
        theirs = {"model": "x", "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
            {"type": "command", "command": "/opt/other/guard.sh"}]}]}}
        settings.write_text(json.dumps(theirs, indent=4))
        settings.chmod(0o600)
        corrupt = self.profile / ".codex/hooks.json"
        corrupt.parent.mkdir()
        corrupt.write_bytes(b'{"hooks": {"PreToolUse": [')
        agy = self.profile / ".gemini/config/hooks.json"
        agy.parent.mkdir(parents=True)
        agy.write_text(json.dumps({"my-hook": {"PreToolUse": [{"type": "command", "command": "x"}]}}))

        result = self.setup_cli("--all", "--no-plugins")
        self.assertEqual(result.returncode, 1)
        summary = result.stderr.partition("Falhas na configuração")[2]
        self.assertIn(f"Codex / {corrupt} — status 2", summary)
        self.assertIn("malformed JSON", summary)
        self.assertEqual(summary.count(" / "), 1, summary)
        self.assertEqual(corrupt.read_bytes(), b'{"hooks": {"PreToolUse": [')
        doc = json.loads(settings.read_text())
        self.assertEqual(doc["model"], "x")
        self.assertEqual(doc["hooks"]["PreToolUse"][0], theirs["hooks"]["PreToolUse"][0])
        self.assertEqual(len(registered_commands("claude", doc, "PreToolUse", "guard_git_policy")), 1)
        self.assertEqual(stat.S_IMODE(settings.stat().st_mode), 0o600)
        self.assertIn("my-hook", json.loads(agy.read_text()))
        self.assertTrue((self.profile / LAYERS["codex"][1].format("verifier")).is_file())

        corrupt.write_text('{"hooks": {}}\n')
        result = self.setup_cli("--all", "--no-plugins")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(registered_commands("codex", self.hook_doc("codex"), "PreToolUse",
                                                 "guard_git_policy")), 1)

    def test_hard_linked_or_symlinked_hook_and_agent_targets_are_refused(self):
        hooks_file = self.profile / LAYERS["kiro"][2]
        hooks_file.parent.mkdir(parents=True)
        hooks_file.write_text('{"version": "v1", "hooks": []}\n')
        twin = self.profile / "twin.json"
        os.link(hooks_file, twin)
        shared = self.profile / "dotfiles/config"
        shared.mkdir(parents=True)
        (self.profile / ".gemini").mkdir()
        (self.profile / ".gemini/config").symlink_to(shared)
        result = self.setup_cli("--kiro", "--antigravity", "--no-plugins")
        self.assertEqual(result.returncode, 1)
        summary = result.stderr.partition("Falhas na configuração")[2]
        self.assertIn(f"Kiro / {hooks_file} — status 2", summary)
        self.assertIn("2 hard links", summary)
        self.assertIn(f"Antigravity / {self.profile / '.gemini/config/agents'} — status 2", summary)
        self.assertIn(f"Antigravity / {self.profile / LAYERS['antigravity'][2]} — status 2", summary)
        self.assertIn("is a symlink", summary)
        self.assertEqual(hooks_file.read_text(), '{"version": "v1", "hooks": []}\n')
        self.assertEqual(sorted(p.name for p in shared.iterdir()), ["skills"])
        self.assertTrue((self.profile / LAYERS["kiro"][1].format("researcher")).is_file())

    def test_setup_preserves_other_clients_when_kiro_collides(self):
        foreign = self.profile / ".kiro/agents/team.json"
        foreign.parent.mkdir(parents=True)
        original = b'{"name":"change-reviewer","prompt":"local"}\n'
        foreign.write_bytes(original)
        for expected in (1, 0):
            result = self.setup_cli("--all", "--no-plugins")
            self.assertEqual(result.returncode, expected, result.stderr)
            for client, (source, destination, _) in LAYERS.items():
                for role in AGENT_NAMES:
                    path = self.profile / destination.format(role)
                    if expected and client == "kiro":
                        self.assertFalse(path.exists())
                    else:
                        self.assertEqual(path.read_bytes(), (ROOT / source.format(role)).read_bytes())
            if expected:
                summary = result.stderr.partition("Falhas na configuração")[2]
                self.assertIn(f"Kiro / {foreign.parent} — status 2", summary)
                self.assertIn("change-reviewer", summary)
                self.assertEqual(foreign.read_bytes(), original)
                foreign.rename(self.profile / "saved.json")
        self.assertEqual((self.profile / "saved.json").read_bytes(), original)

    def test_interrupted_or_killed_run_releases_the_lock_and_the_next_run_completes(self):
        real = os.readlink(self.bin / "python3")
        for sig in ("INT", "KILL"):
            with self.subTest(signal=sig):
                shutil.rmtree(self.profile)
                self.profile.mkdir()
                (self.bin / "python3").unlink()
                marker = self.work / f"interrupted-{sig}"
                # Stop the whole run while it installs the Codex subagents.
                (self.bin / "python3").write_text(
                    "#!/bin/bash\n"
                    f'case "$*" in *install_agents.py*"--client codex"*) '
                    f'if [ ! -e "{marker}" ]; then : > "{marker}"; kill -{sig} 0; exit 1; fi ;; esac\n'
                    f'exec "{real}" "$@"\n')
                (self.bin / "python3").chmod(0o755)
                result = subprocess.run([str(ROOT / "setup.sh"), "--all", "--no-plugins"], cwd=ROOT,
                                        env=self.isolated_env(), capture_output=True, text=True,
                                        start_new_session=True, timeout=120,
                                        preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL))
                expected = (-signal.SIGINT, 128 + signal.SIGINT) if sig == "INT" else (-signal.SIGKILL,)
                self.assertIn(result.returncode, expected)
                self.assertTrue(marker.exists())
                self.assertTrue((self.profile / LAYERS["claude"][1].format("verifier")).is_file())
                self.assertFalse((self.profile / ".codex/agents").exists())
                self.assertFalse((self.profile / LAYERS["claude"][2]).exists())
                self.assertEqual([p for p in self.profile.rglob("*") if p.name.endswith(".tmp")], [])

                (self.bin / "python3").unlink()
                (self.bin / "python3").symlink_to(real)
                result = self.setup_cli("--all", "--no-plugins")
                self.assertEqual(result.returncode, 0, result.stderr)
                snapshot = self.snapshot_profile()
                self.assertEqual(self.setup_cli("--all", "--no-plugins").returncode, 0)
                self.assertEqual(self.snapshot_profile(), snapshot)

    def hold_profile_lock(self, path):
        """A separate process holding the same flock() that setup.sh takes."""
        holder = subprocess.Popen(
            [sys.executable, "-c",
             "import fcntl, os, sys, time\n"
             "fd = os.open(sys.argv[1], os.O_RDONLY)\n"
             "fcntl.flock(fd, fcntl.LOCK_EX)\n"
             "print('held', flush=True)\n"
             "sys.stdin.read()\n", str(path)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.assertEqual(holder.stdout.readline().strip(), "held")
        return holder

    def test_a_held_profile_lock_stops_a_real_run_before_any_write(self):
        alias = self.work / "alias-of-profile"
        alias.symlink_to(self.profile)
        holder = self.hold_profile_lock(self.profile)
        try:
            other_tmp = self.work / "other-tmp"
            other_tmp.mkdir()
            env = dict(self.isolated_env(alias), TMPDIR=str(other_tmp))
            result = subprocess.run([str(ROOT / "setup.sh"), "--codex", "--no-plugins"], cwd=ROOT,
                                    env=env, capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 1)
            self.assertIn("Outra execução do setup.sh está usando este perfil", result.stderr)
            self.assertEqual(list(self.profile.iterdir()), [])
            self.assertEqual(list(other_tmp.iterdir()), [])
            dry = self.setup_cli("--codex", "--no-plugins", "--dry-run")
            self.assertEqual(dry.returncode, 0, dry.stderr)
            self.assertEqual(list(self.profile.iterdir()), [])
        finally:
            holder.communicate("")
        self.assertEqual(self.setup_cli("--codex", "--no-plugins").returncode, 0)

    def test_python_and_perl_helpers_exclude_each_other_across_tmpdirs(self):
        perl_holder = [shutil.which("perl"), "-e",
                       'use Fcntl qw(:flock); open(my $d, "<", $ARGV[0]) or die; '
                       'flock($d, LOCK_EX) or die; $| = 1; print "held\\n"; <STDIN>;',
                       str(self.profile)]
        cases = (("python holds, setup locks with perl", "python", True),
                 ("perl holds, setup locks with python", "perl", False))
        for label, holder_kind, setup_uses_perl in cases:
            with self.subTest(label):
                bin_dir = self.work / f"bin-{holder_kind}"
                shutil.copytree(self.bin, bin_dir, symlinks=True)
                if setup_uses_perl:
                    (bin_dir / "python3").unlink()
                    (bin_dir / "perl").symlink_to(shutil.which("perl"))
                if holder_kind == "python":
                    holder = self.hold_profile_lock(self.profile)
                else:
                    holder = subprocess.Popen(perl_holder, stdin=subprocess.PIPE,
                                              stdout=subprocess.PIPE, text=True)
                    self.assertEqual(holder.stdout.readline().strip(), "held")
                try:
                    other_tmp = self.work / f"tmp-{holder_kind}"
                    other_tmp.mkdir()
                    env = dict(self.isolated_env(), TMPDIR=str(other_tmp), PATH=str(bin_dir))
                    result = subprocess.run([str(ROOT / "setup.sh"), "--codex", "--no-plugins",
                                             "--no-agents", "--no-hooks"], cwd=ROOT, env=env,
                                            capture_output=True, text=True, timeout=60)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn("Outra execução do setup.sh está usando este perfil", result.stderr)
                    self.assertEqual(list(self.profile.iterdir()), [])
                finally:
                    holder.communicate("")
                result = subprocess.run([str(ROOT / "setup.sh"), "--codex", "--no-plugins",
                                         "--no-agents", "--no-hooks"], cwd=ROOT, env=env,
                                        capture_output=True, text=True, timeout=60)
                self.assertEqual(result.returncode, 0, result.stderr)
                shutil.rmtree(self.profile)
                self.profile.mkdir()

    def test_util_linux_flock_call_contract(self):
        """setup.sh calls `flock -n -E 75 9` on the inherited descriptor. util-linux
        is not on macOS; this stand-in applies the same flock(2) to fd 9."""
        (self.bin / "python3").unlink()
        # -IB: Apple's Command Line Tools Python caches bytecode under HOME otherwise.
        (self.bin / "flock").write_text(
            "#!" + sys.executable + " -IB\n"
            "import errno, fcntl, sys\n"
            "assert sys.argv[1:] == ['-n', '-E', '75', '9'], sys.argv\n"
            "try:\n"
            "    fcntl.flock(9, fcntl.LOCK_EX | fcntl.LOCK_NB)\n"
            "except OSError as exc:\n"
            "    sys.exit(75 if exc.errno in (errno.EWOULDBLOCK, errno.EAGAIN) else 1)\n")
        (self.bin / "flock").chmod(0o755)
        args = ("--kiro", "--no-plugins", "--no-agents", "--no-hooks")
        holder = self.hold_profile_lock(self.profile)
        try:
            result = self.setup_cli(*args)
            self.assertEqual(result.returncode, 1)
            self.assertIn("Outra execução do setup.sh está usando este perfil", result.stderr)
            self.assertEqual(list(self.profile.iterdir()), [])
        finally:
            holder.communicate("")
        result = self.setup_cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_run_killed_while_holding_the_perl_lock_releases_it(self):
        self.use_perl_only()
        gate = self.work / "gate"
        real_cp = os.readlink(self.bin / "cp")
        (self.bin / "cp").unlink()
        (self.bin / "cp").write_text(
            "#!/bin/bash\n"
            f'if [ ! -e "{gate}" ]; then : > "{gate}"; kill -KILL 0; fi\n'
            f'exec "{real_cp}" "$@"\n')
        (self.bin / "cp").chmod(0o755)
        result = subprocess.run([str(ROOT / "setup.sh"), "--all", "--no-plugins", "--no-agents",
                                 "--no-hooks"], cwd=ROOT, env=self.isolated_env(),
                                capture_output=True, text=True, start_new_session=True, timeout=120)
        self.assertEqual(result.returncode, -signal.SIGKILL)
        self.assertTrue(gate.exists())
        # The kernel dropped the lock with the process: the next real run takes it.
        result = self.setup_cli("--all", "--no-plugins", "--no-agents", "--no-hooks")
        self.assertEqual(result.returncode, 0, result.stderr)
        snapshot = self.snapshot_profile()
        self.assertEqual(self.setup_cli("--all", "--no-plugins", "--no-agents", "--no-hooks")
                         .returncode, 0)
        self.assertEqual(self.snapshot_profile(), snapshot)

    def test_two_real_runs_with_different_tmpdirs_are_serialized(self):
        gate = self.work / "gate"
        real_cp = os.readlink(self.bin / "cp")
        slow_bin = self.work / "slow-bin"
        shutil.copytree(self.bin, slow_bin, symlinks=True)
        (slow_bin / "cp").unlink()
        # The first run pauses inside its first skill copy until the test opens the gate.
        (slow_bin / "cp").write_text(
            "#!/bin/bash\n"
            f'if [ ! -e "{gate}.started" ]; then : > "{gate}.started"; '
            f'for _ in $(seq 300); do [ -e "{gate}.open" ] && break; sleep 0.1; done; fi\n'
            f'exec "{real_cp}" "$@"\n')
        (slow_bin / "cp").chmod(0o755)
        (slow_bin / "seq").symlink_to(shutil.which("seq"))
        (slow_bin / "sleep").symlink_to(shutil.which("sleep"))
        envs = []
        for name, path in (("tmp-a", slow_bin), ("tmp-b", self.bin)):
            (self.work / name).mkdir()
            envs.append(dict(self.isolated_env(), TMPDIR=str(self.work / name), PATH=str(path)))
        first = subprocess.Popen([str(ROOT / "setup.sh"), "--all", "--no-plugins"], cwd=ROOT,
                                 env=envs[0], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            for _ in range(300):
                if Path(f"{gate}.started").exists():
                    break
                time.sleep(0.1)
            self.assertTrue(Path(f"{gate}.started").exists(), "first run never reached its copy")
            second = subprocess.run([str(ROOT / "setup.sh"), "--all", "--no-plugins"], cwd=ROOT,
                                    env=envs[1], capture_output=True, text=True, timeout=120)
            self.assertEqual(second.returncode, 1, second.stdout)
            self.assertIn("Outra execução do setup.sh está usando este perfil", second.stderr)
        finally:
            Path(f"{gate}.open").touch()
            out, err = first.communicate(timeout=180)
        self.assertEqual(first.returncode, 0, err)
        for _, skills, _ in DESTINATIONS.values():
            for skill in (self.profile / skills).iterdir():
                self.assertFalse((skill / skill.name).exists(), f"nested copy in {skill}")
        snapshot = self.snapshot_profile()
        self.assertEqual(self.setup_cli("--all", "--no-plugins").returncode, 0)
        self.assertEqual(self.snapshot_profile(), snapshot)

    def layer_lines(self, output):
        """Per-file decisions printed by the subagent and hook installers."""
        return [line.strip() for line in output.splitlines() if line.startswith("  ~/")]

    def failures(self, stderr):
        summary = stderr.partition("Falhas na configuração")[2]
        return sorted(line.split(" — ")[0] for line in summary.splitlines() if " / " in line)

    def test_dry_run_matches_the_real_run_with_shared_hook_files_and_a_failed_client(self):
        corrupt = self.profile / ".codex/hooks.json"
        corrupt.parent.mkdir()
        corrupt.write_text("{not json")
        locked = self.profile / ".gemini"
        locked.mkdir()
        (locked / "config").mkdir()
        (locked / "config").chmod(0o555)
        self.addCleanup((locked / "config").chmod, 0o755)
        unwritable = not os.access(locked / "config", os.W_OK)
        dry = self.setup_cli("--all", "--no-plugins", "--dry-run")
        real = self.setup_cli("--all", "--no-plugins")
        self.assertEqual((dry.returncode, real.returncode), (1, 1))
        dry_lines = self.layer_lines(dry.stdout)
        self.assertEqual([line.replace("would ", "") for line in dry_lines],
                         self.layer_lines(real.stdout))
        for shared in ("hooks/lib/hook_io.py", "hooks/scripts/guard_git_policy.py", "installed.json"):
            self.assertEqual(sum(shared in line for line in dry_lines), 1, shared)
        expected = [f"Codex / {corrupt}"]
        if unwritable:
            expected += [f"Antigravity / {self.profile / '.gemini/config/agents'}",
                         f"Antigravity / {self.profile / '.gemini/config/hooks.json'}",
                         f"Antigravity / {self.profile / '.gemini/config/skills'}"]
        for result in (dry, real):
            failed = self.failures(result.stderr)
            for item in expected:
                self.assertIn(item, failed)
            self.assertFalse([f for f in failed if f.startswith(("Claude", "Kiro"))], failed)
        if unwritable:
            self.assertIn("is not writable and searchable", real.stderr)
            self.assertIn("is not writable and searchable", dry.stderr)
        manifest = json.loads((self.profile / HOOK_SCRIPTS / "installed.json").read_text())
        self.assertEqual(sorted(manifest["clients"]),
                         ["claude", "kiro"] if unwritable else ["antigravity", "claude", "kiro"])
        self.assertEqual(corrupt.read_text(), "{not json")

    def test_a_foreign_shared_hook_library_blocks_only_the_hooks_layer(self):
        foreign = self.profile / HOOK_SCRIPTS / "lib/hook_io.py"
        foreign.parent.mkdir(parents=True)
        foreign.write_bytes(b"# another tool's hook_io\n")
        for flags in (("--dry-run",), ()):
            with self.subTest(flags=flags):
                result = self.setup_cli("--claude", "--kiro", "--no-plugins", *flags)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(self.failures(result.stderr),
                                 [f"Hooks / {self.profile / HOOK_SCRIPTS}"])
                self.assertIn("differs from hooks/lib/hook_io.py and no installed.json", result.stderr)
        self.assertEqual(foreign.read_bytes(), b"# another tool's hook_io\n")
        self.assertEqual(sorted(p.name for p in (self.profile / HOOK_SCRIPTS).rglob("*")),
                         ["hook_io.py", "lib"])
        self.assertFalse((self.profile / LAYERS["claude"][2]).exists())
        self.assertTrue((self.profile / LAYERS["kiro"][1].format("verifier")).is_file())

    def test_guidelines_edited_during_the_run_are_not_overwritten(self):
        dest = self.profile / DESTINATIONS["codex"][2]
        dest.parent.mkdir()
        dest.write_bytes(b"notes\n")
        real = os.readlink(self.bin / "cmp")
        (self.bin / "cmp").unlink()
        (self.bin / "cmp").write_text(
            "#!/bin/bash\n"
            f'if [ "$1" = -s ] && [ "$3" = "{dest}" ]; then printf "edit\\n" >> "$3"; fi\n'
            f'exec "{real}" "$@"\n')
        (self.bin / "cmp").chmod(0o755)
        result = self.setup_cli("--codex", "--no-plugins", "--no-agents", "--no-hooks")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"o arquivo mudou durante a execução, nada foi gravado: {dest}", result.stderr)
        self.assertEqual(dest.read_bytes(), b"notes\nedit\n")
        self.assertEqual(sorted(p.name for p in dest.parent.iterdir()), ["AGENTS.md"])
        self.assertEqual(list(self.work.glob("project-guidelines.*")), [])

    def test_config_dir_variables_pointing_elsewhere_are_reported(self):
        env = dict(self.isolated_env(), CLAUDE_CONFIG_DIR=str(self.work / "other-claude"))
        result = subprocess.run([str(ROOT / "setup.sh"), "--claude", "--codex", "--dry-run"],
                                cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"Aviso: CLAUDE_CONFIG_DIR={self.work / 'other-claude'}", result.stderr)
        self.assertNotIn("CODEX_HOME", result.stderr)

    def test_installed_profile_works_without_the_checkout_in_an_empty_project(self):
        export = self.work / "export"
        for rel in ("setup.sh", "skills", "guidelines", "agents", "hooks", "scripts"):
            source = ROOT / rel
            if source.is_dir():
                shutil.copytree(source, export / rel, symlinks=True,
                                ignore=shutil.ignore_patterns("__pycache__"))
            else:
                export.mkdir(exist_ok=True)
                shutil.copy2(source, export / rel)
        result = subprocess.run([str(export / "setup.sh"), "--all", "--no-plugins"], cwd=export,
                                env=self.isolated_env(), capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stderr)
        shutil.rmtree(export)

        self.link_git()
        project = self.work / "empty project"
        project.mkdir()
        subprocess.run(["git", "init", "-q", str(project)], check=True)
        drawio = project / "broken.drawio"
        drawio.write_text(DRAWIO_BROKEN)
        for client in LAYERS:
            with self.subTest(client=client):
                doc = self.hook_doc(client)
                for command in [c for name in ("guard_git_policy", "validate_diagram_output")
                                for event in ("PreToolUse", "PostToolUse")
                                for c in registered_commands(client, doc, event, name)]:
                    self.assertNotIn(str(export), command)
                guard, = registered_commands(client, doc, "PreToolUse", "guard_git_policy")
                outcome = self.run_registered(guard, shell_payload(client, AI_COMMIT, project),
                                              self.profile, project)
                self.assertTrue(denied(client, outcome), outcome)
                allowed = self.run_registered(guard, shell_payload(client, "git status", project),
                                              self.profile, project)
                self.assertFalse(denied(client, allowed), allowed)
                validator, = registered_commands(client, doc, "PostToolUse", "validate_diagram_output")
                outcome = self.run_registered(validator, write_payload(client, drawio, project),
                                              self.profile, project)
                report = outcome.stdout + outcome.stderr
                self.assertIn("missing mandatory root cells", report)
                self.assertNotIn("not found", report)

    def test_project_and_profile_hooks_give_one_claude_decision(self):
        self.assertEqual(self.setup_cli("--claude", "--codex", "--no-plugins").returncode, 0)
        self.link_git()
        project_dir = self.work / "project"
        subprocess.run(["git", "init", "-q", str(project_dir)], env=self.isolated_env(), check=True)
        shutil.copytree(ROOT / "hooks", project_dir / "hooks")
        decisions = {}
        for client, config in (("claude", ".claude/settings.json"), ("codex", ".codex/hooks.json")):
            target = project_dir / config
            target.parent.mkdir()
            shutil.copyfile(ROOT / config, target)
            profile_guard, = registered_commands(client, self.hook_doc(client), "PreToolUse",
                                                 "guard_git_policy")
            project_guard, = registered_commands(client, json.loads(target.read_text()), "PreToolUse",
                                                 "guard_git_policy")
            payload = shell_payload(client, AI_COMMIT, project_dir)
            results = [self.run_registered(c, payload, self.profile, project_dir)
                       for c in (profile_guard, project_guard)]
            decisions[client] = [denied(client, r) for r in results]
        # Claude Code: the project copy defers to the active profile copy.
        self.assertEqual(decisions["claude"], [True, False])
        # Codex: no hook can prove the profile copy is trusted, so both decide.
        self.assertEqual(decisions["codex"], [True, True])


if __name__ == "__main__":
    unittest.main()
