"""Check the files shipped by this repository."""

import ast
from collections import defaultdict
from contextlib import redirect_stderr, redirect_stdout
import hashlib
from html.parser import HTMLParser
from http.client import IncompleteRead
import importlib.util
import io
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tarfile
import tempfile
import unicodedata
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "tests/data/upstream-identical.tsv"
REFERENCES = "docs/references.md"
UPSTREAM_CHECKER = ".github/scripts/check_upstream.py"
PIN_LOCATION = f"See SOURCES and TAGS in {UPSTREAM_CHECKER}."
UNCHANGED_COPIES = {
    "skills/frontend-design/SKILL.md",
    "skills/drawio/references/mxfile.xsd",
    "skills/skill-creator/LICENSE.txt",
}
PAYLOAD_DIRS = ("skills", "hooks", "agents", "guidelines", "scripts")
COPIED_DIRS = ("skills", "agents", "hooks")
SKILL_LINK_DIRS = (".claude/skills", ".agents/skills", ".kiro/skills")
COPY_EXCLUDES = {".DS_Store", "__pycache__"}
BINARY_EXTENSIONS = {".png"}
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
HIDDEN_CODEPOINTS = {
    0x034F, 0x115F, 0x1160, 0x17B4, 0x17B5, *range(0x180B, 0x1810), 0x3164, 0xFFA0,
    *range(0xE0100, 0xE01F0),
}
TEXT_EMOJI_BASES = set("#*0123456789\u203c\u2049\u2139\u3030\u303d")
COMMAND_ALLOWLIST = (
    ("skills/diagram-design/scripts/drawio_extract.py", "b64decode", 1),
    ("skills/skill-creator/eval-viewer/viewer.html", "atob", 1),
    ("skills/diagram-design/references/doctor.md", "pip install", 2),
    ("skills/diagram-design/references/export.md", "pip install", 1),
    ("skills/diagram-design/references/doctor.md", "playwright install", 3),
    ("skills/diagram-design/references/export.md", "playwright install", 1),
)
NETWORK_MODULES = {
    "socket", "ssl", "http", "ftplib", "smtplib", "poplib", "imaplib", "telnetlib", "xmlrpc",
    "webbrowser", "socketserver", "wsgiref",
}
FORBIDDEN_MODULE_CALLS = {
    "os": {"system", "popen"},
    "subprocess": {"getoutput", "getstatusoutput"},
}
IMPORT_EXCEPTIONS = {
    "skills/skill-creator/eval-viewer/generate_review.py": {"http.server", "webbrowser"},
    "skills/skill-creator/scripts/run_loop.py": {"webbrowser"},
    "skills/skill-creator/scripts/quick_validate.py": {"yaml"},
    "tests/test_agents.py": {"yaml"},
}
SHELL_SPACE = r"(?:[ \t]|\\\r?\n)"
DOWNLOAD = r"\b(?:curl|wget)\b"
COMMAND_PATH = r"(?:[\w.~+/-]*/)?"
INTERPRETER = rf"{COMMAND_PATH}(?:sh|bash|zsh|dash|ksh|python3?)(?![\w.-])"
SHELL_ESCAPE = r"\\(?:[^\r\n]|\r?\n)"
SHELL_QUOTED = rf"""(?:'[^'\r\n]*'|"(?:[^"\\\r\n]|{SHELL_ESCAPE})*")"""
SHELL_VALUE = rf"""(?:{SHELL_QUOTED}|[^"' \t\r\n\\|;&]+)"""
ASSIGNMENT = rf"[A-Za-z_]\w*=(?:{SHELL_VALUE})?"
WRAPPER_COMMAND = rf"{COMMAND_PATH}(?:sudo|env){SHELL_SPACE}+"
WRAPPER_OPTION = (rf"-[\w-]+(?:={SHELL_VALUE}|"
                  rf"{SHELL_SPACE}+(?!-|[A-Za-z_]\w*=|{WRAPPER_COMMAND}){SHELL_VALUE})?")
