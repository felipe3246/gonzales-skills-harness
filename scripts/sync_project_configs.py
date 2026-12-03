#!/usr/bin/env python3
"""Project rules/*.md into each client's native project-rule format.

Source of truth: rules/<name>.md with this exact frontmatter shape:

    ---
    description: One line saying when the rule applies.
    globs:
      - "path/glob/**"
    ---

Projections (generated, never edit by hand):
    .claude/rules/<name>.md   Claude Code  paths: [list]
    .agents/rules/<name>.md   Antigravity  trigger: glob + globs: "a, b" (comma-separated string)
    .kiro/steering/<name>.md  Kiro         inclusion: fileMatch + fileMatchPattern
                                           (plain string for one glob, inline array for several)

Only files carrying the generated marker are ever overwritten or removed.
Usage: sync_project_configs.py [--root DIR] [--check]
Exit codes: 0 in sync / written, 1 drift found by --check, 2 invalid source rule.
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
MARKER_PREFIX = "<!-- Generated from rules/"
MARKER_TEMPLATE = (MARKER_PREFIX + "{name}.md by scripts/sync_project_configs.py."
                   " Edit the source and re-run the script. -->")


class RuleError(ValueError):
    pass


def quote(value):
    return json.dumps(value, ensure_ascii=False)


def parse_rule(text):
    """Return (description, globs, body) or raise RuleError."""
    lines = text.split("\n")
    if lines[0] != "---" or "---" not in lines[1:]:
        raise RuleError("missing '---' frontmatter block")
    end = lines.index("---", 1)
    description, globs, current = None, [], None
    for line in lines[1:end]:
        if line.startswith("  - ") and current == "globs":
            globs.append(line[4:].strip().strip('"'))
            continue
        key, sep, value = line.partition(":")
        if not sep or key not in ("description", "globs"):
            raise RuleError(f"unexpected frontmatter line: {line!r}")
        current = key
        if key == "description":
            description = value.strip().strip('"')
        elif value.strip():
            raise RuleError("globs must be a block list ('  - \"glob\"')")
    if not description:
        raise RuleError("description is required")
    if not globs or not all(globs):
        raise RuleError("at least one non-empty glob is required")
    if any("," in glob for glob in globs):
        raise RuleError("globs may not contain ',' (Antigravity globs is comma-separated)")
    body = "\n".join(lines[end + 1:]).strip("\n")
    if not body:
        raise RuleError("rule body is empty")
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


def expected_files(root):
    expected, errors = {}, []
    for source in sorted((root / "rules").glob("*.md")):
        rel = source.relative_to(root).as_posix()
        try:
            parsed = parse_rule(source.read_text(encoding="utf-8"))
        except (RuleError, UnicodeDecodeError) as exc:
            errors.append(f"{rel}: {exc}")
            continue
        for target_dir, text in render(source.stem, *parsed).items():
            expected[f"{target_dir}/{source.name}"] = text
    return expected, errors


def generated_files(root):
    found = set()
    for target_dir in TARGET_DIRS:
        for path in sorted((root / target_dir).glob("*.md")):
            if path.is_file() and not path.is_symlink() and MARKER_PREFIX in path.read_text(
                    encoding="utf-8", errors="replace"):
                found.add(path.relative_to(root).as_posix())
    return found


def drift(root, expected):
    problems = []
    for rel, text in sorted(expected.items()):
        path = root / rel
        if not path.is_file():
            problems.append(f"missing: {rel}")
        elif path.read_text(encoding="utf-8", errors="replace") != text:
            problems.append(f"modified: {rel}")
    problems += [f"orphan: {rel}" for rel in sorted(generated_files(root) - set(expected))]
    return problems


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


def sync(root, expected):
    for rel, text in sorted(expected.items()):
        path = root / rel
        if path.is_symlink() or not path.is_file() or path.read_text(encoding="utf-8") != text:
            if path.is_symlink():
                path.unlink()
            write_atomic(path, text)
            print(f"wrote: {rel}")
    for rel in sorted(generated_files(root) - set(expected)):
        (root / rel).unlink()
        print(f"removed: {rel}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--check", action="store_true",
                        help="report drift without writing; exit 1 when out of sync")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    expected, errors = expected_files(root)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 2
    if args.check:
        problems = drift(root, expected)
        print("\n".join(problems) if problems else "project rule projections are in sync")
        return 1 if problems else 0
    sync(root, expected)
    return 0


if __name__ == "__main__":
    sys.exit(main())
