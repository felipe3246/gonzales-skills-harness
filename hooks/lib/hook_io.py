"""Shared hook I/O for Claude Code, Codex, Kiro and Google Antigravity.

Every hook script is invoked with an explicit ``--client`` flag; this module
parses that client's stdin payload into one ``HookEvent`` and renders a
decision back in the client's native output contract. Standard library only,
Python 3.9+.

Input dialects (stdin JSON):
    claude, codex, kiro  snake_case: hook_event_name, tool_name, tool_input,
                         session_id, cwd, stop_hook_active (claude/codex Stop)
    antigravity          camelCase: hookEventName, toolCall.{name,args},
                         conversationId, cwd / workspacePaths,
                         continuationActive (Stop)

Output contracts:
    A PreToolUse guard that cannot reach a decision denies the call.
    claude       PreToolUse: JSON hookSpecificOutput.permissionDecision
                 (deny | ask) + permissionDecisionReason, exit 0.
                 PostToolUse/Stop feedback: {"decision": "block", "reason"}.
    codex        PreToolUse deny: exit 2 + reason on stderr ("ask" is not
                 supported by Codex, so it is downgraded to deny).
                 PostToolUse/Stop feedback: {"decision": "block", "reason"};
                 Stop must always print JSON on exit 0.
    kiro         PreToolUse deny: exit 2 + stderr. The guard also uses exit 2
                 for "ask" to cover V3 versions before structured decisions.
                 PostToolUse problem: exit 1 + stderr (a warning after the
                 tool ran). Stop continuation: {"decision": "block", "reason"}
                 on exit 0. Plain stdout on exit 0 ends the turn.
    antigravity  PreToolUse: {"decision": "allow"|"force_ask"|"deny", "reason"}
                 ("ask" is sent as "force_ask" so a cached "Always Allow" cannot
                 skip the confirmation).
                 PostToolUse: always {} (feedback reaching the model is NOT
                 documented, so messages only go to stderr).
                 Stop: {"decision": "continue", "reason"} keeps going.
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import signal
import stat
import sys
import tempfile
import time
from typing import Optional

CLIENTS = ("claude", "codex", "kiro", "antigravity")
SUPPORTS_ASK = {"claude", "antigravity"}

NO_PYTHON = (
    "gonzales-harness: {name} could not run because python3 was not found on the PATH of this client. "
    "The user can put python3 3.9 or later on that PATH, or turn the hook off as "
    "docs/hooks.md#turn-hooks-off in the gonzales-skills-harness repository describes. Leave the hook installed."
)
INTERPRETER_STOPPED = "python3 stopped before the hook decided"

SHELL_TOOLS = {"bash", "shell", "run_command", "execute_bash", "execute_pwsh", "execute_cmd",
               "exec_command", "local_shell", "container.exec"}
WRITE_TOOLS = {"write", "edit", "multiedit", "notebookedit", "apply_patch", "fs_write",
               "fs_append", "str_replace", "delete_file", "write_file", "edit_file",
               "write_to_file", "replace_file_content", "multi_replace_file_content",
               "create_file", "str_replace_based_edit_tool"}

# Profile layout shared by the installer and the hooks that inspect it.
DEFAULT_SCRIPTS_DIR = Path(".local/share/gonzales-harness/hooks")
KEY_PREFIX = "gonzales-harness-"
PROFILE_FILES = {
    "claude": ".claude/settings.json",
    "codex": ".codex/hooks.json",
    "kiro": ".kiro/hooks/gonzales-harness-profile.json",
    "antigravity": ".gemini/config/hooks.json",
}

MATCHERS = {
    "claude": {"shell": "Bash", "write": "Write|Edit|MultiEdit|NotebookEdit"},
    "codex": {"shell": "Bash", "write": "apply_patch|Edit|Write"},
    "kiro": {"shell": "shell", "write": "write"},
    "antigravity": {"shell": "run_command",
                    "write": "write_file|edit_file|write_to_file|replace_file_content|"
                             "multi_replace_file_content"},
}

# Temporary files the hooks write. Stop, PreCompact and the uninstall cleanup
# in install_hooks.py delete by these names, so changing a pattern changes
# what `--uninstall` removes.
RETENTION_DAYS = 14
SNAPSHOT_DIR = "precompact"
MAX_SNAPSHOT_BYTES = 1024 * 1024
SCRATCH_REGISTRY = r"scratch-[A-Za-z0-9._-]+"
SCRATCH_MARKER = r"(scratch-[A-Za-z0-9._-]+)\.warned-[0-9a-f]{32}"
SNAPSHOT = r"[A-Za-z0-9._-]+-[0-9]{8}T[0-9]{6}Z\.json"
SNAPSHOT_TEMP = r"\.snapshot\.[A-Za-z0-9_]+\.tmp"


class UnsafePath(Exception):
    """A temporary path is not private to the current user."""


def _emit(result):
    """POSIX sh that reproduces a HookResult's stdout and exit code."""
    out = f"printf '%s\\n' {shlex.quote(result.stdout)}; " if result.stdout else ""
    return f"{out}exit {result.exit_code}"


