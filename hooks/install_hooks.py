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
    3. record the registered clients in <scripts-dir>/installed.json so the
       shared scripts can be removed when the last client is uninstalled.
Project scope (--project ROOT): registers this repository's project hooks in
.claude/settings.json, .codex/hooks.json, .kiro/hooks/gonzales-harness-project.json
and .agents/hooks.json, pointing at ROOT/hooks/scripts (nothing is published).
With --use-profile-git-guard (opt-in, for a project whose every user has the
profile install), the project leaves the active Git guard to the profile.
An explicitly disabled Kiro or Antigravity project guard stays disabled.
The run refuses before writing unless
$HOME's profile registers that client's git guard, enabled, as generated here,
with readable scripts. A later --project run without the flag restores it.

Managed entries match the generated handler, event and matcher (claude,
codex), a known key and its handler (antigravity), or a recognized hook
in the dedicated file (kiro). Third-party hooks are kept untouched.

By default, a planning refusal stops the whole run (exit 2, no change).
Checks cover malformed JSON, duplicate keys, symlinked targets or parent
folders, hard links, non-regular files and missing write or search access
for changes (checked in --dry-run too). A change detected between reading
and publishing triggers best-effort rollback. A hook
script that differs from hooks/ is replaced only when installed.json records
an earlier install in that scripts folder; a byte-identical copy is adopted.
Writes are atomic (temp file in the same folder + os.replace); unchanged
files keep their mtime. New files respect the process umask. An inherited
ignored SIGHUP stays ignored. SIGINT, SIGTERM and handled SIGHUP remove
this run's temp file and attempt to roll back changes (exit 128 + signal).
After the last client is successfully uninstalled, remove the hooks' files
in the current temporary folder if the profile uses the account home from
the user database and the default scripts directory.
A retry can finish this cleanup even after installed.json is gone.
--dry-run previews the managed changes and temporary-file cleanup.
--per-client plans each client's file independently (setup.sh uses it).
A refused client is reported as "refused [client]: ..." and skipped.
Installation publishes shared scripts once, then accepted client files,
then updates installed.json. A failed retry can retain a prior registration.
Standard library only, Python 3.9+.
"""
import argparse
import contextlib
import copy
import json
import os
from pathlib import Path
import pwd
import signal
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

# Test seams: BEFORE_PUBLISH(path) right before a target is published;
# AT_MUTATION(kind, path) right after each mkdir, mkstemp, replace or unlink
# and before its bookkeeping (the window booked() protects).
BEFORE_PUBLISH = None
AT_MUTATION = None


class Refusal(Exception):
    """A destination is unsafe or ambiguous; nothing must be written."""


class Interrupted(BaseException):
    """A termination signal arrived while publishing (raised by the handler)."""

    def __init__(self, signum, state=""):
        super().__init__(signum, state)
        self.signum = signum
        self.state = state


SIGNALS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)


@contextlib.contextmanager
def signals_as(handler):
    """Temporarily handle publishing signals, respecting nohup's ignored SIGHUP."""
    previous = {}
    try:
        for sig in SIGNALS:
            if sig == signal.SIGHUP and signal.getsignal(sig) == signal.SIG_IGN:
                continue
            previous[sig] = signal.signal(sig, handler)
        yield
    finally:
        for sig, old in previous.items():
            signal.signal(sig, old)


_deferring = False
_pending = None


def raise_interrupted(signum, _frame):
    """Raise at once, or record the signal while a mutation is being booked."""
    global _pending
    if _deferring:
        _pending = signum
        return
    raise Interrupted(signum)


@contextlib.contextmanager
def booked():
    """One file system mutation and the bookkeeping that lets rollback undo it.

    A signal that arrives inside is raised when the block ends, so a mutation is
    never left untracked. Only the mutation and its bookkeeping run inside;
    waits (BEFORE_PUBLISH, writing the temp file) stay interruptible."""
    global _deferring, _pending
    outer = _deferring
    _deferring = True
    try:
        yield
    finally:
        _deferring = outer
        if not outer and _pending is not None:
            signum, _pending = _pending, None
            raise Interrupted(signum)


def mutated(kind, path):
    if AT_MUTATION is not None:
        AT_MUTATION(kind, path)


# ---------------------------------------------------------------- entries

def hook_specs(client, scope):
    return [h for h in HOOKS if scope in h[3] and client in h[4]]


def hook_event(name):
    return next(h[1] for h in HOOKS if h[0] == name)


