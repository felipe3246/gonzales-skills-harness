#!/usr/bin/env python3
"""Project rules/*.md and agents/*.md into each client's native project format.

Source of truth: rules/<name>.md with this exact frontmatter shape:

    ---
    description: One line saying when the rule applies.
    globs:
      - "path/glob/**"
    ---

Scalars may be plain, 'single-quoted' ('' escapes a quote) or
"double-quoted" (JSON-compatible escapes). Unknown or duplicate keys,
unclosed quotes and empty values are rejected.

Projections (generated, never edit by hand):
    .claude/rules/<name>.md   Claude Code  paths: [list]
    .agents/rules/<name>.md   Antigravity  trigger: glob + globs: "a, b" (comma-separated string)
    .kiro/steering/<name>.md  Kiro         inclusion: fileMatch + fileMatchPattern
                                           (plain string for one glob, inline array for several)

Subagents come from agents/<name>.md (optional folder). Frontmatter:

    ---
    name: <file stem, lowercase, digits and '-'>
    description: When the caller should delegate to it.
    capabilities:          # neutral tool scope: read (required), web, shell, write
      - read
    claude-model: sonnet   # optional per-client overrides; omitted = inherit
    ---

Optional overrides: claude-model, claude-effort, codex-model, codex-effort,
kiro-model, antigravity-model. The body is the system prompt.

Agent projections (generated, never edit by hand):
    .claude/agents/<name>.md    Claude Code  tools, model: inherit, optional effort
    .agents/agents/<name>.md    Antigravity  tools, subagent: true, mainAgent: false
    .codex/agents/<name>.toml   Codex        name, description, developer_instructions
    .kiro/agents/<name>.json    Kiro V3      tools, permissions (fs_write deny when read-only)

A rule projection is owned by this script only when the first non-empty line
after its frontmatter is the exact generated marker for its own name. An
agent projection is owned when its marker is a comment on the first
frontmatter line (.md), the first line (.toml), or starts "prompt" (.json).
Owned files are rewritten atomically or removed when stale; anything else
(manual files, symlinks, symlinked folders) makes the run fail untouched, and
so does a foreign agent file that declares a generated agent's name.

Usage: sync_project_configs.py [--root DIR] [--check]
Exit codes: 0 in sync / written, 1 drift found by --check, 2 refused or invalid input.
Standard library only.
"""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile

DEFAULT_ROOT = Path(__file__).resolve().parents[1]
TARGET_DIRS = (".claude/rules", ".agents/rules", ".kiro/steering")
MARKER_TEMPLATE = ("<!-- Generated from rules/{name}.md by scripts/sync_project_configs.py."
                   " Edit the source and re-run the script. -->")
PLAIN_FORBIDDEN_START = tuple("[]{}*&!|>%@`#,?-:")

AGENT_MARKER = ("Generated from agents/{name}.md by scripts/sync_project_configs.py."
                " Edit the source and re-run the script.")
AGENT_DIRS = {".claude/agents": ".md", ".agents/agents": ".md",
              ".codex/agents": ".toml", ".kiro/agents": ".json"}
AGENT_NAME = re.compile(r"[a-z][a-z0-9]*(-[a-z0-9]+)*")
# Native tool IDs per neutral capability, in output order. Antigravity names
# follow the Claude-to-Antigravity mapping shipped in the agy 1.5.13 guide.
CAPABILITY_TOOLS = {
    "read": (("Read", "Grep", "Glob"), ("read_file",)),
    "web": (("WebFetch", "WebSearch"), ("search_web",)),
    "write": (("Edit", "Write"), ("edit_file", "write_file")),
    "shell": (("Bash",), ("run_command", "manage_task")),
}
# Optional per-client overrides. None = any non-empty string: model IDs, and
# Codex reasoning effort, which 0.173.0 parses as an open non-empty string
# (codex-rs/protocol/src/openai_models.rs, ReasoningEffort::Custom).
OVERRIDES = {
    "claude-model": None,
    "claude-effort": ("low", "medium", "high", "xhigh", "max"),
    "codex-model": None,
    "codex-effort": None,
    "kiro-model": None,
    "antigravity-model": ("flash", "pro"),
}
# Built-in agent names a project agent would shadow or be shadowed by.
BUILTIN_AGENTS = {
    "claude": ("explore", "plan", "general-purpose", "claude", "statusline-setup",
               "claude-code-guide", "web-fetch"),
    "codex": ("default", "worker", "explorer"),
    "antigravity": ("self", "browser", "research", "deepagent", "review-agent"),
}
DENY_WRITES = {"capability": "fs_write", "match": ["**"], "effect": "deny"}