def launcher(client, event, name, script, config, fix, label, extra="", fail_closed=True):
    """POSIX sh command that runs a hook, reports a damaged install, or steps aside.

    An active guard can also deny when python3 is missing or stops before deciding.
    fail_closed=False renders the line generated at e944e1c, kept so the installer
    recognizes it.
    script and config are shell expressions (already quoted). The ASCII marker
    identifies this registration even when the surrounding paths are escaped in
    JSON. A cached command steps aside once the marker is removed, including
    when other clients still use the published scripts.
    """
    sample = HookEvent(client, event, "", {}, "", "/", False, {})
    marker = f"{KEY_PREFIX}{client}-{event}-{hashlib.sha256(script.encode()).hexdigest()}"
    diagnostic = (f"gonzales-harness: check the registration of {name} in {label} and "
                  f"the readability of its script and lib/hook_io.py; {fix}")
    damaged = (pre_tool_decision(sample, "deny", diagnostic) if event == "PreToolUse"
               else noop(sample))
    invocation = f'python3 -B "$s" --client {client}{extra}'
    run_hook = f"exec {invocation}"
    if fail_closed and event == "PreToolUse":
        missing = NO_PYTHON.format(name=name)
        stopped = _guard_failure_reason(name, INTERPRETER_STOPPED)
        success = """[ -z "$out" ] || printf '%s\\n' "$out"; exit 0"""
        if client == "antigravity":
            success = """[ -z "$out" ] || { printf '%s\\n' "$out"; exit 0; }"""
        denied = "2) exit 2;; " if client in ("codex", "kiro") else ""
        missing_denial = _emit(pre_tool_decision(sample, "deny", missing))
        stopped_denial = _emit(pre_tool_decision(sample, "deny", stopped))
        run_hook = (f'out=$({invocation}); hook_status=$?; case "$hook_status" in 0) {success};; '
                    f"{denied}127) printf '%s\\n' {shlex.quote(missing)} >&2; {missing_denial};; esac; "
                    f"printf '%s\\n' {shlex.quote(stopped)} >&2; {stopped_denial}")
    return (f"s={script}; c={config}; hook_status=0; "
            f'grep -qsF {marker} "$c" || hook_status=$?; '
            f'if [ "$hook_status" -eq 1 ] || [ ! -e "$c" ]; then {_emit(noop(sample))}; fi; '
            f'if [ "$hook_status" -eq 0 ] && [ -r "$s" ] && [ -r "${{s%/scripts/*}}/lib/hook_io.py" ]; then '
            f"{run_hook}; fi; "
            f"printf '%s\\n' {shlex.quote(diagnostic)} >&2; {_emit(damaged)}")


