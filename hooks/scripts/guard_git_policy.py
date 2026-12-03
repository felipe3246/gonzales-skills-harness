#!/usr/bin/env python3
"""PreToolUse guard for shell tools: AI attribution trailers and default-branch pushes.

Attribution: inspects only the effective message of `git commit`
(-m/--message, --trailer, -F/--file including a heredoc fed to `-F -`) and
of `gh pr create` (--title, --body, --body-file). It denies Co-Authored-By
trailers that name an AI identity (product or model name, bot address such
as noreply@anthropic.com or codex@openai.com) and "Generated with <AI tool>"
lines. Human co-authors are allowed, including at vendor domains.

Push: resolves the real destination of `git push` locally, never over the
network: `-c key=value` overrides, explicit refspecs, `remote.<name>.push`,
`branch.<name>.pushRemote` / `remote.pushDefault` and `push.default`. The
remote's default branch comes only from `refs/remotes/<remote>/HEAD`. A push
to that branch, a matching/wildcard push, or any destination or default
branch that cannot be determined is not allowed silently: claude gets "ask",
antigravity "force_ask", codex and kiro "deny". No environment variable can
authorize it.

Usage: guard_git_policy.py --client claude|codex|kiro|antigravity [--defer-to-profile]
"""
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
import hook_io  # noqa: E402

AI_PRODUCT = re.compile(
    r"(?:(?:anthropic[ -])?claude(?:[ -](?:code|opus|sonnet|haiku|fable))?|"
    r"(?:openai[ -])?(?:codex|chatgpt|gpt)|(?:google[ -])?(?:antigravity|gemini)|"
    r"(?:github[ -])?copilot|anthropic|openai|kiro|cursor|devin|aider|windsurf)"
    r"(?:[ -]?\d+(?:\.\d+)*)?(?:[ -](?:agent|bot|ai))?", re.IGNORECASE)
AI_MAILBOXES = {"claude@anthropic.com", "codex@openai.com", "cursoragent@cursor.com",
                "cursoragent@cursor.sh"}
AI_NOREPLY_DOMAINS = ("anthropic.com", "openai.com", "cursor.com", "cursor.sh")
IDENTITY = re.compile(r"^(.*?)\s*<([^>]*)>")
# A trailer may start a line, follow a literal "\n" typed inside a quoted -m
# argument, or follow the opening quote of an argument.
TRAILER = re.compile(r"(?:^|(?<=\\n)|(?<=[\s\"'(]))co-authored-by:[ \t]*(.+?)[ \t]*(?=$|\\n|[\"'])",
                     re.IGNORECASE | re.MULTILINE)
# An attribution line starts with "Generated with/by/using <AI tool>", after
# optional symbols such as an emoji; the same words inside prose are allowed.
GENERATED = re.compile(
    r"(?:^|(?<=\\n)|(?<=[\"']))[^\w\n\\\"']{0,8}generated\s+(with|by|using)\s+\[?"
    r"(claude|anthropic|codex|openai|chatgpt|gemini|antigravity|kiro|cursor|copilot)\b",
    re.IGNORECASE | re.MULTILINE)
HEREDOC = re.compile(
    r"<<-?[ \t]*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1([^\n]*)\n(.*?)\n[ \t]*\2[ \t]*(?=\n|$)", re.DOTALL)
PLACEHOLDER = re.compile(r"__GONZALES_HEREDOC_(\d+)__")
GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path",
                       "--config-env", "--super-prefix", "--list-cmds", "--attr-source"}
# Global options replayed, in their original order, on the read-only queries:
# they select the repository or its configuration. Anything else is dropped
# (never replay options such as --exec-path that choose programs to run).
REPLAYED_GIT_OPTS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"}
PUSH_OPTS_WITH_VALUE = {"-o", "--push-option", "--receive-pack", "--exec"}
GIT_CONTEXT_ENV = re.compile(r"^GIT_(DIR|WORK_TREE|COMMON_DIR|NAMESPACE|CONFIG\w*|INDEX_FILE)=")
SUBSHELL = "__GONZALES_SUBSHELL__"
COMMIT_OPTS_WITH_VALUE = {"-C", "-c", "--author", "--date", "--fixup", "--squash",
                          "--reuse-message", "--reedit-message", "--template", "-t", "--cleanup"}