def project_root_expr(client):
    if client == "claude":
        return '"$CLAUDE_PROJECT_DIR"', "$CLAUDE_PROJECT_DIR"
    return '"$(git rev-parse --show-toplevel 2>/dev/null)"', "$(git rev-parse --show-toplevel)"


def command_for(client, scope, name, scripts_dir, config_path, fail_closed=True):
    """The command registered for one hook (a launcher, see hook_io.launcher).

    fail_closed=False gives the line generated at e944e1c (see legacy_commands).
    """
    event = hook_event(name)
    if scope == "profile":
        return hook_io.profile_command(scripts_dir, name, client, event, config_path, fail_closed=fail_closed)
    root, _legacy = project_root_expr(client)
    extra = " --defer-to-profile" if name == "guard_git_policy" else ""
    prefix = "" if client == "claude" else f"r={root}; "
    base = root if client == "claude" else '"$r"'
    script = f'{base[:-1]}/hooks/scripts/{name}.py"'
    config = f'{base[:-1]}/{PROJECT_FILES[client]}"'
    return prefix + hook_io.launcher(
        client, event, name, script, config,
        "restore the hooks/ folder of this checkout, or remove the entry with "
        "hooks/install_hooks.py --project . --uninstall", PROJECT_FILES[client], extra,
        fail_closed=fail_closed)


def legacy_commands(client, scope, name, scripts_dir, config_path):
    """Commands from de880b3 and e944e1c, owned for upgrade and uninstall."""
    if scope == "profile":
        simple = hook_io.legacy_profile_command(scripts_dir, name, client)
    else:
        _root, legacy = project_root_expr(client)
        extra = " --defer-to-profile" if name == "guard_git_policy" else ""
        simple = f'python3 -B "{legacy}/hooks/scripts/{name}.py" --client {client}{extra}'
    return {simple, command_for(client, scope, name, scripts_dir, config_path, fail_closed=False)}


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
        owned.update((event, matcher, old)
                     for old in legacy_commands(client, scope, name, scripts_dir, config_path))
    return owned


def is_managed_handler(handler, event, matcher, owned):
    """Owned only with the generated type, event, matcher and exact command.
    A command that is present but not a string is malformed (refused)."""
    if not isinstance(handler, dict) or handler.get("type") != "command":
        return False
    command = handler.get("command")
    if not isinstance(command, str):
        raise Refusal(f"a command handler under {event} has a non-string command")
    return (event, matcher, command) in owned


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
        if matcher is not None and not isinstance(matcher, str):
            raise Refusal(f'a "hooks.{event}" group has a matcher that is not a string')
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
        handler = {"type": "command", "command": command, "timeout": timeout}
        if client == "claude" and event == "PreToolUse":
            handler["onFailure"] = "block"
        group["hooks"] = [handler]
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
                               and isinstance(h.get("command"), str)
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
                isinstance(h, dict) and isinstance(h.get("name"), str)
                and h.get("name") in known_names for h in hooks):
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


def disabled_keys(client, doc):
    """Managed hook keys the user set to "enabled": false (Kiro and Antigravity)."""
    if not isinstance(doc, dict):
        return set()
    if client == "kiro":
        hooks = doc.get("hooks") if isinstance(doc.get("hooks"), list) else []
        return {h["name"] for h in hooks if isinstance(h, dict) and isinstance(h.get("name"), str)
                and h.get("enabled") is False}
    if client == "antigravity":
        return {key for key, block in doc.items()
                if isinstance(block, dict) and block.get("enabled") is False}
    return set()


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
    def __init__(self, path, display, old, old_stat, new, create_mode, summary):
        self.path = path
        self.display = display
        self.old = old
        self.old_stat = old_stat
        self.new = new
        self.create_mode = create_mode
        self.summary = summary
        self.made_dirs = []      # (path, st_dev, st_ino) of folders this run created
        self.applied = False     # the new content (or removal) was published
        self.published = None    # fingerprint of the published file
        self.temp = None         # temp file of this run that still has to go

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
    try:
        new_doc = transform(doc)
    except Refusal as exc:
        raise Refusal(f"{display}: {exc}") from None
    if new_doc is None:
        new = None
    elif doc is not None and new_doc == doc:
        new = old
    else:
        new = dump_json(new_doc)
    return Target(path, display, old, st, new, 0o644, summary)