def profile_command(scripts_dir, name, client, event, config_path, fail_closed=True):
    """The exact command line the installer registers for a profile hook."""
    script = str(Path(scripts_dir) / "scripts" / f"{name}.py")
    return launcher(client, event, name, shlex.quote(script), shlex.quote(str(config_path)),
                    "re-run hooks/install_hooks.py, or remove the entry with --uninstall",
                    str(config_path), fail_closed=fail_closed)


def legacy_profile_command(scripts_dir, name, client):
    """Profile command generated up to de880b3 (recognized for upgrade and uninstall)."""
    script = shlex.quote(str(Path(scripts_dir) / "scripts" / f"{name}.py"))
    return f"python3 -B {script} --client {client}"


def hook_key(name):
    return KEY_PREFIX + name.replace("_", "-")


def private_path(base=None):
    """Return the hooks' private path without creating it."""
    return Path(base or tempfile.gettempdir()) / f"gonzales-harness-{os.getuid()}"


def private_dir(base=None):
    """$TMPDIR/gonzales-harness-<uid>: created 0700; refused unless owner-only and ours."""
    path = private_path(base)
    try:
        os.mkdir(path, 0o700)
    except FileExistsError:
        pass
    check_private(path, directory=True)
    return path


def check_private(path, directory):
    """Refuse symlinks, wrong type, other owners and group/other permission bits."""
    return _check_private_stat(path, os.lstat(path), directory)


def _check_private_stat(path, st, directory):
    kind_ok = stat.S_ISDIR(st.st_mode) if directory else stat.S_ISREG(st.st_mode)
    if stat.S_ISLNK(st.st_mode) or not kind_ok:
        raise UnsafePath(f"{path} is not a plain {'directory' if directory else 'file'}")
    if st.st_uid != os.getuid():
        raise UnsafePath(f"{path} is owned by another user")
    if directory and st.st_mode & 0o077:
        raise UnsafePath(f"{path} is accessible to other users")
    return st


@contextmanager
def open_private_dir(path, *, dir_fd=None):
    """Open a private directory and check the opened object."""
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=dir_fd)
    try:
        _check_private_stat(path, os.fstat(fd), directory=True)
        yield fd
    finally:
        os.close(fd)


def directory_names(fd):
    with os.scandir(fd) as entries:
        return [entry.name for entry in entries]


def owned_regular_file(st):
    return stat.S_ISREG(st.st_mode) and st.st_uid == os.getuid()


def scratch_file(name):
    """Return the kind and registry name for a listed scratch file."""
    marker = re.fullmatch(SCRATCH_MARKER, name)
    if marker:
        return "marker", marker[1]
    if re.fullmatch(SCRATCH_REGISTRY, name):
        return "registry", name
    return None, None


def snapshot_file(name):
    """Return the kind of a listed snapshot or temporary file."""
    if re.fullmatch(SNAPSHOT, name):
        return "snapshot"
    if re.fullmatch(SNAPSHOT_TEMP, name):
        return "temporary"
    return None


def _file_version(st):
    return st.st_dev, st.st_ino, st.st_ctime_ns


def _prune_file(fd, name, should_remove):
    try:
        st = os.stat(name, dir_fd=fd, follow_symlinks=False)
        if not owned_regular_file(st) or not should_remove(st):
            return False
        # A registry may have been refreshed, or a snapshot replaced during the lookup.
        current = os.stat(name, dir_fd=fd, follow_symlinks=False)
        if not owned_regular_file(current) or _file_version(current) != _file_version(st):
            return False
        os.unlink(name, dir_fd=fd)
    except Exception:
        return False
    return True


def _stale(st, now):
    return now - st.st_mtime > RETENTION_DAYS * 86400