class SyncError(Exception):
    """Input or destination state that must stop the run (exit 2)."""


def quote(value):
    return json.dumps(value, ensure_ascii=False)


def parse_scalar(raw):
    """Decode one YAML flow scalar: plain, 'single' or "double" quoted."""
    raw = raw.strip()
    if raw.startswith('"'):
        try:
            value = json.loads(raw)
        except ValueError:
            raise SyncError(f"bad double-quoted string: {raw}") from None
        if not isinstance(value, str):
            raise SyncError(f"bad double-quoted string: {raw}")
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            raise SyncError(f"invalid UTF-8 escape in string: {raw}") from None
        return value
    if raw.startswith("'"):
        inner = raw[1:-1]
        if len(raw) < 2 or not raw.endswith("'") or "'" in inner.replace("''", ""):
            raise SyncError(f"bad single-quoted string: {raw}")
        return inner.replace("''", "'")
    if raw.startswith(PLAIN_FORBIDDEN_START) or ": " in raw or " #" in raw:
        raise SyncError(f"plain scalar needs quotes: {raw}")
    return raw


def read_fields(front_lines, scalar_keys, list_keys):
    """Collect raw scalar values and decoded block-list items from the frontmatter."""
    fields, lists, current = {}, {}, None
    for line in front_lines:
        if line.startswith("  - ") and current in list_keys:
            lists[current].append(parse_scalar(line[4:]))
            continue
        key, sep, value = line.partition(":")
        if not sep or key not in scalar_keys + list_keys:
            raise SyncError(f"unexpected frontmatter line: {line!r}")
        if key in fields:
            raise SyncError(f"duplicate key: {key}")
        current, fields[key] = key, value.strip()
        if key in list_keys:
            if fields[key]:
                raise SyncError(f"{key} must be a block list ('  - \"value\"')")
            lists[key] = []
    return fields, lists


def split_frontmatter(text, kind):
    """Return (frontmatter lines, stripped body) or raise SyncError."""
    lines = text.split("\n")
    if lines[0] != "---" or "---" not in lines[1:]:
        raise SyncError("missing '---' frontmatter block")
    end = lines.index("---", 1)
    body = "\n".join(lines[end + 1:]).strip("\n")
    if not body:
        raise SyncError(f"{kind} body is empty")
    return lines[1:end], body + "\n"


def parse_rule(text):
    """Return (description, globs, body) or raise SyncError."""
    front, body = split_frontmatter(text, "rule")
    fields, lists = read_fields(front, ("description",), ("globs",))
    description = parse_scalar(fields.get("description", ""))
    if not description:
        raise SyncError("description is required")
    globs = lists.get("globs", [])
    if not globs or not all(globs):
        raise SyncError("at least one non-empty glob is required")
    if any("," in glob for glob in globs):
        raise SyncError("globs may not contain ',' (Antigravity globs is comma-separated)")
    return description, globs, body