def config_target(client, scope, base, scripts_dir, install, attribution, display, skip=()):
    rel = (PROFILE_FILES if scope == "profile" else PROJECT_FILES)[client]
    path = base / rel
    wanted = [e for e in entries(client, scope, scripts_dir, path) if e[0] not in skip] \
        if install else []
    notes = []

    generated = entries(client, scope, scripts_dir, path)
    known = {}
    for name, _event, _matcher, command, _timeout in generated:
        known.setdefault(hook_io.hook_key(name), set()).update(
            {command} | legacy_commands(client, scope, name, scripts_dir, path))

    def transform(doc):
        # A skipped hook the user disabled ("enabled": false, Kiro and Antigravity)
        # stays as an inert entry, so the next portable run keeps it disabled.
        disabled = disabled_keys(client, doc)
        kept = [e for e in generated if e[0] not in skip or hook_io.hook_key(e[0]) in disabled] \
            if install else []
        if client == "kiro":
            return kiro_document(doc, kept, set(known))
        current = doc if doc is not None else {}
        if client == "antigravity":
            merged = merge_antigravity(current, kept, known)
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


def profile_guard_problem(client):
    """Why $HOME's profile git guard cannot replace the project copy, or None.

    Recognized only as the profile installer generates it at the default
    scripts folder: same event, matcher and exact launcher, not disabled, in
    the file the client reads (CLAUDE_CONFIG_DIR and CODEX_HOME must point at
    it when set), with the script and lib/hook_io.py readable. In Claude Code
    the handler must also set onFailure to "block"."""
    home = Path(os.path.abspath(Path.home()))
    scripts_dir = home / DEFAULT_SCRIPTS_DIR
    path = home / PROFILE_FILES[client]
    for variable, folder in (("CLAUDE_CONFIG_DIR", ".claude"), ("CODEX_HOME", ".codex")):
        configured = os.environ.get(variable)
        if PROFILE_FILES[client].startswith(folder + "/") and configured and \
                Path(os.path.abspath(Path(configured).expanduser())) != home / folder:
            return f"{variable} points away from {home / folder}, so {path} is not read"
    try:
        doc = load_json(read_target(path)[0], path)
    except (Refusal, OSError) as exc:
        return str(exc)
    if doc is None:
        return f"{path} does not exist"
    (_name, event, matcher, command, _timeout), = [
        e for e in entries(client, "profile", scripts_dir, path) if e[0] == "guard_git_policy"]
    owned = {(event, matcher, command)}
    key = hook_io.hook_key("guard_git_policy")
    if client == "kiro":
        hooks = doc.get("hooks")
        if doc.get("version") != "v1" or not isinstance(hooks, list):
            return f'{path} must declare version "v1" and a list of hooks'
        found = any(isinstance(h, dict) and h.get("name") == key and h.get("enabled") is not False
                    and h.get("trigger") == event and h.get("matcher") == matcher
                    and is_managed_handler(h.get("action"), event, matcher, owned) for h in hooks)
    elif client == "antigravity":
        block = doc.get(key)
        groups = block.get(event) if isinstance(block, dict) and block.get("enabled") is not False \
            else None
        found = isinstance(groups, list) and any(
            isinstance(g, dict) and g.get("matcher") == matcher and isinstance(g.get("hooks"), list)
            and any(is_managed_handler(h, event, matcher, owned) for h in g["hooks"]) for g in groups)
    else:
        if client == "claude" and doc.get("disableAllHooks") is True:
            return f"{path} sets disableAllHooks"
        hooks = doc.get("hooks") if isinstance(doc.get("hooks"), dict) else {}
        groups = hooks.get(event)
        found = isinstance(groups, list) and any(
            isinstance(g, dict) and g.get("matcher") == matcher and isinstance(g.get("hooks"), list)
            and any(is_managed_handler(h, event, matcher, owned)
                    and (client != "claude" or h.get("onFailure") == "block")
                    for h in g["hooks"]) for g in groups)
    if not found:
        return f"{path} does not register the profile git guard as hooks/install_hooks.py generates it"
    for needed in (scripts_dir / "scripts/guard_git_policy.py", scripts_dir / "lib/hook_io.py"):
        try:
            with open(needed, "rb") as handle:
                handle.read(1)
        except OSError as exc:
            return f"{needed} is not readable ({exc.strerror})"
    return None