WRAPPER = rf"{WRAPPER_COMMAND}(?:(?:{WRAPPER_OPTION}|{ASSIGNMENT}){SHELL_SPACE}+)*"
PIPE = r"\|(?!\|)"
PIPE_ARGUMENTS = rf"""(?:{SHELL_QUOTED}|{SHELL_ESCAPE}|[^"'|\\\r\n;&])*"""
COMMAND_PATTERNS = (
    ("download piped to shell",
     re.compile(rf"{DOWNLOAD}{PIPE_ARGUMENTS}{PIPE}(?:{PIPE_ARGUMENTS}{PIPE})*"
                rf"{SHELL_SPACE}*(?:{ASSIGNMENT}{SHELL_SPACE}+)*(?:{WRAPPER})*{INTERPRETER}")),
    ("download run through substitution",
     re.compile(rf"(?<![\w./$-])(?:(?:{INTERPRETER}{SHELL_SPACE}+-[A-Za-z]*c|eval)"
                rf"{SHELL_SPACE}+[\"']?\$\(|(?:{INTERPRETER}|source|\.){SHELL_SPACE}+<\()"
                rf"{SHELL_SPACE}*{DOWNLOAD}")),
    ("base64 decode", re.compile(r"\bbase64[ \t]+(?:-[a-zA-Z]*[dD][a-zA-Z]*|--decode)(?![\w-])")),
    ("b64decode", re.compile(r"b64decode\b")),
    ("atob", re.compile(r"\batob[ \t]*\(")),
    ("npm install", re.compile(r"\bnpm[ \t]+(?:i|install|ci)\b")),
    *((f"{command} add", re.compile(rf"\b{command}[ \t]+add\b"))
      for command in ("uv", "yarn", "pnpm", "bun")),
    *((command, re.compile(rf"\b{command}(?![\w-])")) for command in ("npx", "uvx")),
    ("pipx run", re.compile(r"\bpipx[ \t]+run\b")),
    ("git clone", re.compile(r"\bgit[ \t]+clone\b")),
)
INSTALL_COMMAND = re.compile(
    r"\b(uv[ \t]+(?:pip|tool|python)|pip3?|pipx|brew|apt(?:-get)?|gem|cargo|go|playwright)"
    r"[ \t]+install\b"
)
RESOURCE_ATTRIBUTES = {
    "script": ("src", "href", "xlink:href"),
    "link": ("href",),
    "img": ("src", "srcset"),
    "iframe": ("src",),
}
RESOURCE_TAG = re.compile(r"<(?:script|link|img|iframe)\b", re.IGNORECASE)
RESOURCE_HOSTS = {"fonts.googleapis.com", "fonts.gstatic.com", "cdn.sheetjs.com"}
SRI_HASH = re.compile(r"sha(?:256|384|512)-[A-Za-z0-9+/]+={0,2}")
ASCII_WHITESPACE = " \t\r\n\f\v"
RAW_GITHUB_URL = re.compile(
    r"""(?<![\w.-])(?:https?://|//)?(?:raw\.githubusercontent\.com(?::[0-9]+)?/[\w.-]+/[\w.-]+/"""
    r"""|(?:www\.)?github\.com(?::[0-9]+)?/[\w.-]+/[\w.-]+/raw/)([^/\s<>"'()\[\]`?#]+)/""",
    re.IGNORECASE,
)
BASH_ALLOWLIST = ()
BASH_PARAMETER = r"(?:[A-Za-z_]\w*|[0-9]+|[@*])(?:\[[^]\n]+\])?"
BASH_PATTERNS = (
    ("associative array or nameref declaration",
     re.compile(r"(?<![\w$./-])(?:declare|local|typeset)[ \t]+(?:-[a-zA-Z]+[ \t]+)*"
                r"-[a-zA-Z]*[An][a-zA-Z]*(?![\w-])")),
    *((f"{command} builtin", re.compile(rf"(?<![\w$./-]){command}(?![\w.-])"))
      for command in ("mapfile", "readarray", "coproc")),
    ("case-changing expansion",
     re.compile(rf"\$\{{!?{BASH_PARAMETER}[,^][^}}\n]*\}}")),
    ("parameter transformation", re.compile(rf"\$\{{!?{BASH_PARAMETER}@[A-Za-z]\}}")),
    ("negative array index", re.compile(r"\b[A-Za-z_]\w*\[[ \t]*-[0-9]+[ \t]*\]")),
)
WORKFLOW_FIELD = re.compile(
    r"""^ *(?:- +)?(?P<field>(?P<quote>['"]?)(?P<key>[\w-]+)(?P=quote))[ \t]*:[ \t]*(?P<value>.*)$"""
)
WORKFLOW_COMMIT_REF = re.compile(r"[^@\s]+@[0-9a-fA-F]{40}")
WORKFLOW_TRIGGER = re.compile(
    r"""(?:^|[\[{,]|^- +)[ \t]*(['"]?)(pull_request_target|workflow_run)\1(?=[ \t]*(?:[:,}\]]|$))"""
)
WORKFLOW_FLOW_END = {"[": "]", "{": "}"}
WORKFLOW_FLOW_START = re.compile(r"(?:[&!]\S+[ \t]+)*[\[{]")
WORKFLOW_FLOW_TOKEN = re.compile(
    r"""(?P<uses>(?P<quote>['"]?)uses(?P=quote))[ \t]*:|"""
    r"""'(?:[^']|'')*'|"(?:[^"\\]|\\.)*"|[][{},:'"]|[^\s\[\]{},:]+"""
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
    nul = data.find(b"\0")
    if nul != -1:
        if Path(path).suffix.lower() in BINARY_EXTENSIONS:
            return None, None
        prefix = data[:nul].decode("utf-8", errors="replace")
        return None, problem(path, "NUL is only allowed in approved binary files",
                             *location(prefix, len(prefix)))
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
        mismatch = f"{path} differs from the recorded upstream copy."
        if path in UNCHANGED_COPIES:
            return (f"{mismatch} {REFERENCES} states this copy is byte-identical. Restore the file "
                    "or update that statement and UNCHANGED_COPIES in tests/test_integrity.py together.")
        return (f"{mismatch} If you synced a newer upstream, update its pin in SOURCES and, "
                f"for a tag pin, TAGS in {UPSTREAM_CHECKER} and in {REFERENCES}, then run "
                f"python3 {UPSTREAM_CHECKER} --write (needs network). If you adapted the file, "
                "delete its row. Never edit a hash by hand.")
    return None


def manifest_row_problems(fields, line, tracked, local_hashes):
    if len(fields) != 5:
        return [problem(MANIFEST, "manifest row must have five tab-separated fields", line)]
    digest, path, owner_repo, commit, _ = fields
    problems = []
    error = manifest_file_problem(path, digest, tracked, local_hashes)
    if error:
        problems.append(problem(MANIFEST, error, line, len(digest) + 2))
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        column = len(digest) + len(path) + len(owner_repo) + 4
        problems.append(problem(MANIFEST, "upstream commit must be 40 lowercase hexadecimal characters",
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


def load_upstream_checker():
    spec = importlib.util.spec_from_file_location(
        "check_upstream", ROOT / UPSTREAM_CHECKER)
    upstream = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(upstream)
    return upstream


def documented_pin(references, owner_repo, ref, upstream_path):
    link = (rf"\]\(https://github\.com/{re.escape(owner_repo)}/"
            rf"(?:blob|commit|tree|releases/tag)/{re.escape(ref)}(?:/([^?#)\s]*))?(?=[?#)\s])")
    upstream_path = upstream_path.rstrip("/")
    for match in re.finditer(link, references):
        linked_path = (match[1] or "").rstrip("/")
        if not linked_path or upstream_path == linked_path or upstream_path.startswith(linked_path + "/"):
            return True
    return False


def manifest_source_problems(text, references, upstream):
    covered, paths, problems = set(), set(), []
    for line, row in enumerate(text.splitlines(), 1):
        fields = row.split("\t")
        if len(fields) != 5:
            continue
        _, path, _, _, _ = fields
        paths.add(path)
        source = upstream.matching_source(fields, upstream.SOURCES)
        if source is None:
            problems.append(problem(MANIFEST,
                                    f"row must match a pinned source and path mapping. {PIN_LOCATION}",
                                    line))
        else:
            covered.add(source)
    for source in upstream.SOURCES:
        owner_repo, commit, upstream_path, local_path = source
        if source not in covered:
            problems.append(problem(local_path, f"source has no manifest rows. {PIN_LOCATION}"))
        ref = upstream.TAGS.get(commit, commit)
        if not documented_pin(references, owner_repo, ref, upstream_path):
            problems.append(problem(REFERENCES, f"{owner_repo}@{ref}/{upstream_path} pin must appear "
                                    f"in {REFERENCES}. {PIN_LOCATION}"))
    problems.extend(problem(path, "unchanged copy must be in the manifest")
                    for path in sorted(UNCHANGED_COPIES - paths))
    return problems


def hidden_characters(path, text):
    for line, content in enumerate(text.split("\n"), 1):
        previous_char, previous_category = None, None
        for column, char in enumerate(content, 1):
            category = unicodedata.category(char)
            code = ord(char)
            if (category in {"Cf", "Co", "Cs"} or (category == "Cc" and char not in "\t\r")
                    or code in HIDDEN_CODEPOINTS
                    or (0xFE00 <= code <= 0xFE0F and previous_category not in {"So", "Sm"}
                        and not (code >= 0xFE0E and previous_char in TEXT_EMOJI_BASES))):
                yield path, code, line, column
            previous_char, previous_category = char, category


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


def untracked_payload_problems(root, tracked):
    entries = walk_files(root, COPIED_DIRS, COPY_EXCLUDES)
    return [problem(path, "copied file must be tracked") for path, _ in sorted(entries)
            if path not in tracked]


def python_problems(path, text, scan, *args):
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return [problem(path, "invalid Python syntax", exc.lineno or 1, exc.offset or 1)]
    lines = text.split("\n")
    problems = []
    for node, rule in scan(tree, *args):
        if node is None:
            problems.append(problem(path, rule))
            continue
        # AST columns count UTF-8 bytes. Report a one-based character column.
        line = lines[node.lineno - 1].encode("utf-8")
        column = len(line[:node.col_offset].decode("utf-8")) + 1
        problems.append(problem(path, rule, node.lineno, column))
    return problems


def forbidden_call(function, modules, bare_calls):
    if isinstance(function, ast.Name):
        return bare_calls.get(function.id)
    if isinstance(function, ast.Attribute) and isinstance(function.value, ast.Name):
        module = modules.get(function.value.id)
        if function.attr in FORBIDDEN_MODULE_CALLS.get(module, ()):
            return f"{module}.{function.attr}"
    return None


def python_call_hits(tree):
    modules = {name: name for name in FORBIDDEN_MODULE_CALLS}
    bare_calls = {name: name for name in ("eval", "exec", "compile", "__import__")}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for name in node.names:
                if name.name in FORBIDDEN_MODULE_CALLS:
                    modules[name.asname or name.name] = name.name
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module in FORBIDDEN_MODULE_CALLS:
            for name in node.names:
                if name.name in FORBIDDEN_MODULE_CALLS[node.module]:
                    bare_calls[name.asname or name.name] = f"{node.module}.{name.name}"
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = forbidden_call(node.func, modules, bare_calls)
            if name:
                yield node, f"forbidden call to {name}"
        if (isinstance(node, ast.keyword) and node.arg == "shell"
                and not (isinstance(node.value, ast.Constant)
                         and (node.value.value is False or node.value.value is None))):
            yield node, "shell keyword must be literal False or None"


def python_call_problems(path, text):
    return python_problems(path, text, python_call_hits)


def imported_modules(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for name in node.names:
                yield node, name.name
        elif isinstance(node, ast.ImportFrom) and not node.level:
            if node.module == "urllib":
                for name in node.names:
                    yield node, f"urllib.{name.name}"
            elif node.module:
                yield node, node.module


def stdlib_modules(names):
    return None if names is None else set(names) | {"tomllib"}


def python_import_hits(tree, path, stdlib, local_modules):
    exceptions = IMPORT_EXCEPTIONS.get(path, set())
    used = set()
    offline = not path.startswith("tests/")
    for node, module in imported_modules(tree):
        if module in exceptions:
            used.add(module)
            continue
        root = module.split(".", 1)[0]
        network = root in NETWORK_MODULES or module == "urllib.request"
        if offline and network:
            yield node, "network import is forbidden"
        elif stdlib is not None and root not in stdlib and module not in local_modules:
            yield node, "import must be standard library or a local module"
    for module in sorted(exceptions - used):
        yield None, f"unused import exception for {module}"


def python_import_problems(path, text, stdlib, local_modules):
    return python_problems(path, text, python_import_hits, path, stdlib, local_modules)


def local_python_modules(path, tracked):
    if path.startswith("skills/"):
        prefix = "/".join(path.split("/", 2)[:2]) + "/"
        return {name[len(prefix):-3].removesuffix("/__init__").replace("/", ".")
                for name in tracked if name.startswith(prefix) and name.endswith(".py")}
    modules = {Path(name).stem for name in tracked if name.endswith(".py")
               and (name.startswith("hooks/") or re.fullmatch(r"scripts/[^/]+\.py", name))}
    if path.startswith("tests/"):
        modules.add("scripts")
        modules.update(Path(name).stem for name in tracked
                       if name.startswith("tests/") and name.endswith(".py"))
    return modules


def download_problems(sources, allowlist):
    hits = []
    for path, text in sources:
        hits.extend((path, rule, *location(text, match.start()))
                    for rule, pattern in COMMAND_PATTERNS for match in pattern.finditer(text))
        hits.extend((path, f"{match[1].split()[0]} install", *location(text, match.start()))
                    for match in INSTALL_COMMAND.finditer(text))
    return count_problems(hits, allowlist)


class _StartTagFound(Exception):
    pass


class ResourceParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.resources = []

    def handle_starttag(self, tag, attributes):
        if self.getpos() != (1, 0):
            raise _StartTagFound
        # For duplicate attributes, HTML uses the first value.
        attrs = dict(reversed(attributes))
        for attr in RESOURCE_ATTRIBUTES.get(tag, ()):
            value = attrs.get(attr)
            if not value:
                continue
            urls = [value]
            if attr == "srcset":
                urls = [candidate.split()[0] for candidate in value.split(",") if candidate.strip()]
            self.resources.extend((tag, url, attrs.get("integrity")) for url in urls)
        raise _StartTagFound


def resource_problems(path, tag, url, integrity, line, column):
    url = url.strip(ASCII_WHITESPACE).replace("\\", "/")
    try:
        address = urlsplit(url)
    except ValueError:
        yield problem(path, "invalid remote resource URL", line, column)
        return
    if ((address.scheme in {"http", "https"} or url.startswith("//")) and not address.hostname
            or re.match(r"https?:(?!//)", url, re.IGNORECASE)):
        yield problem(path, "invalid remote resource URL", line, column)
        return
    if address.hostname and address.hostname not in RESOURCE_HOSTS:
        yield problem(path, "remote resource host is not approved", line, column)
    if (tag == "script" and address.hostname
            and not any(SRI_HASH.fullmatch(token) for token in (integrity or "").split())):
        rule = "remote script requires a SHA-256, SHA-384 or SHA-512 integrity attribute"
        yield problem(path, rule, line, column)


def html_problems(path, text):
    problems = []
    for match in RESOURCE_TAG.finditer(text):
        # Prose can mention raw-text tags or contain non-HTML markup declarations.
        parser = ResourceParser()
        try:
            parser.feed(text[match.start():])
        except _StartTagFound:
            line, column = location(text, match.start())
            problems.extend(error for tag, url, integrity in parser.resources
                            for error in resource_problems(path, tag, url, integrity, line, column))
    return problems


def branch_url_problems(path, text):
    return [problem(path, "raw GitHub URL must use a 40-hex commit", *location(text, match.start()))
            for match in RAW_GITHUB_URL.finditer(text) if not re.fullmatch(r"[0-9a-fA-F]{40}", match[1])]


def bash_problems(sources, allowlist):
    hits = ((path, rule, line, match.start() + 1)
            for path, text in sources for line, content in enumerate(text.split("\n"), 1)
            if not content.lstrip().startswith("#")
            for rule, pattern in BASH_PATTERNS for match in pattern.finditer(content))
    return count_problems(hits, allowlist, lambda rule: f"Bash 3.2 does not support {rule}")


def workflow_lines(text):
    block_indent = -1
    for number, raw in enumerate(text.splitlines(), 1):
        indent = len(raw) - len(raw.lstrip(" "))
        if block_indent >= 0 and indent > block_indent:
            continue
        line = re.split(r"(?:^|[ \t])#", raw, maxsplit=1)[0].rstrip()
        if line:
            field = WORKFLOW_FIELD.fullmatch(line)
            block_indent = (field.start("field") if field and
                            re.fullmatch(r"[|>][1-9+-]{0,2}", field["value"]) else -1)
            yield number, indent, line, field


def workflow_children(lines, start, parent_indent):
    child_indent = None
    for entry in lines[start + 1:]:
        _, indent, line, _ = entry
        if indent < parent_indent or (indent == parent_indent and not line[indent:].startswith("- ")):
            break
        if child_indent is None:
            child_indent = indent
        if indent == child_indent:
            yield entry


def workflow_flow_uses(lines):
    """Locate flow-style uses keys without interpreting their values."""
    closers = []
    previous = ""
    for number, _, line, field in lines:
        offset = 0
        if not closers:
            value_start = field.start("value") if field else re.match(r" *(?:- +)?", line).end()
            start = WORKFLOW_FLOW_START.match(line, value_start)
            if not start:
                continue
            offset = start.end() - 1
        for match in WORKFLOW_FLOW_TOKEN.finditer(line, offset):
            token = match[0]
            if token in WORKFLOW_FLOW_END:
                closers.append(WORKFLOW_FLOW_END[token])
            elif token == closers[-1]:
                closers.pop()
                if not closers:
                    break
            elif match["uses"] and previous in {"[", "{", ","}:
                yield number, match.start("uses") + 1
            previous = token


def unreadable_workflow_triggers(value):
    if value.startswith(("&", "*", "!", "|", ">")):
        return True
    if value[:1] in WORKFLOW_FLOW_END:
        tokens = [match[0] for match in WORKFLOW_FLOW_TOKEN.finditer(value)]
        return ("'" in tokens or '"' in tokens or
                any(tokens.count(start) != tokens.count(end)
                    for start, end in WORKFLOW_FLOW_END.items()))
    return False


def workflow_trigger_problems(path, number, field, children):
    value = field["value"]
    if unreadable_workflow_triggers(value):
        yield problem(path, "use a plain event or a block list or map for workflow triggers",
                      number, field.start("value") + 1)
        return
    events = [(number, field.start("value"), value)] if value else (
        (line, margin, event[margin:]) for line, margin, event, _ in children
    )
    for line, margin, event in events:
        for match in WORKFLOW_TRIGGER.finditer(event):
            yield problem(path, "forbidden workflow trigger", line, margin + match.start(2) + 1)


def workflow_reference_problem(ref):
    if ref.startswith("./"):
        return "workflow uses must use $/path for same-repository references"
    valid = (re.fullmatch(r"\$/[^@\s]+", ref) if ref.startswith("$/") else
             WORKFLOW_COMMIT_REF.fullmatch(ref))
    if not valid:
        return "workflow uses must be $/path or pinned to a 40-hex commit"
    return None


def checkout_credentials_disabled(lines, index, field_indent):
    start = index
    while start > 0 and lines[start][1] >= field_indent:
        start -= 1
    if not re.match(r" *-(?: |$)", lines[start][2]):
        return False

    for position in range(start, len(lines)):
        _, indent, _, field = lines[position]
        if position != start and indent < field_indent:
            break
        if field and field.start("field") == field_indent and field["key"] == "with":
            return any(item and item["key"] == "persist-credentials"
                       and item["value"].strip("'\"") == "false"
                       for _, _, _, item in workflow_children(lines, position, field_indent))
    return False


def workflow_problems(path, text):
    """Check block-style fields and short trigger lists and report unsupported forms."""
    lines = list(workflow_lines(text))
    flow_uses = list(workflow_flow_uses(lines))
    flow_uses_lines = {line for line, _ in flow_uses}
    problems = [problem(path, "workflow uses must be written as a block mapping key", line, column)
                for line, column in flow_uses]
    has_permissions = False
    for index, (number, _, _, field) in enumerate(lines):
        if not field:
            continue
        key, value = field.group("key", "value")
        indent = field.start("field")
        if key == "permissions" and indent == 0:
            has_permissions = ((value.startswith("{") and value.endswith("}")) or
                               (not value and any(item for _, _, _, item in
                                                  workflow_children(lines, index, 0))))
        elif key == "on" and indent == 0:
            problems.extend(workflow_trigger_problems(path, number, field,
                                                      workflow_children(lines, index, 0)))
        elif key == "uses" and number not in flow_uses_lines:
            ref = value.strip("'\"")
            reason = workflow_reference_problem(ref)
            if reason:
                problems.append(problem(path, reason, number, indent + 1))
            if (ref.split("@")[0].lower() == "actions/checkout"
                    and not checkout_credentials_disabled(lines, index, indent)):
                problems.append(problem(path, "checkout must set persist-credentials to false",
                                        number, indent + 1))
    if not has_permissions:
        problems.append(problem(path, "workflow must declare a top-level permissions block"))
    return problems


def git_output(root, *args):
    try:
        result = subprocess.run(["git", *args], cwd=root, capture_output=True)
    except OSError as exc:
        raise AssertionError(f"Git is unavailable: {exc}") from None
    stderr = os.fsdecode(result.stderr).strip()
    if result.returncode:
        raise AssertionError(f"git {' '.join(args)} failed in {root}: {stderr}")
    return result.stdout, stderr


def git_entries(root):
    if not (root / ".git").exists():
        raise unittest.SkipTest("No .git entry in source export; tracked file checks require Git")
    stdout, stderr = git_output(root, "rev-parse", "--show-toplevel")
    top_level = os.fsdecode(stdout.removesuffix(b"\n"))
    if not top_level or Path(top_level).resolve() != root.resolve():
        raise AssertionError(f"Git reported top level {top_level!r}, expected {root}: {stderr}")
    data, _ = git_output(root, "ls-files", "-s", "-z")
    entries = []
    for record in filter(None, data.split(b"\0")):
        header, name = record.split(b"\t", 1)
        entries.append((os.fsdecode(name), header.split()[0].decode("ascii")))
    return entries


class TrackedIntegrityTests(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.entries = git_entries(ROOT)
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

    def test_files_copied_from_packaged_directories_are_tracked(self):
        self.assertEqual(untracked_payload_problems(ROOT, self.tracked), [])

    def test_python_does_not_call_dynamic_execution_or_shell(self):
        sources = self.text_sources(lambda path: path.endswith(".py") and not path.startswith("tests/"))
        self.assertEqual([error for path, text in sources
                          for error in python_call_problems(path, text)], [])

    def test_python_imports_follow_payload_and_test_policy(self):
        stdlib = stdlib_modules(getattr(sys, "stdlib_module_names", None))
        folders = ("hooks/", "scripts/", "skills/", "tests/")
        sources = dict(self.text_sources(lambda path: path.startswith(folders) and path.endswith(".py")))
        paths = sorted(sources.keys() | IMPORT_EXCEPTIONS.keys())
        self.assertEqual([error for path in paths for error in python_import_problems(
            path, sources.get(path, ""), stdlib, local_python_modules(path, self.tracked)
        )], [])
        if stdlib is None:
            with self.subTest(rule="standard-library membership"):
                self.skipTest("Python 3.10+ is required for sys.stdlib_module_names")

    def test_shipped_text_avoids_download_decode_and_install_commands(self):
        folders = ("skills/", "hooks/", "scripts/", "agents/", "guidelines/", "rules/")
        sources = self.text_sources(lambda path: path == "setup.sh" or path.startswith(folders))
        self.assertEqual(download_problems(sources, COMMAND_ALLOWLIST), [])

    def test_skill_markup_uses_reviewed_remote_hosts_and_script_integrity(self):
        sources = self.text_sources(lambda path: path.startswith("skills/"))
        self.assertEqual([error for path, text in sources for error in html_problems(path, text)], [])

    def test_shipped_raw_github_urls_use_commit_refs(self):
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
        references = (ROOT / REFERENCES).read_text(encoding="utf-8")
        self.assertEqual(manifest_problems(text, self.tracked, hashes)
                         + manifest_source_problems(text, references, load_upstream_checker()), [])


class PayloadIntegrityTests(unittest.TestCase):
    def test_workflows_use_pinned_actions_and_restricted_triggers(self):
        paths = sorted((ROOT / ".github/workflows").iterdir())
        self.assertEqual([
            error for path in paths if path.suffix in {".yml", ".yaml"} and path.is_file()
            for error in workflow_problems(path.relative_to(ROOT), path.read_text(encoding="utf-8"))
        ], [])

    def test_packaged_directories_have_no_symlinks(self):
        self.assertEqual(symlink_problems(walk_files(ROOT, PAYLOAD_DIRS)), [])

    def test_shipped_bash_entry_points_avoid_newer_constructs(self):
        paths = ("setup.sh", "skills/drawio/scripts/validate-drawio.sh")
        sources = ((path, (ROOT / path).read_text(encoding="utf-8")) for path in paths)
        self.assertEqual(bash_problems(sources, BASH_ALLOWLIST), [])

    def test_copy_exclusions_match_the_installer(self):
        setup = (ROOT / "setup.sh").read_text(encoding="utf-8")
        array = re.search(r"^COPY_EXCLUDES=\(([^)]*)\)", setup, re.MULTILINE)
        self.assertIsNotNone(array, "setup.sh must declare COPY_EXCLUDES")
        self.assertEqual(COPY_EXCLUDES, set(shlex.split(array[1])))


class IntegrityCheckerTests(unittest.TestCase):
    def test_flags_hidden_unicode_and_invalid_utf8(self):
        payloads = [
            ("text.md", "\t\r\nx\u200b\ue000\x7f".encode("utf-8")),
            ("bad.md", b"\xc3\xa9\n \xff"),
            ("image.png", b"\0\xff"),
            ("nul.md", b"\xc3\xa9\n\xc3\xa9\0remaining text"),
            ("text.png", "\u200b".encode("utf-8")),
        ]
        self.assertEqual(unicode_problems(payloads, ()), [
            "bad.md:2:2: text must be valid UTF-8",
            "nul.md:2:2: NUL is only allowed in approved binary files",
            "text.md:2:2: hidden Unicode U+200B",
            "text.md:2:3: hidden Unicode U+E000",
            "text.md:2:4: hidden Unicode U+007F",
            "text.png:1:1: hidden Unicode U+200B",
        ])

    def test_flags_invisible_fillers_and_selectors_outside_symbol_context(self):
        for code in (0x034F, 0x115F, 0x1160, 0x17B4, 0x17B5, *range(0x180B, 0x1810),
                     0x3164, 0xFFA0, 0xFE00, 0xFE0F, 0xE0100, 0xE01EF):
            with self.subTest(code=f"U+{code:04X}"):
                self.assertEqual(list(hidden_characters("text.md", "A" + chr(code))),
                                 [("text.md", code, 1, 2)])
        self.assertEqual(list(hidden_characters("text.md", "\u27a1\ufe0f+\ufe0e")), [])
        self.assertEqual(list(hidden_characters("text.md", "\u27a1\n\ufe0f")),
                         [("text.md", 0xFE0F, 2, 1)])

    def test_accepts_standard_emoji_presentation_after_text_bases(self):
        self.assertEqual(list(hidden_characters("text.md", "1\ufe0f\u20e3")), [])
        for base in "#*0123456789\u203c\u2049\u2139\u3030\u303d":
            with self.subTest(base=base):
                for selector in ("\ufe0e", "\ufe0f"):
                    self.assertEqual(list(hidden_characters("text.md", base + selector)), [])
                for code in (0xFE00, 0xFE0D):
                    self.assertEqual(list(hidden_characters("text.md", base + chr(code))),
                                     [("text.md", code, 1, 2)])

    def assert_git_failure(self, root, expected):
        with self.assertRaises(Exception) as caught:
            git_entries(root)
        self.assertIs(type(caught.exception), AssertionError)
        self.assertRegex(str(caught.exception), expected)

    def test_git_skips_only_for_source_exports(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaisesRegex(unittest.SkipTest, "source export"):
                git_entries(root)
            (root / ".git").touch()
            with patch("subprocess.run", side_effect=FileNotFoundError):
                self.assert_git_failure(root, "Git is unavailable")
            with patch("subprocess.run", return_value=subprocess.CompletedProcess(
                    [], 128, b"", b"fatal: broken index")):
                self.assert_git_failure(root, "fatal: broken index")
            other_root = root.with_name("other-worktree")
            with patch("subprocess.run", return_value=subprocess.CompletedProcess(
                    [], 0, os.fsencode(other_root), b"warning: different checkout")):
                self.assert_git_failure(root, rf"{re.escape(str(other_root))}.*warning: different checkout")
            with patch("subprocess.run", return_value=subprocess.CompletedProcess(
                    [], 0, b"", b"warning: no top level")):
                self.assert_git_failure(root, "warning: no top level")
            with patch("subprocess.run", side_effect=[
                    subprocess.CompletedProcess([], 0, os.fsencode(root.resolve()), b""),
                    subprocess.CompletedProcess([], 128, b"", b"fatal: cannot read index"),
            ]):
                self.assert_git_failure(root, "fatal: cannot read index")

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

    def test_flags_symlinks_and_untracked_payload_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("skills/demo/a.md", "skills/demo/local.py", "skills/demo/.env",
                         "skills/demo/.DS_Store", "skills/demo/__pycache__/ignored.pyc",
                         "agents/x.md", "hooks/scripts/x.py", "external/outside.md"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
            (root / "skills/demo/link").symlink_to(root / "external", target_is_directory=True)
            (root / "guidelines").symlink_to(root / "external", target_is_directory=True)
            self.assertEqual(symlink_problems(walk_files(root, PAYLOAD_DIRS)), [
                "guidelines:1:1: packaged files and directories must not be symlinks",
                "skills/demo/link:1:1: packaged files and directories must not be symlinks",
            ])
            self.assertEqual(untracked_payload_problems(root, {"skills/demo/a.md"}), [
                f"{path}:1:1: copied file must be tracked"
                for path in ("agents/x.md", "hooks/scripts/x.py", "skills/demo/.env",
                             "skills/demo/link", "skills/demo/local.py")
            ])

    def test_flags_forbidden_calls_and_shell_keywords(self):
        for expression, column, rule in [
            ("eval(text)", 1, "forbidden call to eval"),
            ("exec(text)", 1, "forbidden call to exec"),
            ("compile(text, path, mode)", 1, "forbidden call to compile"),
            ("__import__(name)", 1, "forbidden call to __import__"),
            ("os.system(command)", 1, "forbidden call to os.system"),
            ("os.popen(command)", 1, "forbidden call to os.popen"),
            ("subprocess.getoutput(command)", 1, "forbidden call to subprocess.getoutput"),
            ("subprocess.getstatusoutput(command)", 1, "forbidden call to subprocess.getstatusoutput"),
            ("run(command, shell=True)", 14, "shell keyword must be literal False or None"),
            ("run(command, shell=enabled)", 14, "shell keyword must be literal False or None"),
            ("run(command, shell=0)", 14, "shell keyword must be literal False or None"),
        ]:
            with self.subTest(rule=rule):
                self.assertEqual(python_call_problems("skills/demo/check.py",
                                                      f"\n{expression}\n"), [
                    f"skills/demo/check.py:2:{column}: {rule}",
                ])
        self.assertEqual(python_call_problems("scripts/check.py",
                          "re.compile(pattern)\nrun(command, shell=False)\n"
                          "run(command, shell=None)\n"), [])

    def test_flags_calls_through_os_import_aliases(self):
        for statement, call, name in (
            ("import os as operating", "operating.system(command)", "os.system"),
            ("import os as operating", "operating.popen(command)", "os.popen"),
            ("from os import system", "system(command)", "os.system"),
            ("from os import popen as launch", "launch(command)", "os.popen"),
            ("from os import popen", "popen(command)", "os.popen"),
            ("from os import system as launch", "launch(command)", "os.system"),
        ):
            with self.subTest(statement=statement, call=call):
                self.assertEqual(python_call_problems("scripts/check.py", f"{statement}\n{call}"),
                                 [f"scripts/check.py:2:1: forbidden call to {name}"])

    def test_flags_invalid_python_syntax_without_printing_source(self):
        self.assertEqual(python_call_problems("scripts/check.py", "pass\n!\n"),
                         ["scripts/check.py:2:1: invalid Python syntax"])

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

    def test_network_imports_are_forbidden_even_without_a_stdlib_inventory(self):
        path = "hooks/scripts/check.py"
        text = "import socket\nimport ssl\nimport socketserver\nfrom wsgiref.simple_server import demo\n"
        for modules in (None, {"socket", "ssl", "socketserver", "wsgiref"}):
            with self.subTest(modules=modules):
                self.assertEqual(python_import_problems(path, text, modules, set()), [
                    f"{path}:{line}:1: network import is forbidden" for line in range(1, 5)
                ])
        self.assertEqual(python_import_problems(path, "import third_party\n", None, set()), [])

    def test_tomllib_is_allowed_on_310_but_guarded_third_party_imports_are_not(self):
        path = "scripts/check.py"
        text = ("try:\n    import tomllib\nexcept ImportError:\n    pass\n"
                "try:\n    import third_party\nexcept ImportError:\n    pass\n")
        self.assertEqual(python_import_problems(path, text, stdlib_modules({"os"}), set()),
                         [f"{path}:6:5: import must be standard library or a local module"])

    def test_ignores_relative_imports_and_derives_tool_modules_from_tracked_paths(self):
        path = "hooks/scripts/check.py"
        tracked = {"hooks/lib/sibling.py", "hooks/install_hooks.py", "scripts/new_tool.py",
                   "scripts/subdir/outside.py", "tests/test_helpers.py"}
        text = ("from . import unseen\nfrom .socket import local\nimport sibling, install_hooks\n"
                "import new_tool\nimport outside\n")
        self.assertEqual(python_import_problems(path, text, set(), local_python_modules(path, tracked)),
                         [f"{path}:5:1: import must be standard library or a local module"])
        path = "tests/test_consumer.py"
        self.assertEqual(python_import_problems(path, "import scripts, test_helpers, sibling",
                                              set(), local_python_modules(path, tracked)), [])

    def test_flags_an_unused_import_exception(self):
        path = "skills/skill-creator/eval-viewer/generate_review.py"
        self.assertEqual(python_import_problems(path, "import webbrowser", None, set()),
                         [f"{path}:1:1: unused import exception for http.server"])

    def test_skill_python_imports_can_use_only_their_own_tracked_modules(self):
        path = "skills/demo/scripts/check.py"
        tracked = {"skills/demo/scripts/own.py", "skills/other/scripts/elsewhere.py"}
        text = "from scripts.own import run\nfrom scripts.elsewhere import run\n"
        self.assertEqual(python_import_problems(path, text, set(), local_python_modules(path, tracked)), [
            f"{path}:2:1: import must be standard library or a local module",
        ])

    def test_flags_download_decode_and_install_patterns(self):
        cases = [
            ("curl URL | sh", "download piped to shell"),
            ("curl URL | sudo bash", "download piped to shell"),
            ("wget URL | zsh", "download piped to shell"),
            ("curl URL | /bin/bash", "download piped to shell"),
            ("curl URL | env bash", "download piped to shell"),
            ("curl URL | sudo -E bash -", "download piped to shell"),
            ("curl URL | sudo -u root bash", "download piped to shell"),
            ("curl URL | sudo --user=root bash", "download piped to shell"),
            ("curl URL | sudo env FOO=1 bash", "download piped to shell"),
            ("curl URL | /usr/bin/env bash", "download piped to shell"),
            ("curl URL | /usr/bin/sudo bash", "download piped to shell"),
            ("curl URL | INSTALL_K3S_EXEC=x sh -", "download piped to shell"),
            ("curl URL | tee x | bash", "download piped to shell"),
            ("curl 'URL?a=1&b=2' | bash", "download piped to shell"),
            ("curl URL \\\n | bash", "download piped to shell"),
            ("curl URL | \\\n bash", "download piped to shell"),
            ("curl URL | dash", "download piped to shell"),
            ("curl URL | ksh", "download piped to shell"),
            ("curl URL | python", "download piped to shell"),
            ("wget URL | python3", "download piped to shell"),
            ('bash -c "$(curl URL)"', "download run through substitution"),
            ('bash -lc "$(curl URL)"', "download run through substitution"),
            ('sh -c "$(wget URL)"', "download run through substitution"),
            ('eval "$(curl URL)"', "download run through substitution"),
            ("bash <(curl URL)", "download run through substitution"),
            ("source <(curl URL)", "download run through substitution"),
            (". <(curl URL)", "download run through substitution"),
            ("base64 -d", "base64 decode"),
            ("base64 -D", "base64 decode"),
            ("base64 -di", "base64 decode"),
            ("base64 -id", "base64 decode"),
            ("base64 --decode", "base64 decode"),
            ("b64decode(payload)", "b64decode"),
            ("urlsafe_b64decode(payload)", "b64decode"),
            ("standard_b64decode(payload)", "b64decode"),
            ("atob (payload)", "atob"),
            ("pip install thing", "pip install"),
            ("pip3 install thing", "pip3 install"),
            ("pipx install thing", "pipx install"),
            ("uv pip install thing", "uv install"),
            ("uv tool install thing", "uv install"),
            ("uv python install thing", "uv install"),
            ("uv add thing", "uv add"),
            ("uvx thing", "uvx"),
            ("pipx run thing", "pipx run"),
            ("npm i thing", "npm install"),
            ("npm install thing", "npm install"),
            ("npm ci", "npm install"),
            ("npx thing", "npx"),
            ("yarn add thing", "yarn add"),
            ("pnpm add thing", "pnpm add"),
            ("bun add thing", "bun add"),
            ("apt install thing", "apt install"),
            ("apt-get install thing", "apt-get install"),
            ("gem install thing", "gem install"),
            ("cargo install thing", "cargo install"),
            ("go install thing", "go install"),
            ("brew install thing", "brew install"),
            ("playwright install", "playwright install"),
            ("git clone URL", "git clone"),
        ]
        for source, rule in cases:
            with self.subTest(source=source):
                column = source.index("b64decode") + 1 if rule == "b64decode" else 1
                self.assertEqual(download_problems([("skills/demo/a.md", "\n" + source)], ()),
                                 [f"skills/demo/a.md:2:{column}: {rule}"])
        for source in ("curl URL || bash", "curl URL | sudo tee", "curl URL | tar xz",
                       "curl URL | tee || bash", "curl URL | tee; bash", "uv install thing"):
            with self.subTest(source=source):
                self.assertEqual(download_problems([("setup.sh", source)], ()), [])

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
            '<script src="https://cdn.sheetjs.com/ok.js" integrity="sha384-YWJj"></script>\n'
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
            f"{path}:8:6: remote resource host is not approved",
            f"{path}:8:6: remote script requires a SHA-256, SHA-384 or SHA-512 integrity attribute",
        ])

    def test_resource_scan_accepts_non_markup_with_a_less_than_sign(self):
        self.assertEqual(html_problems("skills/demo/check.py", 'pattern = r"(?<![^x])"\n'), [])

    def test_checks_resource_hosts_in_skill_snippets(self):
        path = "skills/demo/guide.md"
        text = "<script src='https://unapproved.example/script.js'></script>\n"
        self.assertEqual(html_problems(path, text), [
            f"{path}:1:1: remote resource host is not approved",
            f"{path}:1:1: remote script requires a SHA-256, SHA-384 or SHA-512 integrity attribute",
        ])

    def test_scans_resource_tags_after_prose_and_nonstandard_markup_declarations(self):
        path = "skills/demo/a.md"
        for prefix in ("mention `<style>`", "mention `<script>`", "mention `<title>`", "<!["):
            with self.subTest(prefix=prefix):
                text = f'{prefix}\n  <IMG SRC="https://unapproved.example/image.png">'
                self.assertEqual(html_problems(path, text),
                                 [f"{path}:2:3: remote resource host is not approved"])

    def test_scans_complete_tags_with_greater_than_signs_and_unquoted_apostrophes(self):
        path = "skills/demo/a.md"
        src = 'src="https://unapproved.example/x.png"'
        for tag in (f'<img alt="a > b" {src}>', f'<img {src} alt="a > b">',
                    f"<img alt=don't {src}>"):
            with self.subTest(tag=tag):
                self.assertEqual(html_problems(path, "\n " + tag),
                                 [f"{path}:2:2: remote resource host is not approved"])
        self.assertEqual(html_problems(path, f'<img {src} alt="open >'), [])

    def test_checks_srcset_script_href_and_first_duplicate_src(self):
        path = "skills/demo/a.md"
        for tag in (
            '<img srcset="local.png 1x, https://unapproved.example/image.png 2x">',
            '<script href="https://unapproved.example/script.js" integrity="sha256-YQ==">',
            '<ScRiPt xlink:href="//unapproved.example/script.js" integrity="sha512-YWI=">',
            '<img src="https://unapproved.example/image.png" src="local.png">',
        ):
            with self.subTest(tag=tag):
                self.assertEqual(html_problems(path, tag),
                                 [f"{path}:1:1: remote resource host is not approved"])

    def test_rejects_invalid_integrity_tokens_and_invalid_http_urls(self):
        path = "skills/demo/a.md"
        for integrity in ("sha256-", "sha384-a!b", "md5-YWJj"):
            with self.subTest(integrity=integrity):
                self.assertEqual(html_problems(
                    path, f'<script src="https://cdn.sheetjs.com/script.js" integrity="{integrity}">'
                ), [f"{path}:1:1: remote script requires a SHA-256, SHA-384 or SHA-512 integrity attribute"])
        for url in ("https:unapproved.example/x", "http:/unapproved.example/x", "http://[invalid/x",
                    "HTTPS:///unapproved.example/x", "https:\t//cdn.sheetjs.com/x"):
            with self.subTest(url=url):
                self.assertEqual(html_problems(path, f'<img src="{url}">'),
                                 [f"{path}:1:1: invalid remote resource URL"])
        self.assertEqual(html_problems(path, r'<img src="  HTTPS:\\UNAPPROVED.EXAMPLE\x  ">'),
                         [f"{path}:1:1: remote resource host is not approved"])

    def test_raw_github_urls_require_commit_refs(self):
        path = "skills/demo/a.md"
        bases = ("https://raw.githubusercontent.com/owner/repo/",
                 "https://RAW.GITHUBUSERCONTENT.COM/owner/repo/",
                 "raw.githubusercontent.com/owner/repo/", "//raw.githubusercontent.com/owner/repo/",
                 "https://github.com/owner/repo/raw/", "GITHUB.COM/owner/repo/raw/",
                 "https://www.github.com/owner/repo/raw/", "https://github.com:443/owner/repo/raw/",
                 "https://raw.githubusercontent.com:443/owner/repo/")
        for base in bases:
            for ref in ("main", "master", "refs/heads/main", "HEAD", "v1.3.1", "a" * 39):
                with self.subTest(base=base, ref=ref):
                    self.assertEqual(branch_url_problems(path, f"  {base}{ref}/file"),
                                     [f"{path}:1:3: raw GitHub URL must use a 40-hex commit"])
            self.assertEqual(branch_url_problems(path, f"{base}{'aB' * 20}/file"), [])
        self.assertEqual(branch_url_problems(path, "https://github.com/owner/repo/blob/main/file"), [])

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
            ("${1,,}", "case-changing expansion"),
            ("${@^^}", "case-changing expansion"),
            ("${*^}", "case-changing expansion"),
            ("${a[@],,}", "case-changing expansion"),
            ("${x@U}", "parameter transformation"),
            ("${a[@]@Q}", "parameter transformation"),
        ]:
            with self.subTest(source=source):
                self.assertEqual(bash_problems([("setup.sh", f"  # {source}\n  {source}\n")], ()), [
                    f"setup.sh:2:3: Bash 3.2 does not support {rule}",
                ])
        for source, column in (("${a[-1]}", 5), ("${a[ -1 ]}", 5), ("a[-1]=x", 3),
                               ("unset 'a[-1]'", 10)):
            with self.subTest(source=source):
                self.assertEqual(bash_problems([("setup.sh", f"  # {source}\n  {source}\n")], ()),
                                 [f"setup.sh:2:{column}: Bash 3.2 does not support negative array index"])
        self.assertEqual(bash_problems([("setup.sh", 'sed "s|&|x|"\nlocal -a data\n${a[1]}\n')], ()), [])

    def test_bash_allowlist_counts_named_hits_at_only_the_listed_path(self):
        path = "setup.sh"
        rule = "negative array index"
        message = f"Bash 3.2 does not support {rule}"
        allowlist = ((path, rule, 1),)
        fixture = """python3 -c 'print(sys.argv[-1])'\n"""
        self.assertEqual(bash_problems([(path, fixture)], allowlist), [])
        self.assertEqual(bash_problems([(path, fixture * 2 + "mapfile items\n")], allowlist), [
            f"{path}:2:23: {message}",
            f"{path}:3:1: Bash 3.2 does not support mapfile builtin",
        ])
        self.assertEqual(bash_problems([("other.sh", fixture)], allowlist), [
            f"other.sh:1:23: {message}",
            f"{path}:1:1: expected 1 occurrence(s) of {message}, found 0",
        ])


class WorkflowCheckerTests(unittest.TestCase):
    PATH = ".github/workflows/demo.yml"
    PIN = "a0" * 20
    HEADER = "on: pull_request\npermissions:\n  contents: read\njobs:\n"

    def test_accepts_full_commit_pins_and_local_paths(self):
        text = self.HEADER + (
            "  test:\n"
            "    steps:\n"
            f"      - 'uses': 'actions/checkout@{self.PIN}' # v1\n"
            "        with:\n"
            "          persist-credentials: false\n"
            "      - uses: $/.github/actions/check\n"
            "      - run: |\n"
            "          uses: commands can mention an unpinned action\n"
            "      - run: >-\n"
            "          uses: commands can mention an unpinned action\n"
            "  reusable:\n"
            f"    uses: owner/repo/.github/workflows/other.yml@{self.PIN}\n"
            "  local-reusable:\n"
            "    uses : $/.github/workflows/other.yml\n"
        )
        self.assertEqual(workflow_problems(self.PATH, text), [])

    def test_requires_full_commit_pins_for_remote_references(self):
        for ref in ("actions/checkout@v1", "owner/action@abc123", f"owner/action@{self.PIN[:-1]}",
                    f"owner/action@{self.PIN}0", ".github/x", "x", "$/", f"$/action@{self.PIN}"):
            with self.subTest(ref=ref):
                text = self.HEADER + f"  test:\n    steps:\n      - uses : {ref}\n"
                if ref.startswith("actions/checkout"):
                    text += "        with:\n          persist-credentials: false\n"
                self.assertEqual(workflow_problems(self.PATH, text), [
                    f"{self.PATH}:7:9: workflow uses must be $/path or pinned to a 40-hex commit",
                ])

    def test_requires_dollar_slash_for_same_repository_references(self):
        for body, line, column in (
            ("  test:\n    steps:\n      - uses: ./.github/actions/check\n", 7, 9),
            ("  reusable:\n    uses: ./.github/workflows/other.yml\n", 6, 5),
            ("  test:\n    steps:\n      - uses: ./\n", 7, 9),
        ):
            with self.subTest(body=body):
                self.assertEqual(workflow_problems(self.PATH, self.HEADER + body), [
                    f"{self.PATH}:{line}:{column}: workflow uses must use $/path for same-repository references",
                ])

    def test_requires_permissions_at_top_level(self):
        for text in ("jobs:\n  test:\n    permissions: {}\n",
                     "# permissions: {}\njobs: {}\n",
                     "permissions: # no permissions mapping\njobs: {}\n"):
            with self.subTest(text=text):
                self.assertEqual(workflow_problems(self.PATH, text), [
                    f"{self.PATH}:1:1: workflow must declare a top-level permissions block",
                ])
        self.assertEqual(workflow_problems(self.PATH, "permissions: {contents: read}\n"), [])

    def test_flags_forbidden_triggers_in_the_trigger_block(self):
        for triggers, line, column in (
            ("on:\n- pull_request\n- pull_request_target\n", 3, 3),
            ("on:\n  pull_request_target:\n", 2, 3),
            ('"on":\n  - "workflow_run"\n', 2, 6),
            ("on: [pull_request, workflow_run]\n", 1, 20),
            ("on : pull_request_target\n", 1, 6),
            ("on: {workflow_run: {workflows: [CI]}}\n", 1, 6),
        ):
            with self.subTest(triggers=triggers):
                self.assertEqual(workflow_problems(self.PATH, triggers + "permissions: {}\n"), [
                    f"{self.PATH}:{line}:{column}: forbidden workflow trigger",
                ])
        text = """on:
  pull_request:
    paths:
      - workflow_run
permissions: {}
# on: workflow_run
env:
  on: workflow_run
"""
        self.assertEqual(workflow_problems(self.PATH, text), [])
        text = "on:\n- pull_request\nworkflow_run: {}\npermissions: {}\n"
        self.assertEqual(workflow_problems(self.PATH, text), [])

    def test_flags_trigger_declarations_the_scanner_cannot_read(self):
        for triggers, line in (
            ("on: &event pull_request_target\n", 1),
            ("env:\n  EVENT: &event pull_request_target\non: *event\n", 3),
            ("on: !custom workflow_run\n", 1),
            ("on: |\n  pull_request_target\n", 1),
            ("on: >-\n  workflow_run\n", 1),
            ("on: [pull_request,\n  workflow_run]\n", 1),
            ("on: {pull_request: {},\n  workflow_run: {}}\n", 1),
            ('on: {pull_request: {paths: ["src/**"]}\n  }\n', 1),
            ("on: {pull_request: {paths: ['doc]}}\n  /**']}, workflow_run: {}}\n", 1),
        ):
            with self.subTest(triggers=triggers):
                self.assertEqual(workflow_problems(self.PATH, triggers + "permissions: {}\n"), [
                    f"{self.PATH}:{line}:5: use a plain event or a block list or map for workflow triggers",
                ])

    def test_requires_block_style_for_uses_in_flow_mappings(self):
        for steps, line, column in (
            (f"    steps:\n      - {{uses: owner/action@{self.PIN}}}\n", 7, 10),
            (f"    steps: [{{'uses' : owner/action@{self.PIN}}}]\n", 6, 14),
            (f"    steps: &steps [{{uses: owner/action@{self.PIN}}}]\n", 6, 21),
            (f"    steps:\n      - {{\n        uses: owner/action@{self.PIN}\n      }}\n", 8, 9),
        ):
            with self.subTest(steps=steps):
                self.assertEqual(workflow_problems(self.PATH, self.HEADER + "  test:\n" + steps), [
                    f"{self.PATH}:{line}:{column}: workflow uses must be written as a block mapping key",
                ])
        text = self.HEADER + "  test:\n    steps: [{name: 'example {uses: text}', run: 'true'}]\n"
        self.assertEqual(workflow_problems(self.PATH, text), [])

    def test_checks_checkout_inputs_on_the_same_step(self):
        step = (
            self.HEADER + "  test:\n    steps:\n      - name: Checkout\n"
            f"        uses: actions/checkout@{self.PIN}\n"
        )
        for misplaced in (
            "",
            "        with:\n          persist-credentials: true\n",
            "        env:\n          persist-credentials: false\n",
            "      - uses: $/elsewhere\n        with:\n          persist-credentials: false\n",
        ):
            with self.subTest(misplaced=misplaced):
                self.assertEqual(workflow_problems(self.PATH, step + misplaced), [
                    f"{self.PATH}:8:9: checkout must set persist-credentials to false",
                ])
        self.assertEqual(workflow_problems(self.PATH, self.HEADER + (
            "  test:\n    steps:\n      - with:\n"
            '          persist-credentials: "false"\n'
            f"        uses: actions/checkout@{self.PIN}\n"
        )), [])

    def test_checks_checkout_credentials_regardless_of_action_name_case(self):
        text = self.HEADER + f"  test:\n    steps:\n      - uses: Actions/Checkout@{self.PIN}\n"
        self.assertEqual(workflow_problems(self.PATH, text), [
            f"{self.PATH}:7:9: checkout must set persist-credentials to false",
        ])


class UpstreamManifestTests(unittest.TestCase):
    HASH = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    COMMIT = "a" * 40

    @classmethod
    def setUpClass(cls):
        cls.upstream = load_upstream_checker()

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

    def upstream_archive(self, comment, names=("file",), member_comment=None):
        content = io.BytesIO()
        pax = {} if comment is None else {"comment": comment}
        with tarfile.open(fileobj=content, mode="w:gz", format=tarfile.PAX_FORMAT,
                          pax_headers=pax) as archive:
            for name in names:
                member = tarfile.TarInfo(f"project-commit/src/{name}")
                member.size = 3
                if member_comment is not None:
                    member.pax_headers["comment"] = member_comment
                archive.addfile(member, io.BytesIO(b"abc"))
        return content.getvalue()

    def test_rejects_duplicate_mapped_paths_and_a_wrong_archive_commit(self):
        sources = [("owner/repo", self.COMMIT, "src/", "skills/demo/")]
        local = {"skills/demo/file": self.HASH}
        with self.assertRaisesRegex(ValueError, "duplicate mapped archive path.*src/file"):
            self.upstream.archive_rows(self.upstream_archive(self.COMMIT, ("file", "file")),
                                       sources, {})
        with self.assertRaisesRegex(ValueError, "archive commit"):
            self.upstream.archive_rows(self.upstream_archive("b" * 40), sources, local)
        self.assertEqual(len(self.upstream.archive_rows(
            self.upstream_archive(self.COMMIT), sources, local)), 1)

    def test_requires_the_tag_archive_to_name_the_pinned_commit(self):
        sources = [("owner/repo", self.COMMIT, "src/", "skills/demo/")]
        local = {"skills/demo/file": self.HASH}
        tag_url = "https://codeload.github.com/owner/repo/tar.gz/v1.3.1"
        for tag_comment in (None, "b" * 40, self.COMMIT):
            response = io.BytesIO(self.upstream_archive(tag_comment, member_comment=self.COMMIT))
            with self.subTest(comment=tag_comment), patch.multiple(
                    self.upstream, SOURCES=sources, TAGS={self.COMMIT: "v1.3.1"}):
                with patch.object(self.upstream, "urlopen", side_effect=[response]) as urlopen:
                    if tag_comment == self.COMMIT:
                        self.assertEqual(self.upstream.pinned_rows(local), [
                            (self.HASH, "skills/demo/file", "owner/repo", self.COMMIT, "src/file"),
                        ])
                    else:
                        with self.assertRaisesRegex(ValueError, r"owner/repo@v1\.3\.1.*archive commit"):
                            self.upstream.pinned_rows(local)
                    urlopen.assert_called_once_with(tag_url, timeout=30)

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
            (row(good, "main"), ["upstream commit must be 40 lowercase hexadecimal characters"]),
            (row(good, "A" * 40), ["upstream commit must be 40 lowercase hexadecimal characters"]),
            (row(changed), [f"{changed} differs from the recorded upstream copy"]),
            (row(missing), ["local file is missing or is not a regular file"]),
            (row(untracked), ["local file must be tracked"]),
            (row("README.md"), ["local path must be under skills/"]),
            (row("skills/../README.md"), ["local path must be under skills/"]),
            (row(good) * 2, ["duplicate local path"]),
            (row(changed) + row(good),
             [f"{changed} differs from the recorded upstream copy", "local paths must be sorted"]),
            ("malformed\n", ["manifest row must have five tab-separated fields"]),
            (row(good).replace("\n", "\r\n"), ["manifest must use LF line endings"]),
            ("", ["manifest must contain rows"]),
        ):
            with self.subTest(rules=rules):
                problems = manifest_problems(text, tracked, local)
                self.assertEqual([error.split(": ", 1)[1].split(". If", 1)[0]
                                  for error in problems], rules)
                for error in problems:
                    self.assertRegex(error, rf"^{re.escape(MANIFEST)}:\d+:\d+: ")
                    if "recorded upstream copy" in error:
                        self.assertIn("If you synced a newer upstream", error)
                        self.assertIn("SOURCES", error)
                        self.assertIn("TAGS", error)
                        self.assertIn("docs/references.md, then run", error)
                        self.assertIn("python3 .github/scripts/check_upstream.py --write (needs network)",
                                      error)
                        self.assertIn("If you adapted the file, delete its row", error)
                        self.assertIn("Never edit a hash by hand", error)

    def test_manifest_provenance_requires_exact_rows_documented_pins_and_coverage(self):
        sources = (
            ("owner/repo", self.COMMIT, "src/", "skills/demo/"),
            ("owner/repo", self.COMMIT, "other/subdir/", "skills/second/"),
            ("other/tagged", "b" * 40, "src/file", "skills/tagged/file"),
        )
        references = (f"[source](https://github.com/owner/repo/tree/{self.COMMIT}/src)\n"
                      f"[parent](https://github.com/owner/repo/tree/{self.COMMIT}/other)\n"
                      "[tag](https://github.com/other/tagged/releases/tag/v1.3.1)\n")
        rows = [
            (self.HASH, "skills/demo/file", "owner/repo", self.COMMIT, "src/file"),
            (self.HASH, "skills/second/file", "owner/repo", self.COMMIT, "other/subdir/file"),
            (self.HASH, "skills/tagged/file", "other/tagged", "b" * 40, "src/file"),
        ]
        pin_location = "SOURCES and TAGS in .github/scripts/check_upstream.py"
        with patch.multiple(self.upstream, SOURCES=sources, TAGS={"b" * 40: "v1.3.1"}), \
                patch(f"{__name__}.UNCHANGED_COPIES", {"skills/demo/file"}):
            check = self.upstream.format_manifest
            self.assertEqual(manifest_source_problems(check(rows), references, self.upstream), [])
            for wrong in (
                (self.HASH, "skills/demo/file", "other/repo", self.COMMIT, "src/file"),
                (self.HASH, "skills/demo/file", "owner/repo", "c" * 40, "src/file"),
                (self.HASH, "skills/demo/file", "owner/repo", self.COMMIT, "src/different"),
            ):
                errors = manifest_source_problems(check([wrong, *rows[1:]]), references, self.upstream)
                row_error, = [error for error in errors if error.startswith(f"{MANIFEST}:1:1:")]
                self.assertIn("row must match a pinned source and path mapping", row_error)
                self.assertIn(pin_location, row_error)
            errors = manifest_source_problems(check(rows[1:]), references, self.upstream)
            empty_source, = [e for e in errors if "skills/demo/:1:1: source has no manifest rows" in e]
            self.assertIn(pin_location, empty_source)
            self.assertTrue(any("skills/demo/file:1:1: unchanged copy must be in the manifest" in e
                                for e in errors))
            wrong_docs = references.replace(self.COMMIT, "c" * 40).replace("other/tagged", "other/wrong")
            errors = manifest_source_problems(check(rows), wrong_docs, self.upstream)
            self.assertEqual(len(errors), 3)
            for error in errors:
                self.assertIn("pin must appear in docs/references.md", error)
                self.assertIn(pin_location, error)
            for unrelated in ("LICENSE", "oth", "other/subdir/unrelated.md"):
                with self.subTest(unrelated=unrelated):
                    wrong_path = references.replace(f"/{self.COMMIT}/other)", f"/{self.COMMIT}/{unrelated})")
                    error, = manifest_source_problems(check(rows), wrong_path, self.upstream)
                    self.assertIn("other/subdir/", error)

    def test_main_handles_failed_and_damaged_downloads_in_one_line(self):
        url = "https://codeload.github.com/owner/repo/tar.gz/" + self.COMMIT
        sources = [("owner/repo", self.COMMIT, "src/", "skills/demo/")]
        not_found = HTTPError(url, 404, "Not Found", {}, io.BytesIO())
        self.addCleanup(not_found.close)
        interrupted = io.BytesIO()
        interrupted.read = Mock(side_effect=IncompleteRead(b"partial", 30))
        for response, cause in (
            (not_found, "HTTP Error 404"),
            (io.BytesIO(self.upstream_archive(self.COMMIT)[:-8]), "damaged gzip"),
            (interrupted, "IncompleteRead"),
        ):
            with self.subTest(cause=cause), patch.multiple(self.upstream, SOURCES=sources, TAGS={}):
                with patch.object(self.upstream, "tracked_skill_hashes", return_value={}), \
                        patch.object(self.upstream, "urlopen", side_effect=[response]) as urlopen, \
                        redirect_stderr(io.StringIO()) as stderr:
                    self.assertEqual(self.upstream.main([]), 1)
                urlopen.assert_called_once_with(url, timeout=30)
                self.assertEqual(len(stderr.getvalue().splitlines()), 1)
                self.assertIn(f"owner/repo@{self.COMMIT}", stderr.getvalue())
                self.assertIn(cause, stderr.getvalue())

    def test_main_reports_matches_and_dropped_rows_after_a_good_download(self):
        path = "skills/demo/file"
        row = (self.HASH, path, "owner/repo", self.COMMIT, "src/file")
        expected = self.upstream.format_manifest([row])
        sources = [("owner/repo", self.COMMIT, "src/", "skills/demo/")]
        url = "https://codeload.github.com/owner/repo/tar.gz/" + self.COMMIT
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = root / "copies.tsv"
            manifest.write_text(expected, encoding="utf-8")
            for digest, status in ((self.HASH, 0), ("0" * 64, 1)):
                with self.subTest(status=status), patch.multiple(
                        self.upstream, ROOT=root, MANIFEST=manifest, SOURCES=sources, TAGS={}):
                    response = io.BytesIO(self.upstream_archive(self.COMMIT))
                    with patch.object(self.upstream, "tracked_skill_hashes", return_value={path: digest}), \
                            patch.object(self.upstream, "urlopen", side_effect=[response]) as urlopen, \
                            redirect_stderr(io.StringIO()) as stderr, redirect_stdout(io.StringIO()) as stdout:
                        self.assertEqual(self.upstream.main([]), status)
                    urlopen.assert_called_once_with(url, timeout=30)
                    if status == 0:
                        self.assertIn("matches 1 files", stdout.getvalue())
                        self.assertEqual(stderr.getvalue(), "")
                    else:
                        lines = stderr.getvalue().splitlines()
                        self.assertIn("-" + expected.rstrip("\n"), lines[:-1])
                        self.assertIn("copies.tsv", lines[-1])
                        self.assertIn("python3 .github/scripts/check_upstream.py --write", lines[-1])
                    self.assertEqual(manifest.read_bytes(), expected.encode("utf-8"))

    def test_write_reports_changed_rows_and_rejects_an_empty_source_mapping(self):
        row = (self.HASH, "skills/demo/file", "owner/repo", self.COMMIT, "src/file")
        second = (self.HASH, "skills/second/file", "owner/repo", self.COMMIT, "other/file")
        sources = [("owner/repo", self.COMMIT, "src/", "skills/demo/"),
                   ("owner/repo", self.COMMIT, "other/", "skills/second/")]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = root / "copies.tsv"
            manifest.write_text("old row\n", encoding="utf-8")
            with patch.multiple(self.upstream, ROOT=root, MANIFEST=manifest, SOURCES=sources), \
                    patch.object(self.upstream, "tracked_skill_hashes", return_value={}), \
                    patch.object(self.upstream, "pinned_rows", return_value=[row]) as pinned_rows, \
                    redirect_stderr(io.StringIO()) as stderr, redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(self.upstream.main(["--write"]), 1)
                self.assertIn("source has no matching rows: skills/second/", stderr.getvalue())
                self.assertEqual(manifest.read_bytes(), b"old row\n")
                pinned_rows.return_value = [row, second]
                self.assertEqual(self.upstream.main(["--write"]), 0)
            expected = self.upstream.format_manifest([row, second])
            self.assertEqual(manifest.read_bytes(), expected.encode("utf-8"))
            self.assertIn("-old row\n", stdout.getvalue())
            for line in expected.splitlines():
                self.assertIn(f"+{line}\n", stdout.getvalue())

    def test_each_documented_unchanged_copy_is_required_and_has_a_specific_remedy(self):
        sources = [("owner/repo", self.COMMIT, "src/", "skills/")]
        references = f"[source](https://github.com/owner/repo/tree/{self.COMMIT}/src)"
        copies = (
            "skills/frontend-design/SKILL.md",
            "skills/drawio/references/mxfile.xsd",
            "skills/skill-creator/LICENSE.txt",
        )
        with patch.multiple(self.upstream, SOURCES=sources, TAGS={}):
            for missing in copies:
                with self.subTest(missing=missing):
                    rows = [(self.HASH, path, "owner/repo", self.COMMIT,
                             "src/" + path.removeprefix("skills/"))
                            for path in copies if path != missing]
                    self.assertEqual(manifest_source_problems(
                        self.upstream.format_manifest(rows), references, self.upstream
                    ), [f"{missing}:1:1: unchanged copy must be in the manifest"])
                    changed = (self.HASH, missing, "owner/repo", self.COMMIT,
                               "src/" + missing.removeprefix("skills/"))
                    error, = manifest_problems(self.upstream.format_manifest([changed]),
                                               {missing}, {missing: "0" * 64})
                    self.assertIn(f"{missing} differs from the recorded upstream copy", error)
                    self.assertIn("docs/references.md states this copy is byte-identical", error)
                    self.assertIn("Restore the file", error)
                    self.assertIn("update that statement and UNCHANGED_COPIES", error)
                    self.assertNotIn("delete its row", error)
                    self.assertNotIn("--write", error)
