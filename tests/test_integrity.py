"""Check the files shipped by this repository."""

import ast
from collections import defaultdict
import hashlib
from html.parser import HTMLParser
import importlib.util
import io
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import unicodedata
import unittest
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "tests/data/upstream-identical.tsv"
PAYLOAD_DIRS = ("skills", "hooks", "agents", "guidelines", "scripts")
SKILL_LINK_DIRS = (".claude/skills", ".agents/skills", ".kiro/skills")
COPY_EXCLUDES = {".DS_Store", "__pycache__"}
EXECUTABLES = {
    "setup.sh",
    "scripts/sync_project_configs.py",
    "skills/drawio/scripts/validate-drawio.sh",
    *(f"skills/skill-creator/scripts/{script}.py" for script in (
        "aggregate_benchmark", "generate_report", "improve_description", "package_skill",
        "quick_validate", "run_eval", "run_loop",
    )),
}
UNICODE_ALLOWLIST = (
    # Upstream uses this literal BOM to strip a leading BOM from draw.io input.
    ("skills/diagram-design/scripts/drawio_extract.py", 0xFEFF, 1),
)
COMMAND_ALLOWLIST = (
    ("skills/diagram-design/scripts/drawio_extract.py", "b64decode", 1),
    ("skills/skill-creator/eval-viewer/viewer.html", "atob", 1),
    ("skills/diagram-design/references/doctor.md", "pip install", 2),
    ("skills/diagram-design/references/export.md", "pip install", 1),
)
LOCAL_TOOL_MODULES = {"hook_io", "install_hooks", "sync_project_configs"}
LOCAL_TEST_MODULES = LOCAL_TOOL_MODULES | {"install_agents", "validate_diagram_output", "scripts"}
NETWORK_MODULES = {
    "socket", "ssl", "http", "ftplib", "smtplib", "poplib", "imaplib", "telnetlib", "xmlrpc",
    "webbrowser",
}
IMPORT_EXCEPTIONS = {
    "skills/skill-creator/eval-viewer/generate_review.py": {"http.server", "webbrowser"},
    "skills/skill-creator/scripts/run_loop.py": {"webbrowser"},
    "skills/skill-creator/scripts/quick_validate.py": {"yaml"},
    "tests/test_agents.py": {"yaml"},
}
COMMAND_PATTERNS = (
    ("download piped to shell",
     re.compile(r"\b(?:curl|wget)\b[^|\r\n]*\|[ \t]*(?:sudo[ \t]+)?(?:sh|bash|zsh)(?![\w-])")),
    ("base64 decode", re.compile(r"\bbase64[ \t]+(?:-d|-D|--decode)(?![\w-])")),
    ("b64decode", re.compile(r"\bb64decode\b")),
    ("atob", re.compile(r"\batob[ \t]*\(")),
    *((f"{command} install", re.compile(rf"\b{command}[ \t]+install\b"))
      for command in ("pip", "pip3", "pipx", "uv", "brew")),
    ("npm install", re.compile(r"\bnpm[ \t]+(?:i|install)\b")),
    ("npx", re.compile(r"\bnpx(?![\w-])")),
    ("git clone", re.compile(r"\bgit[ \t]+clone\b")),
)
RESOURCE_ATTRIBUTES = {"script": "src", "link": "href", "img": "src", "iframe": "src"}
RESOURCE_TAG = re.compile(r"<(?:" + "|".join(RESOURCE_ATTRIBUTES) + r")\b", re.IGNORECASE)
RESOURCE_HOSTS = {"fonts.googleapis.com", "fonts.gstatic.com", "cdn.sheetjs.com"}
SRI_HASH = re.compile(r"sha(?:256|384|512)-\S+")
BRANCH_URL = re.compile(
    r"(?<![\w.-])(?i:(?:https?://)?raw\.githubusercontent\.com)/[\w.-]+/[\w.-]+/(?:main|master)/"
)
BASH_PATTERNS = (
    ("associative array or nameref declaration",
     re.compile(r"(?<![\w$./-])(?:declare|local|typeset)[ \t]+(?:-[a-zA-Z]+[ \t]+)*"
                r"-[a-zA-Z]*[An][a-zA-Z]*(?![\w-])")),
    *((f"{command} builtin", re.compile(rf"(?<![\w$./-]){command}(?![\w.-])"))
      for command in ("mapfile", "readarray", "coproc")),
    ("case-changing expansion",
     re.compile(r"\$\{!?[a-zA-Z_]\w*(?:\[[^]\n]+\])?(?:,|\^)[^}\n]*\}")),
    ("negative array index", re.compile(r"\$\{!?[a-zA-Z_]\w*\[[ \t]*-[0-9]+[ \t]*\]")),
)