def script_sources():
    files = [("lib/hook_io.py", SOURCE / "lib/hook_io.py", 0o644)]
    for script in sorted((SOURCE / "scripts").glob("*.py")):
        files.append((f"scripts/{script.name}", script, 0o755))
    return files


def script_targets(scripts_dir, keep, display, owned):
    """Publish (keep) or remove the hook scripts.

    owned: installed.json in scripts_dir has the exact shape this installer
    writes (checked by check_manifest), the evidence of an earlier install. Without it, a file that differs from hooks/ is someone else's:
    install refuses, uninstall leaves it in place. A byte-identical copy is
    adopted (or removed on uninstall) either way."""
    targets = []
    for rel, source, mode in script_sources():
        path = scripts_dir / rel
        old, st = read_target(path)
        wanted = source.read_bytes()
        if old is not None and old != wanted and not owned:
            if keep:
                raise Refusal(f"{display(path)} differs from hooks/{rel} and no {MANIFEST} records"
                              " an install in that folder; move it away or pass --scripts-dir")
            continue
        new = wanted if keep else None
        if old is None and new is None:
            continue
        targets.append(Target(path, display(path), old, st, new, mode, "hook script"))
    return targets


def check_manifest(doc):
    """Accept only what every version of this installer wrote:
    {"clients": {client: [its profile hook names]}} with at least one client."""
    expected = {c: [h[0] for h in hook_specs(c, "profile")] for c in CLIENTS}
    clients = doc.get("clients") if set(doc) == {"clients"} else None
    if not isinstance(clients, dict) or not clients or any(
            client not in expected or expected[client] != names for client, names in clients.items()):
        raise Refusal("not a manifest written by this installer; move it away")


def manifest_target(scripts_dir, clients, install, display):
    path = scripts_dir / MANIFEST

    def transform(doc):
        if doc is not None:
            check_manifest(doc)
        registered = dict((doc or {}).get("clients", {}))
        for client in clients:
            if install:
                registered[client] = [h[0] for h in hook_specs(client, "profile")]
            else:
                registered.pop(client, None)
        return {"clients": registered} if registered else None

    return json_target(path, display(path), transform, "registered clients")


# ---------------------------------------------------------------- publish

def check_writable(target):
    """Refuse a change whose folder (or nearest existing ancestor) the user cannot
    write and search, or whose existing ancestors cannot be traversed."""
    if target.action == "unchanged":
        return
    folder = target.path.parent
    while not os.path.lexists(folder):
        folder = folder.parent
    if not os.access(folder, os.W_OK | os.X_OK):
        raise Refusal(f"{folder} is not writable and searchable; cannot {target.action}"
                      f" {target.display}")
    for parent in folder.parents:
        if not os.access(parent, os.X_OK):
            raise Refusal(f"{parent} cannot be traversed; cannot {target.action} {target.display}")


def make_dirs(target):
    """Create missing parent folders one at a time, recording only those this run made."""
    for folder in reversed(target.path.parents):
        if os.path.lexists(folder):
            continue
        with booked():
            try:
                os.mkdir(folder, 0o755)
            except FileExistsError:
                continue  # created meanwhile by another process: not ours
            mutated("mkdir", folder)
            st = os.lstat(folder)
            target.made_dirs.append((folder, st.st_dev, st.st_ino))
    check_ancestors(target.path)


def write_temp(path, data, mode, target=None):
    """Write data to a synced temp file next to path; return its name.

    With a target, the name is booked on target.temp as soon as the file
    exists, and publish() removes it."""
    check_ancestors(path)
    with booked():
        fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
        mutated("mkstemp", tmp)
        if target is not None:
            target.temp = tmp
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


def publish(target, creation_mask):
    """Publish one target; unchanged targets are revalidated too.

    The temp file is complete and synced before the last check."""
    if target.action == "unchanged":
        if BEFORE_PUBLISH is not None:
            BEFORE_PUBLISH(target.path)
        verify_unchanged(target)
        return False
    make_dirs(target)
    try:
        if target.new is not None:
            if target.old_stat is None:
                mode = target.create_mode & ~creation_mask
            else:
                mode = stat.S_IMODE(target.old_stat.st_mode)
            write_temp(target.path, target.new, mode, target)
        if BEFORE_PUBLISH is not None:
            BEFORE_PUBLISH(target.path)
        verify_unchanged(target)
        with booked():
            if target.temp is None:
                os.unlink(target.path)
                mutated("unlink", target.path)
                target.applied = True
            else:
                os.replace(target.temp, target.path)
                mutated("replace", target.path)
                target.temp = None
                target.applied = True
                target.published = fingerprint(os.lstat(target.path))
    finally:
        with booked():
            if target.temp is not None and os.path.lexists(target.temp):
                os.unlink(target.temp)
            target.temp = None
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