def _recorded_folder(fd, name):
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with open(name, "rb", opener=lambda path, _flags: os.open(path, flags, dir_fd=fd)) as handle:
        st = os.fstat(handle.fileno())
        if not owned_regular_file(st) or st.st_size > MAX_SNAPSHOT_BYTES:
            return None
        # Numeric metadata is unused. Skip converting potentially large literals.
        data = json.loads(handle.read(MAX_SNAPSHOT_BYTES).decode("utf-8"),
                          parse_int=lambda s: 0, parse_float=lambda s: 0.0)
    if not isinstance(data, dict) or data.get("folder_present") is not True:
        return None
    repository = data.get("repository")
    path = data.get("cwd") if repository == "" else repository
    if isinstance(path, str) and "\0" not in path and os.path.isabs(path):
        return path
    return None


def _path_status(path, lookup, statuses):
    key = (lookup, path)
    if key not in statuses:
        try:
            statuses[key] = "directory" if stat.S_ISDIR(lookup(path).st_mode) else "other"
        except FileNotFoundError:
            statuses[key] = "missing"
        except Exception:
            statuses[key] = "unknown"
    return statuses[key]


def prune_snapshots(folder, *, check_recorded_folders=False, keep_name=None):
    """Remove expired snapshot files. PreCompact checks folders present at capture."""
    removed, statuses = [], {}
    now = time.time()

    def should_remove(fd, name, kind, st):
        if _stale(st, now):
            return True
        if check_recorded_folders and kind == "snapshot":
            path = _recorded_folder(fd, name)
            return (path is not None and _path_status(path, os.lstat, statuses) == "missing"
                    and _path_status(os.path.dirname(path), os.stat, statuses) == "directory")
        return False

    try:
        with open_private_dir(folder) as top, open_private_dir(SNAPSHOT_DIR, dir_fd=top) as fd:
            for name in directory_names(fd):
                if name == keep_name:
                    continue
                kind = snapshot_file(name)
                if kind and _prune_file(fd, name, lambda st: should_remove(fd, name, kind, st)):
                    removed.append(name)
    except Exception:
        pass
    return removed


def _entry_missing(fd, name):
    try:
        os.stat(name, dir_fd=fd, follow_symlinks=False)
    except FileNotFoundError:
        return True
    return False


def prune_scratch(folder, keep):
    """Remove expired registries and markers without a registry."""
    removed, markers = [], []
    now = time.time()
    try:
        with open_private_dir(folder) as fd:
            for name in directory_names(fd):
                kind, registry = scratch_file(name)
                if name in keep or registry in keep:
                    continue
                if kind == "marker":
                    markers.append((name, registry))
                elif kind == "registry" and _prune_file(fd, name, lambda st: _stale(st, now)):
                    removed.append(name)
            removed_registries = set(removed)
            for name, registry in markers:
                if _prune_file(fd, name, lambda st: registry in removed_registries
                               or _entry_missing(fd, registry)):
                    removed.append(name)
    except Exception:
        pass
    return removed


PATH_KEYS = ("file_path", "notebook_path", "path", "filePath", "Path", "TargetFile",
             "AbsolutePath", "target_file")
PATCH_HEADER = re.compile(
    r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+?)\s*$", re.MULTILINE)


class HookInputError(Exception):
    """The stdin payload cannot be understood."""


class DeadlineExpired(Exception):
    """The hook's deadline for reaching a decision has expired."""


_deadline_at = None


def time_left() -> float:
    """Seconds until the armed deadline, or infinity when disarmed."""
    return float("inf") if _deadline_at is None else _deadline_at - time.monotonic()


def _expire_deadline(_signum, _frame):
    if _deadline_at is not None:
        raise DeadlineExpired()


