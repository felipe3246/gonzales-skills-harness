#!/usr/bin/env python3
"""Install, update or remove the gonzales-harness hooks for each client.

Profile scope (default, --home DIR):
    1. publish hooks/lib + hooks/scripts to <home>/.local/share/gonzales-harness/hooks
       (or --scripts-dir), before any registration points at them;
    2. merge managed entries into each client's native hook file:
         claude       <home>/.claude/settings.json          ("hooks" groups)
         codex        <home>/.codex/hooks.json              ("hooks" groups)
         kiro         <home>/.kiro/hooks/gonzales-harness-profile.json (dedicated v1 file)
         antigravity  <home>/.gemini/config/hooks.json      (named keys gonzales-harness-*)
    3. record the registered hooks in <scripts-dir>/installed.json, which the
       project copy of guard_git_policy uses to avoid running twice.
Project scope (--project ROOT): registers this repository's project hooks in
.claude/settings.json, .codex/hooks.json, .kiro/hooks/gonzales-harness-project.json
and .agents/hooks.json, pointing at ROOT/hooks/scripts (nothing is published).

Managed entries are recognized only through schema fields: the handler
"command" path (claude, codex), the hook key prefix (antigravity) or the
dedicated file name (kiro). Third-party hooks are kept untouched.

Safety: every target is read and validated before anything is written; the
run refuses (exit 2, no change) on malformed JSON, duplicate keys, symlinked
targets or parent folders, hard links, non-regular files, and on a target that
changed between reading and publishing. Writes are atomic (temp file in the
same folder + os.replace); unchanged files keep their mtime. --dry-run only
prints the managed changes. Standard library only, Python 3.9+.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import stat
import sys
import tempfile

SOURCE = Path(__file__).resolve().parent
sys.path.insert(0, str(SOURCE / "lib"))
import hook_io  # noqa: E402

CLIENTS = hook_io.CLIENTS
DEFAULT_SCRIPTS_DIR = hook_io.DEFAULT_SCRIPTS_DIR
MATCHERS = hook_io.MATCHERS
PROFILE_FILES = hook_io.PROFILE_FILES
MANIFEST = "installed.json"

# name, event, tool kind (None = not a tool event), scopes, clients, timeout (s)
HOOKS = (
    ("guard_git_policy", "PreToolUse", "shell", ("profile", "project"), CLIENTS, 30),
    ("guard_canonical_sources", "PreToolUse", "write", ("project",), CLIENTS, 30),
    ("validate_diagram_output", "PostToolUse", "write", ("profile",), CLIENTS, 120),
    ("precompact_snapshot", "PreCompact", None, ("profile",), ("claude",), 30),
    ("check_scratch_cleanup", "Stop", None, ("profile",), CLIENTS, 30),
)
PROJECT_FILES = {
    "claude": ".claude/settings.json",
    "codex": ".codex/hooks.json",
    "kiro": ".kiro/hooks/gonzales-harness-project.json",
    "antigravity": ".agents/hooks.json",
}

# Test seam: called with the target path right before it is published.
BEFORE_PUBLISH = None


class Refusal(Exception):
    """A destination is unsafe or ambiguous; nothing must be written."""


# ---------------------------------------------------------------- entries

def hook_specs(client, scope):
    return [h for h in HOOKS if scope in h[3] and client in h[4]]


def hook_event(name):
    return next(h[1] for h in HOOKS if h[0] == name)


def project_root_expr(client):
    if client == "claude":
        return '"$CLAUDE_PROJECT_DIR"', "$CLAUDE_PROJECT_DIR"
    return '"$(git rev-parse --show-toplevel 2>/dev/null)"', "$(git rev-parse --show-toplevel)"


def command_for(client, scope, name, scripts_dir, config_path):
    """The command registered for one hook (a launcher, see hook_io.launcher)."""
    event = hook_event(name)
    if scope == "profile":
        return hook_io.profile_command(scripts_dir, name, client, event, config_path)
    root, _legacy = project_root_expr(client)
    extra = " --defer-to-profile" if name == "guard_git_policy" else ""
    prefix = "" if client == "claude" else f"r={root}; "
    base = root if client == "claude" else '"$r"'
    script = f'{base[:-1]}/hooks/scripts/{name}.py"'
    config = f'{base[:-1]}/{PROJECT_FILES[client]}"'
    return prefix + hook_io.launcher(
        client, event, name, script, config, f"hooks/scripts/{name}.py",
        "restore the hooks/ folder of this checkout, or remove the entry with "
        "hooks/install_hooks.py --project . --uninstall", PROJECT_FILES[client], extra)


def legacy_command(client, scope, name, scripts_dir):
    """The command line generated up to de880b3, owned for upgrade and uninstall."""
    if scope == "profile":
        return hook_io.legacy_profile_command(scripts_dir, name, client)
    _root, legacy = project_root_expr(client)
    extra = " --defer-to-profile" if name == "guard_git_policy" else ""
    return f'python3 -B "{legacy}/hooks/scripts/{name}.py" --client {client}{extra}'


def entries(client, scope, scripts_dir, config_path=None):
    """Desired managed entries: (name, event, matcher or None, command, timeout)."""
    result = []
    for name, event, kind, _scopes, _clients, timeout in hook_specs(client, scope):
        matcher = MATCHERS[client][kind] if kind else None
        command = command_for(client, scope, name, scripts_dir, config_path)
        result.append((name, event, matcher, command, timeout))
    return result


def signatures(client, scope, scripts_dir, config_path):
    """(event, matcher, command) of every entry this installer generates here,
    plus the command lines earlier versions generated (upgrade and uninstall)."""
    owned = set()
    for name, event, matcher, command, _t in entries(client, scope, scripts_dir, config_path):
        owned.add((event, matcher, command))
        owned.add((event, matcher, legacy_command(client, scope, name, scripts_dir)))
    return owned


def is_managed_handler(handler, event, matcher, owned):
    """Owned only with the generated type, event, matcher and exact command."""
    return (isinstance(handler, dict) and handler.get("type") == "command"
            and (event, matcher, handler.get("command")) in owned)


# ---------------------------------------------------------------- merges

def without_managed(event, groups, owned):
    """Drop managed handlers; groups emptied by that removal disappear."""
    if not isinstance(groups, list) or not all(isinstance(g, dict) for g in groups):
        raise Refusal(f'"hooks.{event}" is not a list of objects')
    kept = []
    for group in groups:
        handlers = group.get("hooks", [])
        if not isinstance(handlers, list):
            raise Refusal(f'"hooks.{event}[].hooks" is not a list')
        matcher = group.get("matcher")
        remaining = [h for h in handlers if not is_managed_handler(h, event, matcher, owned)]
        if len(remaining) == len(handlers):
            kept.append(group)
        elif remaining:
            kept.append(dict(group, hooks=remaining))
    return kept


def merge_grouped(doc, wanted, client, scope, scripts_dir, config_path):
    """Claude settings.json / Codex hooks.json: {"hooks": {Event: [group]}}."""
    doc = copy.deepcopy(doc)
    hooks = doc.get("hooks", {})
    if not isinstance(hooks, dict):
        raise Refusal('"hooks" is not an object')
    merged = {}
    owned = signatures(client, scope, scripts_dir, config_path)
    for event, groups in hooks.items():
        kept = without_managed(event, groups, owned)
        if kept or not groups:
            merged[event] = kept
    for _name, event, matcher, command, timeout in wanted:
        group = {} if matcher is None else {"matcher": matcher}
        group["hooks"] = [{"type": "command", "command": command, "timeout": timeout}]
        merged.setdefault(event, []).append(group)
    if merged or "hooks" in doc and not hooks:
        doc["hooks"] = merged
    else:
        doc.pop("hooks", None)
    return doc


def block_handlers(block):
    """Handlers of an Antigravity hook block (tool groups or plain handler lists),
    or None when the block does not have that shape."""
    if not isinstance(block, dict):
        return None
    handlers = []
    for event, items in block.items():
        if event == "enabled":
            continue
        if not isinstance(items, list):
            return None
        for item in items:
            inner = item.get("hooks") if isinstance(item, dict) and "hooks" in item else [item]
            if not isinstance(inner, list):
                return None
            handlers.extend(inner)
    return handlers


def antigravity_owned_block(key, block, commands):
    """A known managed key must hold only handlers this installer generated."""
    handlers = block_handlers(block)
    if not handlers or not all(isinstance(h, dict) and h.get("type") == "command"
                               and h.get("command") in commands for h in handlers):
        raise Refusal(f'"{key}" exists but was not generated by this installer')


def merge_antigravity(doc, wanted, known):
    """Antigravity hooks.json: named hooks. Ours are the known gonzales-harness-* keys;
    other keys, including unknown keys with the same prefix, are kept."""
    for key, commands in known.items():
        if key in doc:
            antigravity_owned_block(key, doc[key], commands)
    merged = {k: v for k, v in doc.items() if k not in known}
    for name, event, matcher, command, timeout in wanted:
        key = hook_io.hook_key(name)
        handler = {"type": "command", "command": command, "timeout": timeout}
        block = {}
        old = doc.get(key)
        if isinstance(old, dict) and old.get("enabled") is False:
            block["enabled"] = False
        block[event] = [handler] if matcher is None else [{"matcher": matcher, "hooks": [handler]}]
        merged[key] = block
    return merged


def kiro_document(doc, wanted, known_names):
    """Dedicated Kiro v1 file, or None when nothing is wanted (file removed).

    The existing file must be ours: version v1 and only hook names this installer
    generates; anything else is a collision and is refused."""
    if doc is not None:
        hooks = doc.get("hooks")
        if doc.get("version") != "v1" or not isinstance(hooks, list) or not all(
                isinstance(h, dict) and h.get("name") in known_names for h in hooks):
            raise Refusal("not a gonzales-harness Kiro hook file")
    if not wanted:
        return None
    disabled = {h.get("name") for h in (doc or {}).get("hooks", []) if h.get("enabled") is False}
    hooks = []
    for name, event, matcher, command, timeout in wanted:
        entry = {"name": hook_io.hook_key(name), "trigger": event}
        if matcher is not None:
            entry["matcher"] = matcher
        entry["action"] = {"type": "command", "command": command}
        entry["timeout"] = timeout
        if entry["name"] in disabled:
            entry["enabled"] = False
        hooks.append(entry)
    return {"version": "v1", "hooks": hooks}


def apply_claude_attribution(doc, notes):
    doc = copy.deepcopy(doc)
    attribution = doc.setdefault("attribution", {})
    if not isinstance(attribution, dict):
        raise Refusal('"attribution" is not an object')
    for key in ("commit", "pr"):
        if key not in attribution:
            attribution[key] = ""
        elif attribution[key] != "":
            notes.append(f"kept existing attribution.{key}")
    return doc


# ---------------------------------------------------------------- targets

class Target(object):
    def __init__(self, path, display, old, old_stat, new, mode, summary):
        self.path = path
        self.display = display
        self.old = old
        self.old_stat = old_stat
        self.new = new
        self.mode = mode
        self.summary = summary
        self.made_dirs = []      # (path, st_dev, st_ino) of folders this run created
        self.applied = False     # the new content (or removal) was published
        self.published = None    # fingerprint of the published file

    @property
    def action(self):
        if self.new is None:
            return "unchanged" if self.old is None else "remove"
        if self.old is None:
            return "create"
        return "unchanged" if self.old == self.new else "update"


def fingerprint(st):
    return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_mode, st.st_nlink)


def check_ancestors(path):
    """Refuse a symlink or non-directory in any existing component above path."""
    for parent in reversed(path.parents):
        if os.path.islink(parent):
            raise Refusal(f"{parent} is a symlink")
        if os.path.lexists(parent) and not parent.is_dir():
            raise Refusal(f"{parent} is not a directory")


def read_target(path):
    """Return (bytes or None, stat or None), refusing unsafe destinations."""
    check_ancestors(path)
    if not os.path.lexists(path):
        return None, None
    st = os.lstat(path)
    if stat.S_ISLNK(st.st_mode):
        raise Refusal(f"{path} is a symlink")
    if not stat.S_ISREG(st.st_mode):
        raise Refusal(f"{path} is not a regular file")
    if st.st_nlink > 1:
        raise Refusal(f"{path} has {st.st_nlink} hard links")
    with open(path, "rb") as handle:
        return handle.read(), st


def load_json(data, path):
    if data is None:
        return None

    def no_duplicates(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise Refusal(f"{path}: duplicate key {key!r}")
            result[key] = value
        return result

    try:
        doc = json.loads(data.decode("utf-8"), object_pairs_hook=no_duplicates)
    except (UnicodeDecodeError, ValueError) as exc:
        raise Refusal(f"{path}: malformed JSON ({exc})") from None
    if not isinstance(doc, dict):
        raise Refusal(f"{path}: top level is not an object")
    return doc


def dump_json(doc):
    return (json.dumps(doc, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def json_target(path, display, transform, summary):
    old, st = read_target(path)
    doc = load_json(old, path)
    new_doc = transform(doc)
    if new_doc is None:
        new = None
    elif doc is not None and new_doc == doc:
        new = old
    else:
        new = dump_json(new_doc)
    mode = stat.S_IMODE(st.st_mode) if st else 0o644
    return Target(path, display, old, st, new, mode, summary)


def config_target(client, scope, base, scripts_dir, install, attribution, display):
    rel = (PROFILE_FILES if scope == "profile" else PROJECT_FILES)[client]
    path = base / rel
    wanted = entries(client, scope, scripts_dir, path) if install else []
    notes = []

    generated = entries(client, scope, scripts_dir, path)
    known = {}
    for name, _event, _matcher, command, _timeout in generated:
        known.setdefault(hook_io.hook_key(name), set()).update(
            {command, legacy_command(client, scope, name, scripts_dir)})

    def transform(doc):
        if client == "kiro":
            return kiro_document(doc, wanted, set(known))
        current = doc if doc is not None else {}
        if client == "antigravity":
            merged = merge_antigravity(current, wanted, known)
        else:
            merged = merge_grouped(current, wanted, client, scope, scripts_dir, path)
            if client == "claude" and attribution and install:
                merged = apply_claude_attribution(merged, notes)
        if doc is None and not merged:
            return None
        return merged

    summary = f"{len(wanted)} managed hook(s)" if install else "managed hooks removed"
    target = json_target(path, display(path), transform, summary)
    if notes:
        target.summary += "; " + ", ".join(notes)
    return target


def script_sources():
    files = [("lib/hook_io.py", SOURCE / "lib/hook_io.py", 0o644)]
    for script in sorted((SOURCE / "scripts").glob("*.py")):
        files.append((f"scripts/{script.name}", script, 0o755))
    return files


def script_targets(scripts_dir, keep, display):
    targets = []
    for rel, source, mode in script_sources():
        path = scripts_dir / rel
        old, st = read_target(path)
        new = source.read_bytes() if keep else None
        if old is None and new is None:
            continue
        targets.append(Target(path, display(path), old, st, new, mode, "hook script"))
    return targets


def manifest_target(scripts_dir, clients, install, display):
    path = scripts_dir / MANIFEST

    def transform(doc):
        registered = dict((doc or {}).get("clients", {}))
        for client in clients:
            if install:
                registered[client] = [h[0] for h in hook_specs(client, "profile")]
            else:
                registered.pop(client, None)
        return {"clients": registered} if registered else None

    return json_target(path, display(path), transform, "registered clients")


# ---------------------------------------------------------------- publish

def make_dirs(target):
    """Create missing parent folders one at a time, recording only those this run made."""
    for folder in reversed(target.path.parents):
        if os.path.lexists(folder):
            continue
        try:
            os.mkdir(folder, 0o755)
        except FileExistsError:
            continue  # created meanwhile by another process: not ours
        st = os.lstat(folder)
        target.made_dirs.append((folder, st.st_dev, st.st_ino))
    check_ancestors(target.path)


def write_temp(path, data, mode):
    """Write data to a synced temp file next to path; return its name."""
    check_ancestors(path)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp, mode)
    except BaseException:
        os.unlink(tmp)
        raise
    return tmp


def verify_unchanged(target):
    current, st = read_target(target.path)
    if current != target.old or (st and fingerprint(st) != fingerprint(target.old_stat)):
        raise Refusal(f"{target.display} changed while the installer was running")


def publish(target):
    """Publish one target; unchanged targets are revalidated too.

    The temp file is complete and synced before the last check."""
    if target.action == "unchanged":
        if BEFORE_PUBLISH is not None:
            BEFORE_PUBLISH(target.path)
        verify_unchanged(target)
        return False
    make_dirs(target)
    tmp = write_temp(target.path, target.new, target.mode) if target.new is not None else None
    try:
        if BEFORE_PUBLISH is not None:
            BEFORE_PUBLISH(target.path)
        verify_unchanged(target)
        if tmp is None:
            os.unlink(target.path)
        else:
            os.replace(tmp, target.path)
            tmp = None
            target.published = fingerprint(os.lstat(target.path))
        target.applied = True
    finally:
        if tmp is not None and os.path.lexists(tmp):
            os.unlink(tmp)
    return True


def restore_content(target):
    """Undo one published target unless someone changed it after us."""
    current, st = read_target(target.path)
    if target.new is None:
        if current is not None:
            return [f"{target.display}: recreated after removal; left as is"]
    elif current != target.new or st is None or fingerprint(st) != target.published:
        return [f"{target.display}: changed after publish; left as is"]
    if target.old is None:
        os.unlink(target.path)
    else:
        os.replace(write_temp(target.path, target.old, stat.S_IMODE(target.old_stat.st_mode)),
                   target.path)
    return []


def remove_made_dirs(target):
    """Remove empty folders this run created, deepest first, if still the same folder."""
    problems = []
    for folder, dev, ino in reversed(target.made_dirs):
        try:
            st = os.lstat(folder)
        except FileNotFoundError:
            continue
        if (st.st_dev, st.st_ino) != (dev, ino) or not stat.S_ISDIR(st.st_mode):
            problems.append(f"{folder}: replaced by another process; left as is")
            continue
        try:
            os.rmdir(folder)
        except OSError:
            pass  # not empty: it now holds files that are not ours
    return problems


def restore(target):
    """Roll back one target; returns the problems found (never raises)."""
    problems = []
    if target.applied:
        try:
            problems += restore_content(target)
        except (Refusal, OSError) as exc:
            problems.append(f"{target.display}: {exc}")
    return problems + remove_made_dirs(target)


def remove_empty_dirs(scripts_dir):
    for path in (scripts_dir / "scripts", scripts_dir / "lib", scripts_dir):
        try:
            path.rmdir()
        except OSError:
            pass


# ---------------------------------------------------------------- main

def build_plan(opts):
    install = not opts.uninstall
    if opts.project:
        base = opts.project
        display = lambda p: os.path.relpath(p, base)  # noqa: E731
        configs = [config_target(c, "project", base, None, install, False, display)
                   for c in opts.clients]
        return configs
    home = opts.home
    scripts_dir = opts.scripts_dir

    def display(path):
        text = str(path)
        return "~" + text[len(str(home)):] if text.startswith(str(home) + os.sep) else text

    configs = [config_target(c, "profile", home, scripts_dir, install,
                             opts.empty_claude_attribution, display) for c in opts.clients]
    manifest = manifest_target(scripts_dir, opts.clients, install, display)
    keep_scripts = install or manifest.new is not None
    scripts = script_targets(scripts_dir, keep_scripts, display)
    if install:
        return scripts + configs + [manifest]
    return [manifest] + configs + scripts


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--client", action="append", required=True, choices=CLIENTS + ("all",))
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--home", type=Path, help="profile root (default: $HOME)")
    scope.add_argument("--project", type=Path, help="register project hooks in this repository")
    parser.add_argument("--scripts-dir", type=Path,
                        help="where hook scripts are published (default: <home>/" +
                             str(DEFAULT_SCRIPTS_DIR) + ")")
    parser.add_argument("--dry-run", action="store_true", help="print managed changes only")
    parser.add_argument("--uninstall", action="store_true", help="remove managed entries")
    parser.add_argument("--empty-claude-attribution", action="store_true",
                        help='set Claude Code attribution.commit/pr to "" unless already set')
    opts = parser.parse_args(argv)
    clients = []
    for client in opts.client:
        for name in (CLIENTS if client == "all" else (client,)):
            if name not in clients:
                clients.append(name)
    opts.clients = clients
    if opts.project:
        if opts.scripts_dir:
            parser.error("--scripts-dir applies to profile scope only")
        opts.project = Path(os.path.abspath(opts.project))
    else:
        opts.home = Path(os.path.abspath(opts.home or Path.home()))
        opts.scripts_dir = Path(os.path.abspath(opts.scripts_dir or opts.home / DEFAULT_SCRIPTS_DIR))
    return opts


def main(argv=None):
    opts = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        plan = build_plan(opts)
    except Refusal as exc:
        print(f"refused: {exc}; nothing was changed", file=sys.stderr)
        return 2
    prefix = "would " if opts.dry_run else ""
    for target in plan:
        verb = target.action if target.action == "unchanged" else prefix + target.action
        print(f"{target.display}: {verb} ({target.summary})")
    if opts.dry_run:
        return 0
    try:
        publish_all(plan)
    except Refusal as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    if opts.uninstall and not opts.project:
        remove_empty_dirs(opts.scripts_dir)
    return 0


def publish_all(plan):
    """Publish in plan order. On a failure, restore every target this run touched
    (newest first, each independently), keeping later edits by others."""
    touched = []
    try:
        for target in plan:
            touched.append(target)
            publish(target)
    except (Refusal, OSError) as exc:
        problems = []
        for target in reversed(touched):
            problems += restore(target)
        state = ("could not restore " + "; ".join(problems)) if problems else "earlier changes rolled back"
        raise Refusal(f"{exc} ({state})") from None


if __name__ == "__main__":
    sys.exit(main())