def problem(path, rule, line=1, column=1):
    return f"{path}:{line}:{column}: {rule}"


def location(text, offset):
    return text.count("\n", 0, offset) + 1, offset - text.rfind("\n", 0, offset)


def count_problems(hits, allowlist, label=str):
    allowed = {(path, rule): count for path, rule, count in allowlist}
    counts = defaultdict(int)
    problems = []
    for path, rule, line, column in hits:
        key = path, rule
        counts[key] += 1
        if counts[key] > allowed.get(key, 0):
            problems.append(problem(path, label(rule), line, column))
    for (path, rule), count in allowed.items():
        if counts[path, rule] < count:
            problems.append(problem(
                path, f"expected {count} occurrence(s) of {label(rule)}, found {counts[path, rule]}"
            ))
    return problems


def text_payload(path, data):
    if b"\0" in data:
        return None, None
    try:
        return data.decode("utf-8"), None
    except UnicodeDecodeError as exc:
        prefix = data[:exc.start].decode("utf-8")
        return None, problem(path, "text must be valid UTF-8", *location(prefix, len(prefix)))


def manifest_file_problem(path, digest, tracked, local_hashes):
    parts = path.split("/")
    if len(parts) < 2 or parts[0] != "skills" or {"", ".", ".."}.intersection(parts):
        return "local path must be under skills/"
    if path not in tracked:
        return "local file must be tracked"
    if path not in local_hashes:
        return "local file is missing or is not a regular file"
    if local_hashes[path] != digest:
        return "local file SHA-256 differs"
    return None


def manifest_row_problems(fields, line, tracked, local_hashes):
    if len(fields) != 5:
        return [problem(MANIFEST, "manifest row must have five tab-separated fields", line)]
    digest, path, owner_repo, commit, _ = fields
    problems = []
    error = manifest_file_problem(path, digest, tracked, local_hashes)
    if error:
        problems.append(problem(MANIFEST, error, line, len(digest) + 2))
    if not re.fullmatch(r"[0-9a-fA-F]{40}", commit):
        column = len(digest) + len(path) + len(owner_repo) + 4
        problems.append(problem(MANIFEST, "upstream commit must be 40 hexadecimal characters",
                                line, column))
    return problems


def manifest_problems(text, tracked, local_hashes):
    if not text:
        return [problem(MANIFEST, "manifest must contain rows")]
    problems = []
    if "\r" in text or not text.endswith("\n"):
        problems.append(problem(MANIFEST, "manifest must use LF line endings"))
    previous, seen = "", set()
    for line, row in enumerate(text.removesuffix("\n").split("\n"), 1):
        fields = row.split("\t")
        problems.extend(manifest_row_problems(fields, line, tracked, local_hashes))
        if len(fields) != 5:
            continue
        digest, path = fields[:2]
        if path in seen:
            problems.append(problem(MANIFEST, "duplicate local path", line, len(digest) + 2))
        if path < previous:
            problems.append(problem(MANIFEST, "local paths must be sorted", line, len(digest) + 2))
        seen.add(path)
        previous = path
    return problems


def hidden_characters(path, text):
    for line, content in enumerate(text.split("\n"), 1):
        for column, char in enumerate(content, 1):
            category = unicodedata.category(char)
            if category in {"Cf", "Co", "Cs"} or (category == "Cc" and char not in "\t\r"):
                yield path, ord(char), line, column


def unicode_problems(payloads, allowlist):
    problems, hits = [], []
    for path, data in payloads:
        text, error = text_payload(path, data)
        if error:
            problems.append(error)
        if text is not None:
            hits.extend(hidden_characters(path, text))
    return problems + count_problems(hits, allowlist, lambda code: f"hidden Unicode U+{code:04X}")


def path_set_problems(actual, expected, label):
    return ([problem(path, f"unexpected {label}") for path in sorted(actual - expected)]
            + [problem(path, f"expected {label}") for path in sorted(expected - actual)])


def git_mode_problems(entries, executable_heads, expected):
    problems = [problem(path, f"unsupported Git mode {mode}") for path, mode in entries
                if mode not in {"100644", "100755", "120000"}]
    executables = {path for path, mode in entries if mode == "100755"}
    problems.extend(path_set_problems(executables, expected, "executable"))
    problems.extend(problem(path, "executable must start with #!") for path in sorted(executables)
                    if executable_heads.get(path) != b"#!")
    return problems