class HookEvent(object):
    """One normalized hook invocation."""

    def __init__(self, client, event, tool_name, tool_input, session_id, cwd,
                 stop_active, raw, input_ok=True):
        self.client = client
        self.event = event
        self.tool_name = tool_name
        self.tool_input = tool_input
        self.session_id = session_id
        self.cwd = cwd
        self.stop_active = stop_active
        self.raw = raw
        self.input_ok = input_ok

    @property
    def kind(self):
        name = (self.tool_name or "").lower()
        if name == "apply_patch" or name in WRITE_TOOLS:
            return "write"
        if name in SHELL_TOOLS:
            return "shell"
        return "other"

    @property
    def command(self):
        """Shell command text for shell tools, else ''."""
        if self.kind != "shell":
            return ""
        return command_text(self.tool_input)

    @property
    def file_paths(self):
        """Absolute paths a write/edit tool touches (never a single value)."""
        if self.kind != "write":
            return []
        result = []
        for item in self._raw_paths():
            path = os.path.normpath(os.path.join(self.cwd, os.path.expanduser(item)))
            if path not in result:
                result.append(path)
        return result

    def _raw_paths(self):
        if (self.tool_name or "").lower() == "apply_patch":
            patch = command_text(self.tool_input) or str(self.tool_input.get("input", ""))
            return PATCH_HEADER.findall(patch)
        found = [self.tool_input.get(key) for key in PATH_KEYS]
        for key in ("paths", "file_paths"):
            value = self.tool_input.get(key)
            if isinstance(value, list):
                found.extend(value)
        return [item for item in found if isinstance(item, str) and item]


def read_command(tool_input) -> Optional[str]:
    """Return the shell command, or None when no command is readable."""
    for key in ("command", "CommandLine", "cmd"):
        value = tool_input.get(key)
        if isinstance(value, str):
            return value
        if isinstance(value, list) and all(isinstance(v, str) for v in value):
            if len(value) >= 3 and value[1] in ("-c", "-lc") and value[0].endswith("sh"):
                return value[2]
            return shlex.join(value)
    return None


def command_text(tool_input):
    return read_command(tool_input) or ""


def _object(value):
    return value if isinstance(value, dict) else {}


def _antigravity_event(data, expected_event):
    call = _object(data.get("toolCall"))
    tool_input = call.get("args")
    args = _object(tool_input)
    workspaces = data.get("workspacePaths") or [""]
    cwd = data.get("cwd") or args.get("Cwd") or workspaces[0] or os.getcwd()
    return HookEvent("antigravity", data.get("hookEventName") or expected_event,
                     call.get("name") or "", args, str(data.get("conversationId") or ""),
                     cwd, bool(data.get("continuationActive")), data, isinstance(tool_input, dict))


def _snake_case_event(client, data, expected_event):
    tool_input = data.get("tool_input")
    return HookEvent(client, data.get("hook_event_name") or expected_event,
                     data.get("tool_name") or "", _object(tool_input),
                     str(data.get("session_id") or ""), data.get("cwd") or os.getcwd(),
                     bool(data.get("stop_hook_active")), data, isinstance(tool_input, dict))


def parse_event(client, text, expected_event="", strict=False):
    if client not in CLIENTS:
        raise HookInputError(f"unknown client: {client}")
    try:
        if text.strip():
            data = json.loads(text)
        elif strict:
            raise HookInputError("stdin is empty")
        else:
            data = {}
    except ValueError as exc:
        raise HookInputError(f"stdin is not JSON: {exc}") from None
    if not isinstance(data, dict):
        raise HookInputError("stdin JSON must be an object")
    if client == "antigravity":
        event = _antigravity_event(data, expected_event)
    else:
        event = _snake_case_event(client, data, expected_event)
    if strict and (not isinstance(event.tool_name, str) or not event.tool_name):
        raise HookInputError("the tool name is missing or not a string")
    return event


class HookResult(object):
    def __init__(self, stdout="", stderr="", exit_code=0):
        self.stdout = stdout
        self.stderr = stderr
        self.exit_code = exit_code

    def emit(self):
        if self.stdout:
            sys.stdout.write(self.stdout if self.stdout.endswith("\n") else self.stdout + "\n")
        if self.stderr:
            sys.stderr.write(self.stderr if self.stderr.endswith("\n") else self.stderr + "\n")
        return self.exit_code