def parse_agent(stem, text):
    """Return (name, description, capabilities, overrides, body) or raise SyncError."""
    front, body = split_frontmatter(text, "agent")
    fields, lists = read_fields(front, ("name", "description") + tuple(OVERRIDES),
                                ("capabilities",))
    values = {key: parse_scalar(value) for key, value in fields.items() if key != "capabilities"}
    name = values.get("name", "")
    if name != stem or not AGENT_NAME.fullmatch(name):
        raise SyncError(f"name must equal the file name and match {AGENT_NAME.pattern}")
    for client, names in BUILTIN_AGENTS.items():
        if name in names:
            raise SyncError(f"name {name!r} collides with a built-in {client} agent")
    if not values.get("description"):
        raise SyncError("description is required")
    capabilities = lists.get("capabilities", [])
    unknown = sorted(set(capabilities) - set(CAPABILITY_TOOLS))
    if unknown or len(set(capabilities)) != len(capabilities) or "read" not in capabilities:
        raise SyncError("capabilities must list 'read' plus any of web, write, shell, once each")
    overrides = {key: values[key] for key in OVERRIDES if key in values}
    for key, value in overrides.items():
        allowed = OVERRIDES[key]
        if not value or (allowed and value not in allowed):
            raise SyncError(f"{key} must be {' | '.join(allowed) if allowed else 'a model ID'}")
    ordered = [cap for cap in CAPABILITY_TOOLS if cap in capabilities]
    return name, values["description"], ordered, overrides, body


def render(name, description, globs, body):
    tail = "---\n\n" + MARKER_TEMPLATE.format(name=name) + "\n\n" + body
    claude = "---\npaths:\n" + "".join(f"  - {quote(g)}\n" for g in globs) + tail
    agents = ("---\ntrigger: glob\n"
              f"description: {quote(description)}\n"
              f"globs: {quote(', '.join(globs))}\n" + tail)
    pattern = quote(globs[0]) if len(globs) == 1 else "[" + ", ".join(map(quote, globs)) + "]"
    kiro = f"---\ninclusion: fileMatch\nfileMatchPattern: {pattern}\n" + tail
    return dict(zip(TARGET_DIRS, (claude, agents, kiro)))


def toml_basic(value):
    """TOML basic string; JSON escapes are valid TOML escapes, plus DEL."""
    return quote(value).replace("\x7f", "\\u007f")


def toml_multiline(value):
    """TOML multi-line basic string whose opening newline TOML trims."""
    escaped = value.replace("\\", "\\\\").replace('"""', '""\\"')
    escaped = "".join(ch if ch in "\n\t" or (ord(ch) >= 0x20 and ch != "\x7f")
                      else f"\\u{ord(ch):04X}" for ch in escaped)
    return '"""\n' + escaped + '"""'


def render_agent(name, description, capabilities, overrides, body):
    """Return {projection path: text} for one agent; omitted overrides inherit."""
    marker = AGENT_MARKER.format(name=name)
    claude_tools = [tool for cap in capabilities for tool in CAPABILITY_TOOLS[cap][0]]
    agy_tools = [tool for cap in capabilities for tool in CAPABILITY_TOOLS[cap][1]]
    head = [f"# {marker}", f"name: {quote(name)}", f"description: {quote(description)}"]

    claude_model = quote(overrides["claude-model"]) if "claude-model" in overrides else "inherit"
    claude = head + [f"tools: {', '.join(claude_tools)}", f"model: {claude_model}"]
    if "claude-effort" in overrides:
        claude.append(f"effort: {overrides['claude-effort']}")

    agy = head + [f"tools: {json.dumps(agy_tools)}"]
    if "antigravity-model" in overrides:
        agy.append(f"model: {quote(overrides['antigravity-model'])}")
    agy += ["subagent: true", "mainAgent: false"]

    codex = [f"# {marker}", f"name = {toml_basic(name)}",
             f"description = {toml_basic(description)}"]
    for source, key in (("codex-model", "model"), ("codex-effort", "model_reasoning_effort")):
        if source in overrides:
            codex.append(f"{key} = {toml_basic(overrides[source])}")
    codex.append(f"developer_instructions = {toml_multiline(body)}")

    kiro = {"name": name, "description": description,
            "prompt": f"<!-- {marker} -->\n\n" + body, "tools": capabilities}
    if "kiro-model" in overrides:
        kiro["model"] = overrides["kiro-model"]
    if "write" not in capabilities:
        kiro["permissions"] = {"rules": [DENY_WRITES]}

    def markdown(lines):
        return "---\n" + "\n".join(lines) + "\n---\n\n" + body

    texts = (markdown(claude), markdown(agy), "\n".join(codex) + "\n",
             json.dumps(kiro, indent=2, ensure_ascii=False) + "\n")
    return {f"{directory}/{name}{suffix}": text
            for (directory, suffix), text in zip(AGENT_DIRS.items(), texts)}