WRAPPERS = {"command", "builtin", "exec", "nohup", "time", "env", "sudo"}
SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
SEPARATORS = set(";&|()\n")
PUSH_MODES = {"nothing", "current", "upstream", "tracking", "simple", "matching"}


class Command(object):
    """One simple shell command: its words, the heredoc fed to its stdin, and
    whether its environment prefix may change which repository git uses."""

    def __init__(self, words, stdin, opaque_context=False):
        self.words = words
        self.stdin = stdin
        self.opaque_context = opaque_context


# ---------------------------------------------------------------- shell parsing

def extract_heredocs(text):
    """Replace heredoc bodies with placeholders; return (text, bodies)."""
    bodies = []

    def replace(match):
        bodies.append(match.group(4))
        return f" __GONZALES_HEREDOC_{len(bodies) - 1}__ {match.group(3)}"

    return HEREDOC.sub(replace, text), bodies


def expand(word, bodies):
    return PLACEHOLDER.sub(lambda m: bodies[int(m.group(1))], word)


def tokenize(text):
    lexer = shlex.shlex(text.replace("\\\n", " "), posix=True, punctuation_chars=";&|()\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    commands, current = [], []
    try:
        for token in lexer:
            if set(token) <= SEPARATORS:
                if current:
                    commands.append(current)
                current = []
                if "(" in token or ")" in token:
                    commands.append([SUBSHELL])
            else:
                current.append(token)
    except ValueError:
        # Unbalanced quotes: fall back to a whitespace split so it is still inspected.
        return [line.split() for line in re.split(r"[;&|\n]+", text) if line.split()]
    if current:
        commands.append(current)
    return commands


def parse_shell(text):
    text, bodies = extract_heredocs(text)
    commands = []
    for words in tokenize(text):
        words, opaque = strip_wrappers(words)
        if len(words) >= 3 and Path(words[0]).name in SHELLS and words[1] in ("-c", "-lc"):
            commands.extend(parse_shell(expand(words[2], bodies)))
            continue
        stdin = ""
        kept = []
        for word in words:
            whole = PLACEHOLDER.fullmatch(word)
            if whole:
                stdin = bodies[int(whole.group(1))]
            else:
                kept.append(expand(word, bodies))
        if kept:
            commands.append(Command(kept, stdin, opaque))
    return commands


def strip_wrappers(words):
    """Drop env assignments and wrappers; report if they may change git's context."""
    index, opaque = 0, False
    while index < len(words):
        word = words[index]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", word):
            opaque = opaque or bool(GIT_CONTEXT_ENV.match(word))
            index += 1
        elif Path(word).name in WRAPPERS:
            wrapper = Path(word).name
            index += 1
            while index < len(words) and words[index].startswith("-"):
                opaque = opaque or wrapper == "env"
                index += 1
        else:
            break
    rest = words[index:]
    if opaque and rest and Path(rest[0]).name != "git":
        # Wrapper options with values (env -C DIR ...): find the git command itself.
        found = [i for i, w in enumerate(rest) if Path(w).name == "git"]
        rest = rest[found[0]:] if found else rest
    return rest, opaque


class GitCall(object):
    def __init__(self, cwd, global_args, subcommand, args):
        self.cwd = cwd
        self.global_args = global_args
        self.subcommand = subcommand
        self.args = args

    @property
    def workdir(self):
        """Folder for message files: the last -C applied to the command's cwd."""
        folder = self.cwd
        for index, word in enumerate(self.global_args):
            if word == "-C" and index + 1 < len(self.global_args):
                folder = os.path.join(folder, self.global_args[index + 1])
        return folder


def git_call(words, cwd):
    """Parse `git [global options] <subcommand> args`, or return None."""
    if not words or Path(words[0]).name != "git":
        return None
    index, replayed = 1, []
    while index < len(words) and words[index].startswith("-"):
        word = words[index]
        name = word.split("=", 1)[0]
        takes_value = word in GIT_OPTS_WITH_VALUE
        if name in REPLAYED_GIT_OPTS:
            replayed.extend(words[index:index + 2] if takes_value else [word])
        index += 2 if takes_value else 1
    if index >= len(words):
        return None
    return GitCall(cwd, replayed, words[index], words[index + 1:])


# ---------------------------------------------------------------- attribution

def is_ai_coauthor(value):
    identity = IDENTITY.match(value)
    name, email = (identity.group(1), identity.group(2)) if identity else (value, "")
    if AI_PRODUCT.fullmatch(name.strip()):
        return True
    mailbox = email.strip().lower()
    local, _, domain = mailbox.rpartition("@")
    if domain == "users.noreply.github.com":
        handle = re.sub(r"^\d+\+", "", local)
        return handle == "copilot" or (
            handle.endswith("[bot]") and bool(AI_PRODUCT.fullmatch(handle[:-5])))
    return mailbox in AI_MAILBOXES or (local == "noreply" and domain in AI_NOREPLY_DOMAINS)


def attribution_problems(text):
    problems = [f"Co-Authored-By: {v}" for v in TRAILER.findall(text) if is_ai_coauthor(v)]
    problems.extend(m.group(0).strip() for m in GENERATED.finditer(text))
    return problems


def short_cluster_value(word, following, short, flags_ok):
    """Value of -X in a short cluster such as -amVALUE / -am VALUE: (value, used_next)."""
    if not short or not word.startswith("-") or word.startswith("--") or len(word) < 2:
        return None, False
    cluster = word[1:]
    position = cluster.find(short)
    if position < 0 or not all(c in flags_ok for c in cluster[:position]):
        return None, False
    rest = cluster[position + 1:]
    if rest:
        return rest, False
    return following, following is not None


def option_values(args, short, long, short_flags_ok=""):
    """Values of -X/--long options, including -Xvalue, --long=value and -abX value."""
    values, index = [], 0
    while index < len(args) and args[index] != "--":
        word = args[index]
        following = args[index + 1] if index + 1 < len(args) else None
        if word in long and following is not None:
            values.append(following)
            index += 1
        elif any(word.startswith(flag + "=") for flag in long):
            values.append(word.split("=", 1)[1])
        else:
            value, used_next = short_cluster_value(word, following, short, short_flags_ok)
            if value is not None:
                values.append(value)
            index += 1 if used_next else 0
        index += 1
    return values


def read_message_file(path, workdir, stdin):
    if path == "-":
        return stdin
    try:
        with open(os.path.join(workdir, os.path.expanduser(path)), encoding="utf-8",
                  errors="replace") as handle:
            return handle.read(1024 * 1024)
    except OSError:
        return ""


def message_texts(command, cwd):
    """Effective commit / PR message texts of one command (empty for others)."""
    words = command.words
    call = git_call(words, cwd)
    if call and call.subcommand == "commit":
        texts = option_values(call.args, "m", ("--message",), "aensuvq")
        texts += option_values(call.args, "", ("--trailer",))
        texts += [read_message_file(f, call.workdir, command.stdin)
                  for f in option_values(call.args, "F", ("--file",), "aensuvq")]
        return texts
    if len(words) >= 3 and Path(words[0]).name == "gh" and words[1:3] == ["pr", "create"]:
        args = words[3:]
        texts = option_values(args, "t", ("--title",)) + option_values(args, "b", ("--body",))
        texts += [read_message_file(f, cwd, command.stdin)
                  for f in option_values(args, "F", ("--body-file",))]
        return texts
    return []


def check_attribution(commands, cwd):
    problems = []
    for command in commands:
        for text in message_texts(command, cwd):
            problems.extend(attribution_problems(text))
    return problems


# ---------------------------------------------------------------- push

def git(call, *args):
    """Run a local, read-only git query in the command's own context.

    The command's cwd comes first, then its repository-selecting global options
    (-C, -c, --git-dir, --work-tree, ...) in their original order.
    """
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0", LC_ALL="C")
    try:
        result = subprocess.run(["git", "-C", call.cwd] + call.global_args + list(args),
                                capture_output=True, text=True, timeout=10, env=env)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


def config(call, key, every=False):
    output = git(call, "config", "--get-all" if every else "--get", key)
    return output.splitlines() if every else output


class Destination(object):
    """Where a push lands: branch names, or a reason it cannot be known."""

    def __init__(self, remote, branches=(), everything=False, unknown=""):
        self.remote = remote
        self.branches = set(branches)
        self.everything = everything
        self.unknown = unknown


def push_arguments(args):
    """Split push arguments into (positional words, flags, --repo value)."""
    positional, flags, repo, index = [], set(), "", 0
    while index < len(args):
        word = args[index]
        if word == "--":
            return positional + args[index + 1:], flags, repo
        if word in ("--all", "--mirror", "--branches", "--tags"):
            flags.add(word)
        elif word == "--repo":
            repo = args[index + 1] if index + 1 < len(args) else ""
            index += 1
        elif word.startswith("--repo="):
            repo = word.split("=", 1)[1]
        elif word in PUSH_OPTS_WITH_VALUE:
            index += 1
        elif not word.startswith("-"):
            positional.append(word)
        index += 1
    return positional, flags, repo


def spec_target(spec, current):
    """Destination of one refspec: a branch name, "" (not a branch), or a Destination."""
    spec = spec[1:] if spec.startswith("+") else spec
    if spec in ("", ":") or "*" in spec:
        return "everything"
    src, _, dst = spec.partition(":")
    target = dst if dst else src
    if target in ("HEAD", "@"):
        return current or "detached"
    if target.startswith("refs/heads/"):
        return target[len("refs/heads/"):]
    return "" if target.startswith("refs/") else target


def refspec_branches(specs, call, current, mode, remote):
    branches = []
    for spec in specs:
        target = spec_target(spec, current)
        if target == "everything":
            return Destination(remote, everything=True)
        if target == "detached" and not current:
            return Destination(remote, unknown="HEAD is detached")
        if not target:
            continue
        explicit_dst = ":" in spec
        if not explicit_dst and not git(call, "rev-parse", "--verify", "--quiet", f"refs/heads/{target}"):
            continue  # a tag or other non-branch name
        if not explicit_dst and mode in ("upstream", "tracking"):
            merge = config(call, f"branch.{target}.merge")
            if merge.startswith("refs/heads/"):
                branches.append(merge[len("refs/heads/"):])
        branches.append(target)
    return Destination(remote, branches)


def implicit_branches(call, current, mode, remote):
    if mode == "nothing":
        return Destination(remote)
    if mode == "matching":
        return Destination(remote, everything=True)
    if mode not in PUSH_MODES:
        return Destination(remote, unknown=f"push.default={mode!r} is not understood")
    if not current:
        return Destination(remote, unknown="HEAD is detached")
    merge = config(call, f"branch.{current}.merge")
    upstream = [merge[len("refs/heads/"):]] if merge.startswith("refs/heads/") else []
    if mode == "current":
        return Destination(remote, [current])
    if mode in ("upstream", "tracking"):
        return Destination(remote, upstream) if upstream else Destination(
            remote, unknown=f"{current} has no upstream")
    return Destination(remote, [current] + upstream)  # simple: either name is checked


def push_destination(call):
    positional, flags, repo = push_arguments(call.args)
    current = git(call, "symbolic-ref", "--quiet", "--short", "HEAD")
    # As in git: an explicit <repository> argument wins over --repo.
    remote = positional[0] if positional else repo or (
        (current and config(call, f"branch.{current}.pushRemote")) or config(call, "remote.pushDefault")
        or (current and config(call, f"branch.{current}.remote")) or "origin")
    if flags & {"--all", "--mirror", "--branches"}:
        return Destination(remote, everything=True)
    mode = config(call, "push.default") or "simple"
    specs = positional[1:] or config(call, f"remote.{remote}.push", every=True)
    if specs:
        return refspec_branches(specs, call, current, mode, remote)
    if "--tags" in flags:
        return Destination(remote)
    return implicit_branches(call, current, mode, remote)


def default_branch(call, remote):
    head = git(call, "symbolic-ref", "--quiet", "--short", f"refs/remotes/{remote}/HEAD")
    return head[len(remote) + 1:] if head.startswith(remote + "/") else ""


def push_problem(call):
    dest = push_destination(call)
    if dest.unknown:
        return f"the destination of this git push cannot be determined ({dest.unknown})"
    if not dest.branches and not dest.everything:
        return ""
    default = default_branch(call, dest.remote)
    if not default:
        return (f"the default branch of {dest.remote!r} is unknown locally (no "
                f"refs/remotes/{dest.remote}/HEAD; the user can run `git remote set-head "
                f"{dest.remote} --auto`)")
    if dest.everything:
        return f"this git push updates every matching branch of {dest.remote}, including {default}"
    if default in dest.branches:
        return f"this git push updates the default branch {dest.remote}/{default}"
    return ""


LITERAL_PATH = re.compile(r"^[^$`*?\[\]{}~!-][^$`*?\[\]{}!]*$|^~(/[^$`*?\[\]{}!]*)?$")


def next_cwd(command, cwd, subshell_seen):
    """Working directory after a `cd`, or None when it cannot be known safely."""
    args = command.words[1:]
    if cwd is None or subshell_seen or len(args) != 1 or not LITERAL_PATH.match(args[0]):
        return None
    return os.path.normpath(os.path.join(cwd, os.path.expanduser(args[0])))


def check_push(commands, cwd):
    """Follow literal `cd` steps; a push whose context is unknown fails safe."""
    context, subshell_seen = cwd, False
    for command in commands:
        name = Path(command.words[0]).name
        if command.words == [SUBSHELL]:
            subshell_seen = True
            continue
        if name == "cd":
            context = next_cwd(command, context, subshell_seen)
            continue
        if name in ("pushd", "popd"):
            context = None
            continue
        call = git_call(command.words, context or cwd)
        if not call or call.subcommand != "push":
            continue
        if context is None or command.opaque_context:
            problem = ("the working directory or repository of this git push cannot be "
                       "determined from the command line")
        else:
            problem = push_problem(call)
        if problem:
            return (f"Pushing needs the user's explicit approval: {problem}. Agents must not "
                    "push to the default branch on their own.")
    return ""


# ---------------------------------------------------------------- deferral

def load_json(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def is_command_handler(handler, command):
    return (isinstance(handler, dict) and handler.get("type") == "command"
            and handler.get("command") == command)


def grouped_has(groups, matcher, command):
    """A matcher group for exactly this matcher holds the generated command handler."""
    return isinstance(groups, list) and any(
        isinstance(g, dict) and g.get("matcher") == matcher and isinstance(g.get("hooks"), list)
        and any(is_command_handler(h, command) for h in g["hooks"])
        for g in groups)


def kiro_has(doc, key, matcher, command):
    hooks = doc.get("hooks")
    return doc.get("version") == "v1" and isinstance(hooks, list) and any(
        isinstance(h, dict) and h.get("name") == key and h.get("enabled") is not False
        and h.get("trigger") == "PreToolUse" and h.get("matcher") == matcher
        and is_command_handler(h.get("action"), command) for h in hooks)


def claude_has(doc, matcher, command):
    hooks = doc.get("hooks") if isinstance(doc.get("hooks"), dict) else {}
    return doc.get("disableAllHooks") is not True and grouped_has(hooks.get("PreToolUse"), matcher, command)


def antigravity_has(doc, key, matcher, command):
    block = doc.get(key)
    return isinstance(block, dict) and block.get("enabled") is not False and grouped_has(
        block.get("PreToolUse"), matcher, command)


def readable(path):
    try:
        with open(path, "rb") as handle:
            handle.read(1)
    except OSError:
        return False
    return path.is_file()


def profile_guard_active(client):
    """True only when the profile config really registers this guard, enabled.

    Codex never defers: its profile hooks run only after a /hooks trust review
    that cannot be checked from here, so the project copy keeps running.
    """
    if client == "codex":
        return False
    home = Path.home()
    scripts = home / hook_io.DEFAULT_SCRIPTS_DIR
    doc = load_json(home / hook_io.PROFILE_FILES[client])
    published = (scripts / "scripts/guard_git_policy.py", scripts / "lib/hook_io.py")
    if doc is None or not all(readable(path) for path in published):
        return False
    command = hook_io.profile_command(scripts, "guard_git_policy", client)
    matcher = hook_io.MATCHERS[client]["shell"]
    key = hook_io.hook_key("guard_git_policy")
    if client == "claude":
        return claude_has(doc, matcher, command)
    if client == "kiro":
        return kiro_has(doc, key, matcher, command)
    return antigravity_has(doc, key, matcher, command)


# ---------------------------------------------------------------- hook

def handle(event, args):
    if event.kind != "shell" or (args.defer_to_profile and profile_guard_active(event.client)):
        return hook_io.noop(event)
    commands = parse_shell(event.command)
    problems = check_attribution(commands, event.cwd)
    if problems:
        return hook_io.pre_tool_decision(event, "deny", (
            "AI attribution is not allowed in commits or pull requests here: "
            + "; ".join(problems) + ". Remove it (human co-authors are fine)."))
    reason = check_push(commands, event.cwd)
    if reason:
        return hook_io.pre_tool_decision(event, "ask", reason)
    return hook_io.noop(event)


if __name__ == "__main__":
    sys.exit(hook_io.run(handle, "PreToolUse", __doc__.splitlines()[0], [
        (("--defer-to-profile",), {"action": "store_true",
                                   "help": "stay silent when the active profile config runs this guard"}),
    ]))