def symlink_mode_problems(entries, skills):
    actual = {path for path, mode in entries if mode == "120000"}
    expected = {f"{folder}/{skill}" for folder in SKILL_LINK_DIRS for skill in skills}
    return path_set_problems(actual, expected, "tracked symlink")


def walk_files(root, folders, ignored=()):
    """Yield relative paths and link status without following symlinks."""
    for folder in folders:
        start = root / folder
        if start.is_symlink():
            yield folder, True
            continue
        for directory, subdirs, files in os.walk(start):
            subdirs[:] = [name for name in subdirs if name not in ignored]
            for name in subdirs + [name for name in files if name not in ignored]:
                path = Path(directory) / name
                is_link = path.is_symlink()
                if is_link or name in files:
                    yield path.relative_to(root).as_posix(), is_link


def symlink_problems(entries):
    return [problem(path, "packaged files and directories must not be symlinks")
            for path, is_link in sorted(entries) if is_link]


def untracked_skill_problems(entries, tracked):
    return [problem(path, "skill file must be tracked") for path, _ in sorted(entries)
            if path not in tracked]


def python_problems(path, text, scan, *args):
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return [problem(path, "invalid Python syntax", exc.lineno or 1, exc.offset or 1)]
    lines = text.split("\n")
    problems = []
    for node, rule in scan(tree, *args):
        # AST columns count UTF-8 bytes. Report a one-based character column.
        line = lines[node.lineno - 1].encode("utf-8")
        column = len(line[:node.col_offset].decode("utf-8")) + 1
        problems.append(problem(path, rule, node.lineno, column))
    return problems


def forbidden_call(function):
    if isinstance(function, ast.Name) and function.id in {"eval", "exec", "compile", "__import__"}:
        return function.id
    if (isinstance(function, ast.Attribute) and isinstance(function.value, ast.Name)
            and function.value.id == "os" and function.attr in {"system", "popen"}):
        return f"os.{function.attr}"
    return None


