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
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import stat
import sys
import tempfile

CLIENTS = ("claude", "codex", "kiro", "antigravity")
SUPPORTS_ASK = {"claude", "antigravity"}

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


class UnsafePath(Exception):
    """A temporary path is not private to the current user."""


def _emit(result):
    """POSIX sh that reproduces a HookResult's stdout and exit code."""
    out = f"printf '%s\\n' {shlex.quote(result.stdout)}; " if result.stdout else ""
    return f"{out}exit {result.exit_code}"


def launcher(client, event, name, script, config, fix, label, extra=""):
    """POSIX sh command for one hook: run it, report a damaged install, or step aside.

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
    return (f"s={script}; c={config}; hook_status=0; "
            f'grep -qsF {marker} "$c" || hook_status=$?; '
            f'if [ "$hook_status" -eq 1 ] || [ ! -e "$c" ]; then {_emit(noop(sample))}; fi; '
            f'if [ "$hook_status" -eq 0 ] && [ -r "$s" ] && [ -r "${{s%/scripts/*}}/lib/hook_io.py" ]; then '
            f'exec python3 -B "$s" --client {client}{extra}; fi; '
            f"printf '%s\\n' {shlex.quote(diagnostic)} >&2; {_emit(damaged)}")


def profile_command(scripts_dir, name, client, event, config_path):
    """The exact command line the installer registers for a profile hook."""
    script = str(Path(scripts_dir) / "scripts" / f"{name}.py")
    return launcher(client, event, name, shlex.quote(script), shlex.quote(str(config_path)),
                    "re-run hooks/install_hooks.py, or remove the entry with --uninstall",
                    str(config_path))


def legacy_profile_command(scripts_dir, name, client):
    """Profile command generated up to de880b3 (recognized for upgrade and uninstall)."""
    script = shlex.quote(str(Path(scripts_dir) / "scripts" / f"{name}.py"))
    return f"python3 -B {script} --client {client}"


def hook_key(name):
    return KEY_PREFIX + name.replace("_", "-")


def private_dir(base=None):
    """$TMPDIR/gonzales-harness-<uid>: created 0700; refused unless owner-only and ours."""
    path = Path(base or tempfile.gettempdir()) / f"gonzales-harness-{os.getuid()}"
    try:
        os.mkdir(path, 0o700)
    except FileExistsError:
        pass
    check_private(path, directory=True)
    return path


def check_private(path, directory):
    """Refuse symlinks, wrong type, other owners and group/other permission bits."""
    st = os.lstat(path)
    kind_ok = stat.S_ISDIR(st.st_mode) if directory else stat.S_ISREG(st.st_mode)
    if stat.S_ISLNK(st.st_mode) or not kind_ok:
        raise UnsafePath(f"{path} is not a plain {'directory' if directory else 'file'}")
    if st.st_uid != os.getuid():
        raise UnsafePath(f"{path} is owned by another user")
    if directory and st.st_mode & 0o077:
        raise UnsafePath(f"{path} is accessible to other users")
    return st
PATH_KEYS = ("file_path", "notebook_path", "path", "filePath", "Path", "TargetFile",
             "AbsolutePath", "target_file")
PATCH_HEADER = re.compile(
    r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+?)\s*$", re.MULTILINE)


class HookInputError(Exception):
    """The stdin payload cannot be understood."""


class HookEvent(object):
    """One normalized hook invocation."""

    def __init__(self, client, event, tool_name, tool_input, session_id, cwd,
                 stop_active, raw):
        self.client = client
        self.event = event
        self.tool_name = tool_name
        self.tool_input = tool_input
        self.session_id = session_id
        self.cwd = cwd
        self.stop_active = stop_active
        self.raw = raw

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


def command_text(tool_input):
    for key in ("command", "CommandLine", "cmd"):
        value = tool_input.get(key)
        if isinstance(value, str):
            return value
        if isinstance(value, list) and all(isinstance(v, str) for v in value):
            if len(value) >= 3 and value[1] in ("-c", "-lc") and value[0].endswith("sh"):
                return value[2]
            return shlex.join(value)
    return ""


def _object(value):
    return value if isinstance(value, dict) else {}


def _antigravity_event(data, expected_event):
    call = _object(data.get("toolCall"))
    args = _object(call.get("args"))
    workspaces = data.get("workspacePaths") or [""]
    cwd = data.get("cwd") or args.get("Cwd") or workspaces[0] or os.getcwd()
    return HookEvent("antigravity", data.get("hookEventName") or expected_event,
                     call.get("name") or "", args, str(data.get("conversationId") or ""),
                     cwd, bool(data.get("continuationActive")), data)


def _snake_case_event(client, data, expected_event):
    return HookEvent(client, data.get("hook_event_name") or expected_event,
                     data.get("tool_name") or "", _object(data.get("tool_input")),
                     str(data.get("session_id") or ""), data.get("cwd") or os.getcwd(),
                     bool(data.get("stop_hook_active")), data)


def parse_event(client, text, expected_event=""):
    if client not in CLIENTS:
        raise HookInputError(f"unknown client: {client}")
    try:
        data = json.loads(text) if text.strip() else {}
    except ValueError as exc:
        raise HookInputError(f"stdin is not JSON: {exc}") from None
    if not isinstance(data, dict):
        raise HookInputError("stdin JSON must be an object")
    if client == "antigravity":
        return _antigravity_event(data, expected_event)
    return _snake_case_event(client, data, expected_event)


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


def run(handler, expected_event, description, extra_args=None):
    """Parse argv/stdin, call handler(event, args) -> HookResult, exit."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--client", required=True, choices=CLIENTS)
    for flags, kwargs in extra_args or ():
        parser.add_argument(*flags, **kwargs)
    args = parser.parse_args()
    try:
        event = parse_event(args.client, sys.stdin.read(), expected_event)
        result = handler(event, args)
    except HookInputError as exc:
        sys.stderr.write(f"{Path(sys.argv[0]).name}: {exc}\n")
        return 1
    return result.emit()
