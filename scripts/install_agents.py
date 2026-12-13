#!/usr/bin/env python3
"""Install the canonical subagents (agents/*.md) into each client's user scope.

    claude       <home>/.claude/agents/<name>.md
    codex        <home>/.codex/agents/<name>.toml
    kiro         <home>/.kiro/agents/<name>.json
    antigravity  <home>/.gemini/config/agents/<name>.md

The files are the same native projections scripts/sync_project_configs.py
writes into this repository (rendered from agents/, not copied from the
checkout). A profile file is managed only when it carries its own generated
marker; managed files whose agent left agents/ are removed. Anything else is
kept: a foreign file at a generated path, or a foreign file that declares a
generated agent's name, blocks the whole selected plan (exit 2, nothing
written). setup.sh calls this installer separately for each client.

Safety is shared with hooks/install_hooks.py: every target is read and
validated first (symlinked targets or parent folders, hard links and
non-regular files are refused, and so is a change in a folder that is not
writable and searchable, in --dry-run too), writes are atomic, a target that
changed between reading and publishing or a SIGINT/SIGTERM/SIGHUP stops the
run, removes its temp file and attempts to roll back its changes. Unchanged
files keep their mtime. New files respect the process umask, and SIGHUP stays
ignored when inherited that way. A third-party file without the marker is never read
strictly, so its hard links or permissions do not block the run. --dry-run only prints the
per-file decision. Standard library only, Python 3.9+.

Usage: install_agents.py --client claude|codex|kiro|antigravity|all [--home DIR] [--dry-run]
"""
import argparse
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "hooks"))
import install_hooks  # noqa: E402
import sync_project_configs as projections  # noqa: E402

CLIENTS = ("claude", "codex", "kiro", "antigravity")
# client -> (projection folder in this repository, profile folder under <home>)
PROFILE_DIRS = {
    "claude": (".claude/agents", ".claude/agents"),
    "codex": (".codex/agents", ".codex/agents"),
    "kiro": (".kiro/agents", ".kiro/agents"),
    "antigravity": (".agents/agents", ".gemini/config/agents"),
}
Refusal = install_hooks.Refusal


def rendered_agents(root):
    """{client: {file name: text}} rendered from root/agents/*.md."""
    agents = root / "agents"
    result = {client: {} for client in CLIENTS}
    errors = []
    for source in projections.list_md_files(agents):
        try:
            parsed = projections.parse_agent(source.stem, source.read_text(encoding="utf-8"))
        except (projections.SyncError, OSError, UnicodeDecodeError) as exc:
            errors.append(f"agents/{source.name}: {exc}")
            continue
        for rel, text in projections.render_agent(*parsed).items():
            folder, name = rel.rsplit("/", 1)
            for client, (project_dir, _profile) in PROFILE_DIRS.items():
                if folder == project_dir:
                    result[client][name] = text
    if errors:
        raise Refusal("; ".join(errors))
    return result


def foreign_name_collisions(client, base, wanted):
    """Foreign files the client loads from base that declare a generated agent's name."""
    kind = PROFILE_DIRS[client][0]
    names = {Path(name).stem for name in wanted}
    problems = []
    for path in projections.discovered_agent_files(base.parent, kind, base=base):
        if path.parent == base and path.name in wanted:
            continue
        try:
            declared = projections.declared_agent_name(kind, path)
        except projections.UnreadableName as exc:
            problems.append(f"{path}: cannot read the agent name ({exc})")
            continue
        if declared in names:
            problems.append(f"{path} declares agent '{declared}', which setup installs;"
                            " rename or move it")
    return problems


def owned_by_marker(path, data):
    text = data.decode("utf-8", errors="replace")
    return projections.agent_text_owned(path.stem, path.suffix, text)


def marked_orphan(path):
    """True when a file not generated now carries its own generated marker.

    Read leniently first: a third-party file (hard-linked, say) is never ours,
    so it must not fail the run. Only a marked file goes through read_target,
    which refuses an ambiguous managed file (hard link, changed type)."""
    try:
        with open(path, "rb") as handle:
            data = handle.read()
    except OSError:
        return False
    if not owned_by_marker(path, data):
        return False
    install_hooks.read_target(path)
    return True


def client_plan(client, home, wanted, display):
    """Targets for one client: generated agents plus removals of stale managed ones."""
    base = home / PROFILE_DIRS[client][1]
    targets = []
    for name, text in sorted(wanted.items()):
        path = base / name
        old, st = install_hooks.read_target(path)
        if old is not None and not owned_by_marker(path, old):
            raise Refusal(f"{display(path)} exists and was not installed by setup; move it away")
        targets.append(install_hooks.Target(path, display(path), old, st, text.encode("utf-8"),
                                            0o644, "subagent"))
    # read_target above already refused a symlinked or non-directory base.
    if base.is_dir():
        suffix = projections.AGENT_DIRS[PROFILE_DIRS[client][0]]
        for path in projections.list_md_files(base, suffix):
            if path.name in wanted or not path.is_file() or path.is_symlink():
                continue
            if marked_orphan(path):
                old, st = install_hooks.read_target(path)
                targets.append(install_hooks.Target(path, display(path), old, st, None,
                                                    0o644, "stale subagent"))
        problems = foreign_name_collisions(client, base, wanted)
        if problems:
            raise Refusal("; ".join(problems))
    for target in targets:
        install_hooks.check_writable(target)
    return targets


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--client", action="append", required=True, choices=CLIENTS + ("all",))
    parser.add_argument("--home", type=Path, help="profile root (default: $HOME)")
    parser.add_argument("--dry-run", action="store_true", help="print the per-file decision only")
    opts = parser.parse_args(argv)
    clients = []
    for client in opts.client:
        for name in (CLIENTS if client == "all" else (client,)):
            if name not in clients:
                clients.append(name)
    opts.clients = clients
    opts.home = Path(os.path.abspath(opts.home or Path.home()))
    return opts


def main(argv=None, root=ROOT):
    opts = parse_args(sys.argv[1:] if argv is None else argv)
    home = opts.home

    def display(path):
        text = str(path)
        return "~" + text[len(str(home)):] if text.startswith(str(home) + os.sep) else text

    try:
        wanted = rendered_agents(root)
        plan = [t for client in opts.clients
                for t in client_plan(client, home, wanted[client], display)]
    except (Refusal, projections.SyncError, OSError) as exc:
        print(f"refused: {exc}; nothing was changed", file=sys.stderr)
        return 2
    prefix = "would " if opts.dry_run else ""
    for target in plan:
        verb = target.action if target.action == "unchanged" else prefix + target.action
        print(f"{target.display}: {verb} ({target.summary})")
    if opts.dry_run:
        return 0
    try:
        install_hooks.publish_all(plan)
    except install_hooks.Interrupted as exc:
        print(f"interrupted by signal {exc.signum} ({exc.state})", file=sys.stderr)
        return 128 + exc.signum
    except Refusal as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