def python_call_hits(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = forbidden_call(node.func)
            if name:
                yield node, f"forbidden call to {name}"
        if (isinstance(node, ast.keyword) and node.arg == "shell"
                and isinstance(node.value, ast.Constant) and node.value.value is True):
            yield node, "forbidden shell=True keyword"


def python_call_problems(path, text):
    return python_problems(path, text, python_call_hits)


def imported_modules(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for name in node.names:
                yield node, name.name
        elif isinstance(node, ast.ImportFrom):
            if node.module == "urllib":
                for name in node.names:
                    yield node, f"urllib.{name.name}"
            elif node.module:
                yield node, node.module
            else:
                for name in node.names:
                    yield node, name.name


def python_import_hits(tree, path, stdlib, local_modules):
    exceptions = IMPORT_EXCEPTIONS.get(path, ())
    offline = not path.startswith("tests/")
    for node, module in imported_modules(tree):
        if module in exceptions:
            continue
        root = module.split(".", 1)[0]
        network = (root in NETWORK_MODULES or module == "urllib.request"
                   or module.startswith("urllib.request."))
        if offline and network:
            yield node, "network import is forbidden"
        elif root not in stdlib and module not in local_modules:
            yield node, "import must be standard library or a local module"


def python_import_problems(path, text, stdlib, local_modules):
    return python_problems(path, text, python_import_hits, path, stdlib, local_modules)


def local_python_modules(path, tracked):
    if path.startswith("skills/"):
        prefix = "/".join(path.split("/", 2)[:2]) + "/"
        return {name[len(prefix):-3].removesuffix("/__init__").replace("/", ".")
                for name in tracked if name.startswith(prefix) and name.endswith(".py")}
    if path.startswith("tests/"):
        return LOCAL_TEST_MODULES | {Path(name).stem for name in tracked
                                     if name.startswith("tests/") and name.endswith(".py")}
    return LOCAL_TOOL_MODULES


def download_problems(sources, allowlist):
    hits = ((path, rule, *location(text, match.start())) for path, text in sources
            for rule, pattern in COMMAND_PATTERNS for match in pattern.finditer(text))
    return count_problems(hits, allowlist)


class ResourceParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.resources = []

    def handle_starttag(self, tag, attributes):
        attr = RESOURCE_ATTRIBUTES.get(tag)
        if attr:
            # For duplicate attributes, HTML uses the first value.
            attrs = dict(reversed(attributes))
            if attrs.get(attr):
                self.resources.append((tag, attrs[attr], attrs.get("integrity"), self.getpos()))


def resource_problems(path, tag, url, integrity, line, column):
    try:
        address = urlsplit(url)
    except ValueError:
        yield problem(path, "invalid remote resource URL", line, column)
        return
    if address.hostname and address.hostname not in RESOURCE_HOSTS:
        yield problem(path, "remote resource host is not approved", line, column)
    if (tag == "script" and path.lower().endswith((".html", ".htm"))
            and (address.hostname or address.scheme in {"http", "https"})
            and not any(SRI_HASH.fullmatch(token) for token in (integrity or "").split())):
        rule = "remote script requires a SHA-256, SHA-384 or SHA-512 integrity attribute"
        yield problem(path, rule, line, column)


def html_problems(path, text):
    # The 3.9 parser treats a regex such as (?<![^x]) as a markup declaration.
    if not RESOURCE_TAG.search(text):
        return []
    parser = ResourceParser()
    parser.feed(text)
    parser.close()
    return [error for tag, url, integrity, (line, column) in parser.resources
            for error in resource_problems(path, tag, url, integrity, line, column + 1)]


def branch_url_problems(path, text):
    return [problem(path, "raw GitHub URL must not use main or master",
                    *location(text, match.start())) for match in BRANCH_URL.finditer(text)]


def bash_problems(path, text):
    return [problem(path, f"Bash 3.2 does not support {rule}", line, match.start() + 1)
            for line, content in enumerate(text.split("\n"), 1)
            if not content.lstrip().startswith("#")
            for rule, pattern in BASH_PATTERNS for match in pattern.finditer(content)]


def git_entries():
    try:
        result = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=ROOT,
                                capture_output=True)
    except FileNotFoundError:
        raise unittest.SkipTest("Git is unavailable; tracked file checks require Git") from None
    if result.returncode or Path(os.fsdecode(result.stdout.rstrip(b"\n"))).resolve() != ROOT:
        raise unittest.SkipTest("Repository root is not a Git work tree; skipping tracked file checks")
    data = subprocess.check_output(["git", "ls-files", "-s", "-z"], cwd=ROOT)
    entries = []
    for record in filter(None, data.split(b"\0")):
        header, name = record.split(b"\t", 1)
        entries.append((os.fsdecode(name), header.split()[0].decode("ascii")))
    return entries


class TrackedIntegrityTests(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.entries = git_entries()
        cls.tracked = {path for path, _ in cls.entries}

    def payloads(self, include):
        for path, mode in self.entries:
            if mode not in {"100644", "100755"} or not include(path):
                continue
            local = ROOT / path
            if not local.is_symlink():
                self.assertTrue(local.is_file(), problem(path, "tracked file must exist"))
                try:
                    data = local.read_bytes()
                except OSError:
                    self.fail(problem(path, "tracked file must be readable"))
                yield path, data

    def text_sources(self, include):
        for path, data in self.payloads(include):
            text, error = text_payload(path, data)
            self.assertIsNone(error, error)
            if text is not None:
                yield path, text

    def test_tracked_text_is_utf8_without_hidden_unicode(self):
        self.assertEqual(unicode_problems(self.payloads(lambda _: True), UNICODE_ALLOWLIST), [])

    def test_git_modes_and_shebangs(self):
        heads = {}
        for path, mode in self.entries:
            local = ROOT / path
            if mode == "100755" and local.is_file() and not local.is_symlink():
                with local.open("rb") as stream:
                    heads[path] = stream.read(2)
        self.assertEqual(git_mode_problems(self.entries, heads, EXECUTABLES), [])

    def test_only_project_skill_links_have_symlink_mode(self):
        skills = {path.name for path in (ROOT / "skills").iterdir() if path.is_dir()}
        self.assertEqual(symlink_mode_problems(self.entries, skills), [])

    def test_files_copied_from_skills_are_tracked(self):
        entries = walk_files(ROOT, ("skills",), COPY_EXCLUDES)
        self.assertEqual(untracked_skill_problems(entries, self.tracked), [])

    def test_python_does_not_call_dynamic_execution_or_shell(self):
        sources = self.text_sources(lambda path: path.endswith(".py") and not path.startswith("tests/"))
        self.assertEqual([error for path, text in sources
                          for error in python_call_problems(path, text)], [])

    def test_python_imports_follow_payload_and_test_policy(self):
        if not hasattr(sys, "stdlib_module_names"):
            self.skipTest("Python 3.10+ is required for sys.stdlib_module_names")
        folders = ("hooks/", "scripts/", "skills/", "tests/")
        sources = self.text_sources(lambda path: path.startswith(folders) and path.endswith(".py"))
        self.assertEqual([error for path, text in sources for error in python_import_problems(
            path, text, sys.stdlib_module_names, local_python_modules(path, self.tracked)
        )], [])

    def test_shipped_text_avoids_download_decode_and_install_commands(self):
        folders = ("skills/", "hooks/", "scripts/", "agents/", "guidelines/", "rules/")
        sources = self.text_sources(lambda path: path == "setup.sh" or path.startswith(folders))
        self.assertEqual(download_problems(sources, COMMAND_ALLOWLIST), [])

    def test_skill_markup_uses_reviewed_remote_hosts_and_script_integrity(self):
        sources = self.text_sources(lambda path: path.startswith("skills/"))
        self.assertEqual([error for path, text in sources for error in html_problems(path, text)], [])

    def test_shipped_payloads_do_not_link_to_raw_github_default_branches(self):
        folders = ("skills/", "agents/", "guidelines/", "rules/", "hooks/lib/", "hooks/scripts/")
        sources = self.text_sources(lambda path: path.startswith(folders))
        self.assertEqual([error for path, text in sources for error in branch_url_problems(path, text)], [])

    def test_manifest_rows_match_tracked_skill_files(self):
        manifest = ROOT / MANIFEST
        self.assertTrue(manifest.is_file(), problem(MANIFEST, "manifest must exist"))
        text, error = text_payload(MANIFEST, manifest.read_bytes())
        self.assertIsNone(error, error)
        self.assertIsNotNone(text, problem(MANIFEST, "manifest must be UTF-8 text"))
        hashes = {}
        for path in self.tracked:
            local = ROOT / path
            if path.startswith("skills/") and local.is_file() and local.resolve() == local:
                hashes[path] = hashlib.sha256(local.read_bytes()).hexdigest()
        self.assertEqual(manifest_problems(text, self.tracked, hashes), [])


class PayloadIntegrityTests(unittest.TestCase):
    def test_packaged_directories_have_no_symlinks(self):
        self.assertEqual(symlink_problems(walk_files(ROOT, PAYLOAD_DIRS)), [])

    def test_shipped_bash_entry_points_avoid_newer_constructs(self):
        paths = ("setup.sh", "skills/drawio/scripts/validate-drawio.sh")
        self.assertEqual([error for path in paths
                          for error in bash_problems(path, (ROOT / path).read_text(encoding="utf-8"))], [])


class IntegrityCheckerTests(unittest.TestCase):
    def test_flags_hidden_unicode_and_invalid_utf8(self):
        payloads = [
            ("text.md", "\t\r\nx\u200b\ue000\x7f".encode("utf-8")),
            ("bad.md", b"\xc3\xa9\n \xff"),
            ("binary", b"\0\xff"),
        ]
        self.assertEqual(unicode_problems(payloads, ()), [
            "bad.md:2:2: text must be valid UTF-8",
            "text.md:2:2: hidden Unicode U+200B",
            "text.md:2:3: hidden Unicode U+E000",
            "text.md:2:4: hidden Unicode U+007F",
        ])

    def test_limits_unicode_exception_to_exact_path_code_point_and_count(self):
        allowlist = (("allowed.md", 0xFEFF, 1),)
        bom = "\ufeff".encode("utf-8")
        self.assertEqual(unicode_problems([("allowed.md", bom)], allowlist), [])
        self.assertEqual(unicode_problems([("allowed.md", bom * 2), ("other.md", bom)],
                                          allowlist), [
            "allowed.md:1:2: hidden Unicode U+FEFF",
            "other.md:1:1: hidden Unicode U+FEFF",
        ])
        self.assertEqual(unicode_problems([], allowlist), [
            "allowed.md:1:1: expected 1 occurrence(s) of hidden Unicode U+FEFF, found 0",
        ])

    def test_flags_unsupported_modes_wrong_executable_paths_and_missing_shebang(self):
        entries = [
            ("extra.sh", "100755"),
            ("normal.py", "100644"),
            ("required.sh", "100644"),
            ("submodule", "160000"),
        ]
        self.assertEqual(git_mode_problems(entries, {"extra.sh": b"xx"}, {"required.sh"}), [
            "submodule:1:1: unsupported Git mode 160000",
            "extra.sh:1:1: unexpected executable",
            "required.sh:1:1: expected executable",
            "extra.sh:1:1: executable must start with #!",
        ])
        self.assertEqual(git_mode_problems([("normal.py", "100644")], {}, set()), [])

    def test_flags_missing_skill_link_and_unexpected_tracked_link(self):
        entries = [
            (".agents/skills/demo", "120000"),
            (".claude/skills/demo", "120000"),
            (".kiro/skills/demo", "100644"),
            ("hooks/escape", "120000"),
        ]
        self.assertEqual(symlink_mode_problems(entries, {"demo"}), [
            "hooks/escape:1:1: unexpected tracked symlink",
            ".kiro/skills/demo:1:1: expected tracked symlink",
        ])

    def test_flags_symlinks_and_untracked_skill_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / "skills/demo"
            skill.mkdir(parents=True)
            for name in ("a.md", "local.py", ".DS_Store", "__pycache__/ignored.pyc"):
                path = skill / name
                path.parent.mkdir(exist_ok=True)
                path.touch()
            (root / "external").mkdir()
            (root / "external/outside.md").touch()
            (skill / "link").symlink_to(root / "external", target_is_directory=True)
            self.assertEqual(symlink_problems(walk_files(root, ("skills",))), [
                "skills/demo/link:1:1: packaged files and directories must not be symlinks",
            ])
            entries = walk_files(root, ("skills",), COPY_EXCLUDES)
            self.assertEqual(untracked_skill_problems(entries, {"skills/demo/a.md"}), [
                "skills/demo/link:1:1: skill file must be tracked",
                "skills/demo/local.py:1:1: skill file must be tracked",
            ])

    def test_flags_forbidden_calls_and_literal_shell_true(self):
        for expression, column, rule in [
            ("eval(text)", 1, "forbidden call to eval"),
            ("exec(text)", 1, "forbidden call to exec"),
            ("compile(text, path, mode)", 1, "forbidden call to compile"),
            ("__import__(name)", 1, "forbidden call to __import__"),
            ("os.system(command)", 1, "forbidden call to os.system"),
            ("os.popen(command)", 1, "forbidden call to os.popen"),
            ("run(command, shell=True)", 14, "forbidden shell=True keyword"),
        ]:
            with self.subTest(rule=rule):
                self.assertEqual(python_call_problems("skills/demo/check.py",
                                                      f"\n{expression}\n"), [
                    f"skills/demo/check.py:2:{column}: {rule}",
                ])
        self.assertEqual(python_call_problems("scripts/check.py",
                          "re.compile(pattern)\nrun(command, shell=False)\n"), [])

    def test_flags_network_and_third_party_imports_and_checks_exact_exceptions(self):
        stdlib = {"http", "os", "socket", "urllib", "webbrowser"}
        path = "hooks/scripts/check.py"
        text = "import os, hook_io, requests\nfrom urllib import request as fetch\n"
        self.assertEqual(python_import_problems(path, text, stdlib, {"hook_io"}), [
            f"{path}:1:1: import must be standard library or a local module",
            f"{path}:2:1: network import is forbidden",
        ])
        path = "skills/skill-creator/eval-viewer/generate_review.py"
        self.assertEqual(python_import_problems(
            path, "from http.server import HTTPServer\nimport webbrowser\n"
                  "import http.client\n", stdlib, set()), [
            f"{path}:3:1: network import is forbidden",
        ])
        self.assertEqual(python_import_problems(
            "tests/test_tools.py", "import yaml\n", stdlib, set()), [
            "tests/test_tools.py:1:1: import must be standard library or a local module",
        ])
        self.assertEqual(python_import_problems(
            "tests/test_agents.py", "import yaml\nimport socket\n", stdlib, set()), [])

    def test_skill_python_imports_can_use_only_their_own_tracked_modules(self):
        path = "skills/demo/scripts/check.py"
        tracked = {"skills/demo/scripts/own.py", "skills/other/scripts/elsewhere.py"}
        text = "from scripts.own import run\nfrom scripts.elsewhere import run\n"
        self.assertEqual(python_import_problems(path, text, set(), local_python_modules(path, tracked)), [
            f"{path}:2:1: import must be standard library or a local module",
        ])

    def test_flags_download_decode_and_install_patterns(self):
        cases = [
            ("curl URL | sudo bash", "download piped to shell"),
            ("wget URL | zsh", "download piped to shell"),
            ("base64 -d", "base64 decode"),
            ("base64 -D", "base64 decode"),
            ("base64 --decode", "base64 decode"),
            ("b64decode(payload)", "b64decode"),
            ("atob (payload)", "atob"),
            ("pip install thing", "pip install"),
            ("pip3 install thing", "pip3 install"),
            ("pipx install thing", "pipx install"),
            ("uv install thing", "uv install"),
            ("npm i thing", "npm install"),
            ("npm install thing", "npm install"),
            ("npx thing", "npx"),
            ("brew install thing", "brew install"),
            ("git clone URL", "git clone"),
        ]
        for source, rule in cases:
            with self.subTest(rule=rule):
                self.assertEqual(download_problems([("skills/demo/a.md", "\n" + source)], ()),
                                 [f"skills/demo/a.md:2:1: {rule}"])
        self.assertEqual(download_problems([("setup.sh", "curl URL || bash")], ()), [])

    def test_limits_command_exception_to_exact_count(self):
        path = "skills/demo/a.md"
        allowlist = ((path, "pip install", 1),)
        self.assertEqual(download_problems([(path, "pip install x")], allowlist), [])
        self.assertEqual(download_problems([(path, "pip install x\npip install y")], allowlist),
                         [f"{path}:2:1: pip install"])
        self.assertEqual(download_problems([(path, "")], allowlist), [
            f"{path}:1:1: expected 1 occurrence(s) of pip install, found 0",
        ])

    def test_flags_unapproved_remote_hosts_and_missing_integrity(self):
        path = "skills/demo/a.html"
        text = (
            '<script src="https://cdn.sheetjs.com/ok.js" integrity="sha384-example"></script>\n'
            '<script\n src=https://cdn.sheetjs.com/unsafe.js></script>\n'
            "<link href='//unapproved.example/style.css'>\n"
            "<img src='https://unapproved.example/logo.png'/>\n"
            "<iframe src='https://unapproved.example/page'></iframe>\n"
            "<img src='images/local.png' data-src='https://unapproved.example/ignored'>\n"
            '<!-- <script src="https://unapproved.example/comment.js"></script> -->\n'
        )
        self.assertEqual(html_problems(path, text), [
            f"{path}:2:1: remote script requires a SHA-256, SHA-384 or SHA-512 integrity attribute",
            f"{path}:4:1: remote resource host is not approved",
            f"{path}:5:1: remote resource host is not approved",
            f"{path}:6:1: remote resource host is not approved",
        ])

    def test_resource_scan_accepts_non_markup_with_a_less_than_sign(self):
        self.assertEqual(html_problems("skills/demo/check.py", 'pattern = r"(?<![^x])"\n'), [])

    def test_checks_resource_hosts_in_skill_snippets(self):
        path = "skills/demo/guide.md"
        text = "<script src='https://unapproved.example/script.js'></script>\n"
        self.assertEqual(html_problems(path, text), [
            f"{path}:1:1: remote resource host is not approved",
        ])

    def test_flags_raw_github_default_branches(self):
        path = "skills/demo/a.md"
        base = "https://raw.githubusercontent.com/owner/repo/"
        text = f"  {base}main/file\n{base}master/file\n{base}mainly/file\n{base}{'a' * 40}/file"
        self.assertEqual(branch_url_problems(path, text), [
            f"{path}:1:3: raw GitHub URL must not use main or master",
            f"{path}:2:1: raw GitHub URL must not use main or master",
        ])

    def test_flags_bash_32_incompatible_constructs(self):
        for source, rule in [
            ("declare -A data", "associative array or nameref declaration"),
            ("local -r -n data", "associative array or nameref declaration"),
            ("typeset -gn data", "associative array or nameref declaration"),
            ("mapfile data", "mapfile builtin"),
            ("readarray data", "readarray builtin"),
            ("coproc worker", "coproc builtin"),
            ("${x,}", "case-changing expansion"),
            ("${x,,}", "case-changing expansion"),
            ("${x^}", "case-changing expansion"),
            ("${x^^}", "case-changing expansion"),
            ("${a[-1]}", "negative array index"),
        ]:
            with self.subTest(source=source):
                self.assertEqual(bash_problems("setup.sh", f"  # {source}\n  {source}\n"), [
                    f"setup.sh:2:3: Bash 3.2 does not support {rule}",
                ])
        self.assertEqual(bash_problems("setup.sh", 'sed "s|&|x|"\nlocal -a data\n${a[1]}\n'), [])


class UpstreamManifestTests(unittest.TestCase):
    HASH = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    COMMIT = "a" * 40

    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location(
            "check_upstream", ROOT / ".github/scripts/check_upstream.py")
        cls.upstream = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.upstream)

    def test_maps_only_matching_directories_and_single_files(self):
        mapping = self.upstream.map_local_path
        self.assertEqual(mapping("src/a/b.md", "src/", "skills/demo/"), "skills/demo/a/b.md")
        self.assertIsNone(mapping("src-other/b.md", "src/", "skills/demo/"))
        self.assertIsNone(mapping("src/", "src/", "skills/demo/"))
        self.assertEqual(mapping("shared/schema.xsd", "shared/schema.xsd", "skills/demo/schema.xsd"),
                         "skills/demo/schema.xsd")
        self.assertIsNone(mapping("shared/schema.xsd.bak", "shared/schema.xsd", "skills/demo/schema.xsd"))

    def test_archive_comparison_keeps_only_matching_regular_files(self):
        content = io.BytesIO()
        with tarfile.open(fileobj=content, mode="w:gz") as archive:
            for name, data in (("match", b"abc"), ("changed", b"xyz"), ("absent", b"abc")):
                member = tarfile.TarInfo(f"project-commit/source/{name}")
                member.size = len(data)
                archive.addfile(member, io.BytesIO(data))
            link = tarfile.TarInfo("project-commit/source/link")
            link.type = tarfile.SYMTYPE
            link.linkname = "match"
            archive.addfile(link)
        sources = [("owner/repo", self.COMMIT, "source/", "skills/demo/")]
        local = {f"skills/demo/{name}": self.HASH for name in ("match", "changed", "link")}
        self.assertEqual(self.upstream.archive_rows(content.getvalue(), sources, local), [
            (self.HASH, "skills/demo/match", "owner/repo", self.COMMIT, "source/match"),
        ])

    def test_formats_five_columns_sorted_by_local_path_with_lf(self):
        rows = [
            (self.HASH, "skills/demo/z", "owner/repo", self.COMMIT, "src/z"),
            (self.HASH, "skills/demo/a", "owner/repo", self.COMMIT, "src/a"),
        ]
        self.assertEqual(self.upstream.format_manifest(rows),
                         f"{self.HASH}\tskills/demo/a\towner/repo\t{self.COMMIT}\tsrc/a\n"
                         f"{self.HASH}\tskills/demo/z\towner/repo\t{self.COMMIT}\tsrc/z\n")
        with self.assertRaisesRegex(ValueError, "more than one match for a local path"):
            self.upstream.format_manifest([rows[0], rows[0]])

    def test_manifest_comparison_shows_removed_and_added_rows(self):
        self.assertEqual(self.upstream.manifest_differences("same\n", "same\n"), [])
        self.assertEqual(self.upstream.manifest_differences("old\n", "new\n"), [
            "--- checked-in manifest", "+++ pinned archives", "@@ -1 +1 @@", "-old\n", "+new\n",
        ])

    def test_offline_manifest_check_flags_bad_rows(self):
        def row(path, commit=self.COMMIT):
            return f"{self.HASH}\t{path}\towner/repo\t{commit}\tsrc/file\n"

        good = "skills/demo/a"
        changed = "skills/demo/b"
        missing = "skills/demo/c"
        untracked = "skills/demo/d"
        tracked = {good, changed, missing, "README.md"}
        local = {good: self.HASH, changed: "0" * 64, untracked: self.HASH}
        self.assertEqual(manifest_problems(row(good), tracked, local), [])
        for text, rules in (
            (row(good, "main"), ["upstream commit must be 40 hexadecimal characters"]),
            (row(changed), ["local file SHA-256 differs"]),
            (row(missing), ["local file is missing or is not a regular file"]),
            (row(untracked), ["local file must be tracked"]),
            (row("README.md"), ["local path must be under skills/"]),
            (row("skills/../README.md"), ["local path must be under skills/"]),
            (row(good) * 2, ["duplicate local path"]),
            (row(changed) + row(good), ["local file SHA-256 differs", "local paths must be sorted"]),
            ("malformed\n", ["manifest row must have five tab-separated fields"]),
            (row(good).replace("\n", "\r\n"), ["manifest must use LF line endings"]),
            ("", ["manifest must contain rows"]),
        ):
            with self.subTest(rules=rules):
                problems = manifest_problems(text, tracked, local)
                self.assertEqual([error.split(": ", 1)[1] for error in problems], rules)
                for error in problems:
                    self.assertRegex(error, rf"^{re.escape(MANIFEST)}:\d+:\d+: ")