def _temp_remove_error(path, reason):
    print(f"could not remove {path}: {reason}; left in place", file=sys.stderr)


def _keep_temp_file(path, fd, dry_run):
    """Classify a matching name and remove it when the plan calls for it."""
    try:
        st = os.stat(path.name, dir_fd=fd, follow_symlinks=False)
    except FileNotFoundError:
        return False
    except OSError as exc:
        if dry_run:
            print(f"cannot check {path}: {exc.strerror}; would be left in place", file=sys.stderr)
        else:
            _temp_remove_error(path, exc.strerror)
        return True
    if not hook_io.owned_regular_file(st):
        return True
    if not dry_run:
        try:
            os.unlink(path.name, dir_fd=fd)
        except FileNotFoundError:
            pass
        except OSError as exc:
            _temp_remove_error(path, exc.strerror)
    return False


def _remove_temp_dir(folder, parent_fd, fd):
    try:
        current = os.stat(folder.name, dir_fd=parent_fd, follow_symlinks=False)
        opened = os.fstat(fd)
        if (current.st_dev, current.st_ino) != (opened.st_dev, opened.st_ino):
            _temp_remove_error(folder, "directory changed")
            return
        os.rmdir(folder.name, dir_fd=parent_fd)
    except FileNotFoundError:
        pass
    except OSError as exc:
        _temp_remove_error(folder, exc.strerror)


def _clean_temp_snapshots(folder, parent_fd, dry_run):
    try:
        return [f"{folder.name}/{name}" for name in
                _clean_temp_dir(folder, parent_fd, dry_run, snapshots=True)]
    except FileNotFoundError:
        return []
    except (hook_io.UnsafePath, OSError):
        return [folder.name]


def _clean_temp_dir(folder, parent_fd, dry_run, snapshots=False):
    kept = []
    with hook_io.open_private_dir(folder.name, dir_fd=parent_fd) as fd:
        for name in hook_io.directory_names(fd):
            path = folder / name
            if not snapshots and name == hook_io.SNAPSHOT_DIR:
                kept.extend(_clean_temp_snapshots(path, fd, dry_run))
                continue
            kind = hook_io.snapshot_file(name) if snapshots else hook_io.scratch_file(name)[0]
            if not kind or _keep_temp_file(path, fd, dry_run):
                kept.append(name)
        if not kept and not dry_run:
            _remove_temp_dir(folder, parent_fd, fd)
    return kept


def cleanup_hook_temp(base, *, dry_run=False):
    """Clean up the hooks' files under the specified temporary base."""
    if not base or not os.path.isabs(base):
        raise ValueError("hook temporary base must be an absolute path")
    folder = hook_io.private_path(base)
    # The temp base only needs to be searchable. The private folders are listed.
    flags = getattr(os, "O_SEARCH", getattr(os, "O_PATH", os.O_RDONLY))
    try:
        parent_fd = os.open(folder.parent, flags | os.O_DIRECTORY)
        try:
            kept = _clean_temp_dir(folder, parent_fd, dry_run)
        finally:
            os.close(parent_fd)
    except FileNotFoundError:
        return
    except (hook_io.UnsafePath, OSError) as exc:
        reason = exc.strerror if isinstance(exc, OSError) else str(exc)
        line = f"{folder}: unchanged ({reason}; left as is)"
    else:
        # Both runs report the plan. Removal errors are reported on stderr.
        prefix = "would " if dry_run else ""
        if kept:
            shown = ", ".join(name if name.isprintable() else ascii(name) for name in sorted(kept)[:20])
            noun = "entry" if len(kept) == 1 else "entries"
            line = (f"{folder}: {prefix}update (hook temporary files removed; "
                    f"kept {len(kept)} other {noun}: {shown})")
        else:
            line = f"{folder}: {prefix}remove (hook temporary files)"
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    print(line.encode(encoding, "backslashreplace").decode(encoding))


# ---------------------------------------------------------------- main