def agent_owned(path):
    """True when the file carries its own agent marker in the format's marker slot."""
    text = path.read_text(encoding="utf-8", errors="replace")
    return agent_text_owned(path.stem, path.suffix, text)


def agent_text_owned(stem, suffix, text):
    """agent_owned for text already read (the profile installer reads bytes once)."""
    marker = AGENT_MARKER.format(name=stem)
    if suffix == ".md":
        return text.startswith(f"---\n# {marker}\n")
    if suffix == ".toml":
        return text.startswith(f"# {marker}\n")
    try:
        data = json.loads(text)
    except ValueError:
        return False
    prompt = data.get("prompt") if isinstance(data, dict) else None
    return isinstance(prompt, str) and prompt.startswith(f"<!-- {marker} -->\n")


try:
    import tomllib
except ImportError:  # Python < 3.11: toml_root_name falls back to a line scan.
    tomllib = None

QUOTED = re.compile(r""""((?:[^"\\]|\\.)*)"|'([^']*)'""")
TOML_TRIPLE_END = {'"""': re.compile(r'\\.|"{3,5}'), "'''": re.compile(r"'{3,5}")}
TOML_ESCAPE = re.compile(r"\\(?:u[0-9a-fA-F]{4}|.)")
YAML_NAME_KEY = re.compile(r"""(?:name|"name"|'name')[ \t]*:(?=\s|$)""")
YAML_BLOCK = re.compile(r"[|>]([1-9]?[+-]?|[+-][1-9])\s*(?:#.*)?$")


class UnreadableName(Exception):
    """A foreign agent file spells `name` in a form this reader cannot settle."""


def decode_basic_string(body):
    """Decode JSON-compatible escapes in a double-quoted name."""
    if "\\" not in body:
        return body
    try:
        return json.loads('"' + body + '"')
    except ValueError:
        raise UnreadableName("unsupported escape in quoted name") from None


def quoted_string(match):
    return match.group(2) if match.group(1) is None else decode_basic_string(match.group(1))


def stripped(name):
    """Trimmed name, as Codex trims role names; None when empty or not a string."""
    return (name.strip() or None) if isinstance(name, str) else None


def toml_root_name(text):
    """Top-level `name` of a TOML agent file, trimmed; None if absent.

    With tomllib, a file it cannot parse has no name: Codex skips such files.
    """
    if tomllib is not None:
        try:
            return stripped(tomllib.loads(text).get("name"))
        except tomllib.TOMLDecodeError:
            return None
    return toml_scan_name(text)


def toml_triple_end(text, delimiter):
    """Return the start of the closing delimiter, after up to two content quotes."""
    for match in TOML_TRIPLE_END[delimiter].finditer(text):
        if match[0].startswith(delimiter):
            return match.end() - 3
    return None


