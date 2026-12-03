#!/usr/bin/env python3
"""Project rules/*.md into each client's native project-rule format.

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

A projection is owned by this script only when the first non-empty line
after its frontmatter is the exact generated marker for its own name.
Owned files are rewritten atomically or removed when stale; anything else
(manual files, symlinks, symlinked folders) makes the run fail untouched.

Usage: sync_project_configs.py [--root DIR] [--check]
Exit codes: 0 in sync / written, 1 drift found by --check, 2 refused or invalid input.
Standard library only.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

DEFAULT_ROOT = Path(__file__).resolve().parents[1]
TARGET_DIRS = (".claude/rules", ".agents/rules", ".kiro/steering")
MARKER_TEMPLATE = ("<!-- Generated from rules/{name}.md by scripts/sync_project_configs.py."
                   " Edit the source and re-run the script. -->")
PLAIN_FORBIDDEN_START = tuple("[]{}*&!|>%@`#,?-:")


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


def read_fields(front_lines):
    """Collect raw top-level values and decoded glob items from the frontmatter."""
    fields, globs, current = {}, [], None
    for line in front_lines:
        if line.startswith("  - ") and current == "globs":
            globs.append(parse_scalar(line[4:]))
            continue
        key, sep, value = line.partition(":")
        if not sep or key not in ("description", "globs"):
            raise SyncError(f"unexpected frontmatter line: {line!r}")
        if key in fields:
            raise SyncError(f"duplicate key: {key}")
        current, fields[key] = key, value.strip()
    return fields, globs


def parse_rule(text):
    """Return (description, globs, body) or raise SyncError."""
    lines = text.split("\n")
    if lines[0] != "---" or "---" not in lines[1:]:
        raise SyncError("missing '---' frontmatter block")
    end = lines.index("---", 1)
    fields, globs = read_fields(lines[1:end])
    if fields.get("globs"):
        raise SyncError("globs must be a block list ('  - \"glob\"')")
    description = parse_scalar(fields.get("description", ""))
    if not description:
        raise SyncError("description is required")
    if not globs or not all(globs):
        raise SyncError("at least one non-empty glob is required")
    if any("," in glob for glob in globs):
        raise SyncError("globs may not contain ',' (Antigravity globs is comma-separated)")
    body = "\n".join(lines[end + 1:]).strip("\n")
    if not body:
        raise SyncError("rule body is empty")
    return description, globs, body + "\n"


def render(name, description, globs, body):
    tail = "---\n\n" + MARKER_TEMPLATE.format(name=name) + "\n\n" + body
    claude = "---\npaths:\n" + "".join(f"  - {quote(g)}\n" for g in globs) + tail
    agents = ("---\ntrigger: glob\n"
              f"description: {quote(description)}\n"
              f"globs: {quote(', '.join(globs))}\n" + tail)
    pattern = quote(globs[0]) if len(globs) == 1 else "[" + ", ".join(map(quote, globs)) + "]"
    kiro = f"---\ninclusion: fileMatch\nfileMatchPattern: {pattern}\n" + tail
    return dict(zip(TARGET_DIRS, (claude, agents, kiro)))


def is_owned(path):
    """True when the file carries its own generated marker right after the frontmatter."""
    lines = path.read_text(encoding="utf-8", errors="replace").split("\n")
    if lines[0] != "---" or "---" not in lines[1:]:
        return False
    after = [line for line in lines[lines.index("---", 1) + 1:] if line.strip()]
    return bool(after) and after[0] == MARKER_TEMPLATE.format(name=path.stem)


def list_md_files(directory):
    """List *.md entries in directory without swallowing OS/permission errors."""
    try:
        entries = list(directory.iterdir())
    except OSError as exc:
        raise SyncError(f"cannot list directory {directory}: {exc}") from None
    return sorted(path for path in entries if path.name.endswith(".md"))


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
    if errors:
        raise SyncError("\n".join(errors))
    return expected


def check_target_dirs(root):
    """Every existing component of each projection dir must be a real directory."""
    errors = []
    for target_dir in TARGET_DIRS:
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
    for target_dir in TARGET_DIRS:
        directory = root / target_dir
        if not directory.exists():
            continue
        for path in list_md_files(directory):
            if path.is_file() and not path.is_symlink() and is_owned(path):
                found.add(path.relative_to(root).as_posix())
    return found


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
        elif path.exists() and not is_owned(path):
            errors.append(f"{rel}: manual file collides with rules/{path.name}; move it away")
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
            print("\n".join(problems) if problems else "project rule projections are in sync")
            return 1 if problems else 0
        sync(root, expected, stale)
    except (SyncError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