class Plan(object):
    """Ordered targets. In --per-client mode, configs hold one target per client
    and errors the clients refused while planning; otherwise configs is empty
    and every target is in steps."""

    def __init__(self, steps, configs=None, errors=None, finish=None):
        self.steps = steps            # published first (all or nothing)
        self.configs = configs or {}  # client -> target, published one by one
        self.errors = errors or {}    # client -> reason
        self.finish = finish          # callable(done clients) -> trailing targets

    def preview(self):
        """Targets in publish order, as a run where every planned client succeeds."""
        tail = self.finish(list(self.configs)) if self.finish else []
        return self.steps + list(self.configs.values()) + tail


def checked(targets):
    for target in targets:
        check_writable(target)
    return targets


def build_plan(opts):
    install = not opts.uninstall
    if opts.project:
        base = opts.project
        display = lambda p: os.path.relpath(p, base)  # noqa: E731

        skip = ()
        if opts.use_profile_git_guard:
            problems = [f"{c}: {problem}" for c in opts.clients
                        for problem in [profile_guard_problem(c)] if problem]
            if problems:
                raise Refusal("the profile git guard cannot replace the project copy ("
                              + "; ".join(problems) + "); check the profile installation"
                              " (hooks/install_hooks.py --client <client>) and enable its Git guard")
            skip = ("guard_git_policy",)

        def project_config(client):
            return checked([config_target(client, "project", base, None, install, False,
                                          display, skip)])[0]
        return plan_configs(opts, project_config, lambda done: [])
    home = opts.home
    scripts_dir = opts.scripts_dir

    def display(path):
        text = str(path)
        return "~" + text[len(str(home)):] if text.startswith(str(home) + os.sep) else text

    def profile_config(client):
        return checked([config_target(client, "profile", home, scripts_dir, install,
                                      opts.empty_claude_attribution, display)])[0]

    def manifest_for(clients):
        return manifest_target(scripts_dir, clients, install, display)

    planned = manifest_for(opts.clients)
    owned = planned.old is not None

    def scripts_for(manifest):
        keep = install or manifest.new is not None
        return checked(script_targets(scripts_dir, keep, display, owned))

    if not opts.per_client:
        configs = [profile_config(c) for c in opts.clients]
        manifest = checked([planned])[0]
        scripts = scripts_for(manifest)
        return Plan(scripts + configs + [manifest] if install else [manifest] + configs + scripts)
    if install:
        # Shared scripts first: a refusal here concerns every client.
        scripts = scripts_for(planned)
        return plan_configs(opts, profile_config, lambda done: checked([manifest_for(done)]),
                            scripts)

    def uninstall_tail(done):
        manifest = checked([manifest_for(done)])[0]
        return [manifest] + scripts_for(manifest)
    return plan_configs(opts, profile_config, uninstall_tail)


def plan_configs(opts, make, finish, steps=()):
    if not opts.per_client:
        return Plan(list(steps) + [make(c) for c in opts.clients])
    configs, errors = {}, {}
    for client in opts.clients:
        try:
            configs[client] = make(client)
        except (Refusal, OSError) as exc:
            errors[client] = str(exc)
    return Plan(list(steps), configs, errors, finish)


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
    parser.add_argument("--use-profile-git-guard", action="store_true",
                        help="with --project: leave the git guard to the profile install"
                             " (opt-in; every user of the project needs the profile hooks)")
    parser.add_argument("--per-client", action="store_true",
                        help="plan and publish each client independently (used by setup.sh)")
    parser.add_argument("--empty-claude-attribution", action="store_true",
                        help='set Claude Code attribution.commit/pr to "" unless already set')
    opts = parser.parse_args(argv)
    clients = []
    for client in opts.client:
        for name in (CLIENTS if client == "all" else (client,)):
            if name not in clients:
                clients.append(name)
    opts.clients = clients
    if opts.use_profile_git_guard and (not opts.project or opts.uninstall):
        parser.error("--use-profile-git-guard needs --project and cannot be combined with --uninstall")
    if opts.project:
        if opts.scripts_dir:
            parser.error("--scripts-dir applies to profile scope only")
        opts.project = Path(os.path.abspath(opts.project))
    else:
        opts.home = Path(os.path.abspath(opts.home or Path.home()))
        opts.scripts_dir = Path(os.path.abspath(opts.scripts_dir or opts.home / DEFAULT_SCRIPTS_DIR))
    return opts


def account_home():
    return pwd.getpwuid(os.getuid()).pw_dir