def toml_scan_name(text):
    """Line scan for Python < 3.11: root keys before the first [table] header."""
    closing, depth = None, 0
    for line in text.split("\n"):
        line = line.strip()
        if closing:
            if toml_triple_end(line, closing) is not None:
                closing = None
            continue
        key, _, value = line.partition("=")
        value = value.strip()
        code = QUOTED.sub('""', line).split("#", 1)[0]
        if depth:
            depth += sum(map(code.count, "[{")) - sum(map(code.count, "]}"))
        elif line and not line.startswith("#"):
            if line.startswith("["):
                return None
            is_name = key.strip() in ("name", '"name"', "'name'")
            if value[:3] in TOML_TRIPLE_END:
                delim, rest = value[:3], value[3:]
                end = toml_triple_end(rest, delim)
                if end is None:
                    if is_name:
                        raise UnreadableName("multi-line TOML string")
                    closing = delim
                elif is_name:
                    body = rest[:end]
                    if delim == '"""':
                        body = TOML_ESCAPE.sub(lambda m: decode_basic_string(m[0]), body)
                    return stripped(body)
            elif value[:1] in "[{":
                depth = sum(map(code.count, "[{")) - sum(map(code.count, "]}"))
            elif is_name and QUOTED.match(value):
                return stripped(quoted_string(QUOTED.match(value)))
    return None


def frontmatter_lines(text):
    """Lines between the opening '---' and the closing '---'/'...', or None."""
    lines = [line.rstrip("\r") for line in text.split("\n")]
    if lines[0] != "---":
        return None
    for end, line in enumerate(lines[1:], 1):
        if line in ("---", "..."):
            return lines[1:end]
    return None


def indent_of(line):
    return len(line) - len(line.lstrip(" "))


def yaml_root_name(text):
    """Root-level `name` of a YAML frontmatter block, trimmed; None if absent.

    The root mapping sits at the indentation of the first content line, so a
    fully indented mapping works; deeper lines are nested keys or block text.
    """
    lines = frontmatter_lines(text)
    content = [i for i, line in enumerate(lines or [])
               if line.strip() and not line.lstrip().startswith("#")]
    if not content:
        return None
    root = indent_of(lines[content[0]])
    if lines[content[0]].lstrip()[:1] in "{[":
        if "name" in "\n".join(lines):
            raise UnreadableName("flow-style YAML mapping")
        return None
    names = []
    for i in content:
        match = YAML_NAME_KEY.match(lines[i][root:]) if indent_of(lines[i]) == root else None
        if match:
            following = []
            for line in lines[i + 1:]:
                if line.strip() and indent_of(line) <= root:
                    break
                following.append(line)
            names.append(yaml_name_value(lines[i][root + match.end():].strip(), following, root))
    if len(names) > 1:
        raise UnreadableName("duplicate name keys")
    return names[0] if names else None


def yaml_name_value(value, following, root):
    """Decode a root `name:` value given its more-indented follow-up lines.

    Plain, quoted and |/> block scalars are read. Tags, anchors, aliases,
    flow collections and multi-line flow scalars raise UnreadableName.
    """
    block = YAML_BLOCK.match(value)
    if block:
        content_indent = next((root + int(c) for c in block[1] if c.isdigit()), None)
        parts = []
        for line in following:
            if not line.strip():
                continue
            indent = indent_of(line)
            if content_indent is None:
                content_indent = indent
            if indent < content_indent:
                if line.lstrip().startswith("#"):
                    break
                raise UnreadableName("unexpected indentation in YAML block name")
            parts.append(line.strip())
        return stripped(" ".join(parts))
    continued = any(line.strip() and not line.lstrip().startswith("#") for line in following)
    if value[:1] in "!&*[{%@`" or continued:
        raise UnreadableName("YAML tag, anchor, alias, flow collection or multi-line value")
    if value[:1] == "'":
        match = re.match(r"'((?:[^']|'')*)'\s*(?:#.*)?$", value)
        if not match:
            raise UnreadableName("unterminated YAML string")
        return stripped(match.group(1).replace("''", "'"))
    if value[:1] == '"':
        match = re.match(r'"((?:[^"\\]|\\.)*)"\s*(?:#.*)?$', value)
        if not match:
            raise UnreadableName("unterminated YAML string")
        return stripped(quoted_string(QUOTED.match(value)))
    return stripped(re.split(r"\s#", value, maxsplit=1)[0])