def _json(obj):
    return json.dumps(obj, ensure_ascii=False)


def noop(event):
    """Let the action proceed with the client's normal behavior."""
    if event.client == "antigravity":
        if event.event == "PreToolUse":
            return HookResult(_json({"decision": "allow"}))
        if event.event == "Stop":
            return HookResult(_json({"decision": "stop"}))
        return HookResult("{}")
    if event.client == "codex" and event.event == "Stop":
        return HookResult("{}")
    return HookResult()


def pre_tool_decision(event, decision, reason):
    """Render a PreToolUse decision: 'allow', 'ask' or 'deny'."""
    if decision == "allow":
        return noop(event)
    if decision == "ask" and event.client not in SUPPORTS_ASK:
        decision = "deny"
        reason = (f"{reason} This hook cannot ask for confirmation, so the action is "
                  "blocked: the user must run or approve it directly.")
    if event.client == "claude":
        return HookResult(_json({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": decision,
            "permissionDecisionReason": reason}}))
    if event.client == "antigravity":
        # "ask" honors a cached "Always Allow"; force_ask always prompts.
        antigravity = "force_ask" if decision == "ask" else decision
        return HookResult(_json({"decision": antigravity, "reason": reason}))
    return HookResult(stderr=reason, exit_code=2)


def _guard_failure_reason(name, what):
    return (f"gonzales-harness: {name} could not decide ({what}). The user can run the command directly "
            "and report the failure. Leave the hook installed.")


def guard_failure(client, name, what) -> HookResult:
    sample = HookEvent(client, "PreToolUse", "", {}, "", "/", False, {})
    return pre_tool_decision(sample, "deny", _guard_failure_reason(name, what))


def post_tool_feedback(event, message):
    """Report a problem found after a tool ran."""
    if event.client in ("claude", "codex"):
        return HookResult(_json({"decision": "block", "reason": message}))
    if event.client == "kiro":
        return HookResult(stderr=message, exit_code=1)
    return HookResult("{}", stderr=message)


def stop_continue(event, reason):
    """Ask the agent to keep working once (callers check event.stop_active)."""
    if event.client == "antigravity":
        return HookResult(_json({"decision": "continue", "reason": reason}))
    return HookResult(_json({"decision": "block", "reason": reason}))


def safe_name(value):
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", value or "")
    return cleaned.strip("._") or "default"


def run(handler, expected_event, description, extra_args=None, fail_closed=False, deadline=None):
    """Parse input and emit the handler's result, with an optional decision deadline."""
    global _deadline_at
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--client", required=True, choices=CLIENTS)
    for flags, kwargs in extra_args or ():
        parser.add_argument(*flags, **kwargs)
    args = parser.parse_args()
    try:
        try:
            if deadline is not None:
                signal.signal(signal.SIGALRM, _expire_deadline)
                _deadline_at = time.monotonic() + deadline
                # Python can discard the first alarm exception inside a finalizer.
                signal.setitimer(signal.ITIMER_REAL, deadline, 1)
            event = parse_event(args.client, sys.stdin.read(), expected_event, strict=fail_closed)
            result = handler(event, args)
        finally:
            if deadline is not None:
                _deadline_at = None
                signal.setitimer(signal.ITIMER_REAL, 0)
    except HookInputError as exc:
        if not fail_closed:
            sys.stderr.write(f"{Path(sys.argv[0]).name}: {exc}\n")
            return 1
        what = str(exc)
    except DeadlineExpired:
        if not fail_closed:
            raise
        what = f"the time limit of {deadline} seconds was reached"
    except Exception as exc:
        if not fail_closed:
            raise
        what = f"internal error: {type(exc).__name__}"
    else:
        return result.emit()
    return guard_failure(args.client, Path(sys.argv[0]).stem, what).emit()
