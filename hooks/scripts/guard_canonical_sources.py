#!/usr/bin/env python3
"""PreToolUse guard (project scope only): keep edits on the canonical sources.

Denies write/edit tools that target generated rule projections
(.claude/rules/, .agents/rules/, .kiro/steering/), the generated
subagent trees (.claude/agents/, .codex/agents/, .kiro/agents/,
.agents/agents/) or anything under the skill symlink trees
(.claude/skills/, .agents/skills/, .kiro/skills/). Paths are
compared lexically, without resolving symlinks, so an edit through
.claude/skills/<name>/ is caught even though it lands in skills/<name>/.
The guard denies a call it cannot read or decide, including a write call
with no readable path. Edits with
readable paths outside those trees are allowed, including edits in skills/,
rules/ and agents/. Shell commands are not inspected (documented limitation).

Usage: guard_canonical_sources.py --client claude|codex|kiro|antigravity [--root DIR]
"""
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
import hook_io  # noqa: E402

DEFAULT_ROOT = Path(__file__).resolve().parents[2]
GENERATED = {
    ".claude/rules": "rules/",
    ".agents/rules": "rules/",
    ".kiro/steering": "rules/",
    ".claude/skills": "skills/",
    ".agents/skills": "skills/",
    ".kiro/skills": "skills/",
    ".claude/agents": "agents/",
    ".codex/agents": "agents/",
    ".kiro/agents": "agents/",
    ".agents/agents": "agents/",
}


def protected(path, roots):
    for root in roots:
        try:
            rel = Path(os.path.relpath(path, root))
        except ValueError:
            continue
        if rel.parts and rel.parts[0] == "..":
            continue
        for prefix, source in GENERATED.items():
            if rel.parts[:2] == tuple(prefix.split("/")) and len(rel.parts) > 2:
                return rel.as_posix(), prefix, source
    return None


def handle(event, args):
    if event.kind != "write":
        return hook_io.noop(event)
    paths = event.file_paths if event.input_ok else []
    if not paths:
        return hook_io.guard_failure(event.client, "guard_canonical_sources",
                                     "the write call has no readable path")
    root = os.path.abspath(args.root or DEFAULT_ROOT)
    roots = sorted({root, os.path.realpath(root)})
    blocked = [hit for hit in (protected(p, roots) for p in paths) if hit]
    if not blocked:
        return hook_io.noop(event)
    details = "; ".join(f"{rel} (edit {source} instead)" for rel, _prefix, source in blocked)
    return hook_io.pre_tool_decision(event, "deny", (
        "Direct edits to generated projections and skill symlink trees are not allowed: "
        f"{details}. Rule projections are regenerated with "
        "`python3 scripts/sync_project_configs.py`."))


if __name__ == "__main__":
    sys.exit(hook_io.run(handle, "PreToolUse", __doc__.splitlines()[0], [
        (("--root",), {"help": "repository root (default: two folders above this script)"}),
    ], fail_closed=True))