def discovered_agent_files(root, target_dir, base=None):
    """Agent files the client itself scans in target_dir (or in base, a profile
    folder laid out like target_dir).

    Claude Code scans .claude/agents/ recursively for Markdown (docs); Codex
    0.173.0 walks .codex/agents/ for *.toml (codex-rs/agent-roles/src/
    discovery.rs); Antigravity documents <name>.md and <name>/agent.md; Kiro
    documents JSON and Markdown agents in .kiro/agents/ (subfolders are not
    documented, so they are not scanned).
    """
    base = root / target_dir if base is None else base
    if target_dir in (".claude/agents", ".codex/agents"):
        suffix = ".md" if target_dir == ".claude/agents" else ".toml"
        found = [Path(folder) / name for folder, _, names in os.walk(base)
                 for name in names if name.endswith(suffix)]
    elif target_dir == ".agents/agents":
        found = list(base.glob("*.md")) + list(base.glob("*/agent.md"))
    else:
        found = list(base.glob("*.json")) + list(base.glob("*.md"))
    return sorted(path for path in found if path.is_file())


def declared_agent_name(target_dir, path):
    """Root-level agent name the client reads from a foreign file.

    Returns None when the file declares no readable name and raises
    UnreadableName when it spells one in a form this reader cannot settle.
    """
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    if path.suffix == ".toml":
        return toml_root_name(text)
    if path.suffix == ".json":
        try:
            data = json.loads(text)
        except ValueError:
            return None
        if not isinstance(data, dict):
            return None
        return stripped(data.get("name")) or path.stem
    name = yaml_root_name(text)
    if name or target_dir == ".claude/agents":
        return name
    return path.parent.name if path.name == "agent.md" else path.stem


def is_owned(path):
    """True when the file carries its own generated marker right after the frontmatter."""
    lines = path.read_text(encoding="utf-8", errors="replace").split("\n")
    if lines[0] != "---" or "---" not in lines[1:]:
        return False
    after = [line for line in lines[lines.index("---", 1) + 1:] if line.strip()]
    return bool(after) and after[0] == MARKER_TEMPLATE.format(name=path.stem)


def list_md_files(directory, suffix=".md"):
    """List *suffix entries in directory without swallowing OS/permission errors."""
    try:
        entries = list(directory.iterdir())
    except OSError as exc:
        raise SyncError(f"cannot list directory {directory}: {exc}") from None
    return sorted(path for path in entries if path.name.endswith(suffix))


def projection_owned(path, root):
    """Ownership test for a projection path, chosen by its target directory."""
    if path.parent.relative_to(root).as_posix() in AGENT_DIRS:
        return agent_owned(path)
    return is_owned(path)


def read_sources(root):
    if not root.is_dir():
        raise SyncError(f"root is not a directory: {root}")
    rules = root / "rules"
    if not rules.is_dir():
        raise SyncError(f"source directory missing or not a directory: {rules}")
    expected, errors = {}, []
    for source in list_md_files(rules):
        rel = source.relative_to(root).as_posix()
        try:
            parsed = parse_rule(source.read_text(encoding="utf-8"))
        except (SyncError, OSError, UnicodeDecodeError) as exc:
            errors.append(f"{rel}: {exc}")
            continue
        for target_dir, text in render(source.stem, *parsed).items():
            expected[f"{target_dir}/{source.name}"] = text
    agents = root / "agents"
    if agents.exists() or agents.is_symlink():
        if not agents.is_dir():
            errors.append(f"source directory is not a directory: {agents}")
        else:
            for source in list_md_files(agents):
                rel = source.relative_to(root).as_posix()
                try:
                    parsed = parse_agent(source.stem, source.read_text(encoding="utf-8"))
                except (SyncError, OSError, UnicodeDecodeError) as exc:
                    errors.append(f"{rel}: {exc}")
                    continue
                expected.update(render_agent(*parsed))
    if errors:
        raise SyncError("\n".join(errors))
    return expected


