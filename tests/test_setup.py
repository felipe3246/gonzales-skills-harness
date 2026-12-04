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
        self.work = Path(work.name)
        self.profile = self.work / "profile"
        self.bin = self.work / "bin"
        self.profile.mkdir()
        self.bin.mkdir()
        commands = (
            "awk basename bash cat chmod cmp cp date diff dirname find grep head "
            "mkdir mktemp mv readlink rm sed stat tail tr wc"
        )
        for name in commands.split():
            (self.bin / name).symlink_to(shutil.which(name, path=os.defpath))
        self.env = {
            "HOME": str(self.profile),
            "PATH": str(self.bin),
            "TMPDIR": str(self.work),
            "LC_ALL": "C",
            "CALL_LOG": str(self.work / "calls.jsonl"),
        }

    def setup_cli(self, *args, input_text=""):
        return subprocess.run(
            [str(ROOT / "setup.sh"), *args], cwd=ROOT, env=self.env,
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
        args = [script, "--all", "--no-plugins"]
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
        result = self.setup_cli("--codex", "--no-plugins")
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
                    result = self.setup_cli("--codex", "--kiro", "--no-plugins")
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

        args = ("--antigravity", "--no-plugins")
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

    def test_help_includes_antigravity(self):
        result = self.setup_cli("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--antigravity", result.stdout)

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
        self.assertTrue((unowned / ".installed-from").is_file())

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


if __name__ == "__main__":
    unittest.main()