def _should_clean_hook_temp(opts, targets):
    if not opts.uninstall or opts.project or opts.scripts_dir != opts.home / DEFAULT_SCRIPTS_DIR:
        return False
    manifest = opts.scripts_dir / MANIFEST
    if not any(target.path == manifest and target.new is None for target in targets):
        return False
    try:
        if os.path.realpath(opts.home) != os.path.realpath(account_home()):
            return False
    except (OSError, KeyError):
        return False
    planned = {target.path: target.new for target in targets}
    for rel in hook_io.PROFILE_FILES.values():
        path = opts.home / rel
        if path in planned:
            content = planned[path]
        else:
            try:
                if not stat.S_ISREG(path.stat().st_mode):
                    return False
                content = path.read_bytes()
            except FileNotFoundError:
                continue
            except OSError:
                return False
        if content and (b"check_scratch_cleanup.py" in content or b"precompact_snapshot.py" in content):
            return False
    return True


def main(argv=None):
    opts = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        plan = build_plan(opts)
        # Nothing to publish when every client was refused.
        preview = plan.preview() if plan.configs or not plan.errors else []
    except (Refusal, OSError) as exc:
        print(f"refused: {exc}; nothing was changed", file=sys.stderr)
        return 2
    for client, reason in plan.errors.items():
        print(f"refused [{client}]: {reason}; nothing was changed for this client",
              file=sys.stderr)
    prefix = "would " if opts.dry_run else ""
    for target in preview:
        verb = target.action if target.action == "unchanged" else prefix + target.action
        print(f"{target.display}: {verb} ({target.summary})")
    if opts.use_profile_git_guard and "codex" in opts.clients:
        print("codex: the profile git guard alone decides in this project. Review and trust it"
              " in /hooks; this installer never trusts hooks.")
    failed, finished = {}, preview
    if not opts.dry_run and preview:
        try:
            failed, finished = publish_plan(plan)
        except Interrupted as exc:
            print(f"interrupted by signal {exc.signum} ({exc.state})", file=sys.stderr)
            return 128 + exc.signum
        except Refusal as exc:
            print(f"refused: {exc}", file=sys.stderr)
            return 2
        for client, reason in failed.items():
            print(f"refused [{client}]: {reason}", file=sys.stderr)
        if opts.uninstall and not opts.project:
            remove_empty_dirs(opts.scripts_dir)
    if plan.errors or failed:
        return 2
    if _should_clean_hook_temp(opts, finished):
        cleanup_hook_temp(tempfile.gettempdir(), dry_run=opts.dry_run)
    return 0


def rollback(touched):
    problems = []
    for target in reversed(touched):
        problems += restore(target)
    return ("could not restore " + "; ".join(problems)) if problems else "earlier changes rolled back"


def publish_all(plan):
    """Publish targets in order. On a failure or a termination signal, restore
    every target this run touched (newest first, each independently), keeping
    later edits by others. Signals are ignored while restoring."""
    publish_plan(Plan(list(plan)))


def publish_plan(plan):
    """Publish plan.steps, then each client config on its own (a failure restores
    only that client), then plan.finish(done). Returns the failures by client
    and the finished targets. If no client succeeded, the steps are undone."""
    touched, failed, done = [], {}, []
    # The CLI is single-threaded. Read and restore its mask before any file creation.
    creation_mask = os.umask(0o777)
    os.umask(creation_mask)
    try:
        with signals_as(raise_interrupted):
            for target in plan.steps:
                touched.append(target)
                publish(target, creation_mask)
            for client, target in plan.configs.items():
                touched.append(target)
                try:
                    publish(target, creation_mask)
                except (Refusal, OSError) as exc:
                    with signals_as(signal.SIG_IGN):
                        problems = restore(target)
                    touched.remove(target)
                    failed[client] = f"{exc}" + (f" ({'; '.join(problems)})" if problems else
                                                 " (this client's changes rolled back)")
                    continue
                done.append(client)
            if plan.configs and not done:
                with signals_as(signal.SIG_IGN):
                    rollback(touched)
                return failed, []
            for target in (plan.finish(done) if plan.finish else []):
                touched.append(target)
                publish(target, creation_mask)
    except (Refusal, OSError) as exc:
        with signals_as(signal.SIG_IGN):
            state = rollback(touched)
        raise Refusal(f"{exc} ({state})") from None
    except Interrupted as exc:
        with signals_as(signal.SIG_IGN):
            state = rollback(touched)
        raise Interrupted(exc.signum, state) from None
    return failed, touched


if __name__ == "__main__":
    sys.exit(main())