def check_target_dirs(root):
    """Every existing component of each projection dir must be a real directory."""
    errors = []
    for target_dir in TARGET_DIRS + tuple(AGENT_DIRS):
        path = root
        for part in Path(target_dir).parts:
            path = path / part
            if path.is_symlink():
                errors.append(f"{path.relative_to(root).as_posix()}: refusing symlink")
                break
            if path.exists() and not path.is_dir():
                errors.append(f"{path.relative_to(root).as_posix()}: not a directory")
                break
    if errors:
        raise SyncError("\n".join(sorted(set(errors))))


def owned_files(root):
    found = set()
    targets = [(directory, ".md") for directory in TARGET_DIRS] + list(AGENT_DIRS.items())
    for target_dir, suffix in targets:
        directory = root / target_dir
        if not directory.exists():
            continue
        for path in list_md_files(directory, suffix):
            if path.is_file() and not path.is_symlink() and projection_owned(path, root):
                found.add(path.relative_to(root).as_posix())
    return found


def agent_name_collisions(root, expected):
    """Foreign agent files that declare the name of an agent this script generates."""
    names = {Path(rel).stem for rel in expected if Path(rel).parent.as_posix() in AGENT_DIRS}
    errors = []
    for target_dir in AGENT_DIRS:
        for path in discovered_agent_files(root, target_dir):
            rel = path.relative_to(root).as_posix()
            if rel in expected:
                continue
            try:
                declared = declared_agent_name(target_dir, path)
            except UnreadableName as exc:
                errors.append(f"{rel}: cannot read the agent name ({exc}); write `name` as a"
                              " single-line plain or quoted string, or move the file")
                continue
            if declared in names:
                errors.append(f"{rel}: declares agent '{declared}', which agents/{declared}.md"
                              " generates; rename or move it")
    return errors


def plan(root):
    """Validate sources and destinations; return (expected, stale) or raise SyncError."""
    expected = read_sources(root)
    check_target_dirs(root)
    errors = []
    for rel in sorted(expected):
        path = root / rel
        if path.is_symlink():
            errors.append(f"{rel}: refusing symlink")
        elif path.exists() and not path.is_file():
            errors.append(f"{rel}: not a regular file")
        elif path.exists() and not projection_owned(path, root):
            source = (f"agents/{path.stem}.md" if path.parent.relative_to(root).as_posix()
                      in AGENT_DIRS else f"rules/{path.name}")
            errors.append(f"{rel}: manual file collides with {source}; move it away")
    errors += agent_name_collisions(root, expected)
    if errors:
        raise SyncError("\n".join(errors))
    return expected, sorted(owned_files(root) - set(expected))


def drift(root, expected, stale):
    problems = []
    for rel, text in sorted(expected.items()):
        path = root / rel
        if not path.exists():
            problems.append(f"missing: {rel}")
        elif path.read_text(encoding="utf-8", errors="replace") != text:
            problems.append(f"modified: {rel}")
    return problems + [f"orphan: {rel}" for rel in stale]


def write_atomic(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


def sync(root, expected, stale):
    for rel, text in sorted(expected.items()):
        path = root / rel
        if not path.exists() or path.read_text(encoding="utf-8", errors="replace") != text:
            write_atomic(path, text)
            print(f"wrote: {rel}")
    for rel in stale:
        (root / rel).unlink()
        print(f"removed: {rel}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--check", action="store_true",
                        help="report drift without writing; exit 1 when out of sync")
    args = parser.parse_args(argv)
    root = args.root.absolute()
    try:
        expected, stale = plan(root)
        if args.check:
            problems = drift(root, expected, stale)
            print("\n".join(problems) if problems else "project rule and agent projections are in sync")
            return 1 if problems else 0
        sync(root, expected, stale)
    except (SyncError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
