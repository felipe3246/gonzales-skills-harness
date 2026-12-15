#!/usr/bin/env python3
"""PreToolUse guard for shell tools: AI attribution trailers, default-branch pushes and skipped Git hooks.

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
authorize it. A failed local Git query follows the same path as an unknown
destination. The guard has 20 seconds for the whole decision, including reading
standard input, and denies the call when that deadline expires.

Hook bypass: asks for `--no-verify`, `--no-veri` or `--no-verif` on
`git commit`, `push`, `merge`, `pull`, `am` or `rebase`. Git 2.54.0
rejects both abbreviations on `merge` and `pull` as ambiguous, and the
guard asks for those forms too. It also asks for `-n` on `commit` or
`am`, for `core.hooksPath` set through `-c`, `--config-env` or a
`GIT_CONFIG_KEY_<n>` assignment, and for `git config` writes to
`core.hooksPath` or removal or renaming of the `core` section.
When locating the key, the guard skips values of `-f` and `-t`, including
in short option groups. `git config` reads keep their existing decisions.
The approval decision uses the same client formats as push. Attribution
denials take precedence.

The guard denies a call if it cannot read the input or reach a decision.

Usage: guard_git_policy.py --client claude|codex|kiro|antigravity [--defer-to-profile]
"""
import json
import os
from pathlib import Path
import re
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
# Git also accepts "=" as the trailer separator in `git commit --trailer`.
TRAILER_EQUALS = re.compile(r"^(\s*co-authored-by)\s*=", re.IGNORECASE)
GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path",
                       "--config-env", "--super-prefix", "--list-cmds", "--attr-source"}
# Global options replayed, in their original order, on the read-only queries:
# they select the repository or its configuration. Anything else is dropped
# (never replay options such as --exec-path that choose programs to run).
REPLAYED_GIT_OPTS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"}
PUSH_OPTS_WITH_VALUE = {"-o", "--push-option", "--receive-pack", "--exec"}
GIT_CONTEXT_ENV = re.compile(r"^GIT_(DIR|WORK_TREE|COMMON_DIR|NAMESPACE|CONFIG\w*|INDEX_FILE)=")
WRAPPERS = {"command", "builtin", "exec", "nohup", "time", "env", "sudo"}
ASSIGNMENT_PREFIX = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")
SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
MENTIONS_GIT = re.compile(r"(?:^|[\s;&|(`$])(?:git|gh)(?:\s|$)")
PUSH_MODES = {"nothing", "current", "upstream", "tracking", "simple", "matching"}
DEADLINE_SECONDS = 20


# ---------------------------------------------------------------- shell parsing

class Word(str):
    """A shell word after quote removal.

    dynamic: the shell would expand part of it at run time (parameter, command
    or arithmetic substitution, backquotes, or an unquoted glob), so its real
    value is unknown here. quoted: some part of it was quoted or escaped.
    assignment: the source starts with a literal, unquoted NAME=.
    """

    def __new__(cls, text, dynamic=False, quoted=False, assignment=False):
        word = str.__new__(cls, text)
        word.dynamic = dynamic
        word.quoted = quoted
        word.assignment = assignment
        return word


class ParseError(Exception):
    """The command line is not valid shell syntax for this lexer."""


class Command(object):
    """One simple command with its words, stdin, environment assignments and
    working directory (None when unknown). Its environment prefix may also
    make the Git repository context unknown."""

    def __init__(self, words, stdin="", substitutions=()):
        self.words = words
        self.stdin = stdin
        self.substitutions = substitutions
        self.assignments = []
        self.opaque_context = False
        self.cwd = None


SUBSHELL = Command([Word("__GONZALES_SUBSHELL__")])
META = set(" \t\r\n;&|()<>")
CONTROL_OPERATORS = ("&&", "||", ";;", "|&", ";", "&", "|")
REDIRECTIONS = ("<<<", "<<-", "<<", "<&", "<>", "<", ">>", ">&", ">|", ">")
# Reserved words that may precede a command in a command position, and words
# that only close a compound command. Neither is a command of its own.
COMMAND_PREFIX_WORDS = {"if", "then", "elif", "else", "do", "while", "until", "{", "!"}
CLOSING_WORDS = {"fi", "done", "}", "esac"}


class Lexer(object):
    """Splits a command line into simple commands. It never evaluates words.

    Handles quotes, backslashes, comments, line continuations, control
    operators, redirections (their targets are dropped), heredocs and
    here-strings (their text becomes the command's stdin), and the commands
    inside command and process substitutions (each in its own shell).
    """

    def __init__(self, text):
        self.text = text
        self.i = 0

    def peek(self, offset=0):
        index = self.i + offset
        return self.text[index] if index < len(self.text) else ""

    def startswith(self, token):
        return self.text.startswith(token, self.i)

    # ------------------------------------------------------------ lists

    def parse(self, stop=""):
        """Commands up to the end of input, or up to an unmatched `stop` (")")."""
        commands, words, pending, nested = [], [], [], []
        state = {"stdin": ""}
        parens = 0

        def finish():
            if words or nested:
                command = Command(list(words), state["stdin"], list(nested))
                commands.append(command)
                for item in pending:
                    if item[2] is None:
                        item[2] = command
            del words[:]
            del nested[:]
            state["stdin"] = ""

        while self.i < len(self.text):
            c = self.peek()
            if c in " \t\r":
                self.i += 1
            elif c == "\\" and self.peek(1) == "\n":
                self.i += 2
            elif c == "#":
                end = self.text.find("\n", self.i)
                self.i = len(self.text) if end < 0 else end
            elif c == "\n":
                self.i += 1
                finish()
                self.read_heredoc_bodies(pending)
            elif self.startswith("&>"):
                self.i += 3 if self.startswith("&>>") else 2
                self.read_word(required=True, nested=nested)
            elif c in ";&|":
                operator = next(op for op in CONTROL_OPERATORS if self.startswith(op))
                self.i += len(operator)
                finish()
            elif c == ")" and stop and parens == 0:
                self.i += 1
                finish()
                return commands
            elif c in "()":
                self.i += 1
                parens += 1 if c == "(" else -1
                finish()
                commands.append(SUBSHELL)
            elif self.at_redirection():
                self.read_redirection(state, pending, nested)
            else:
                start = self.i
                word = self.read_word(nested=nested)
                if self.i == start:
                    raise ParseError(f"unexpected character {c!r}")
                if not words and not word.quoted and word in CLOSING_WORDS:
                    continue
                if not words and not word.quoted and word in COMMAND_PREFIX_WORDS:
                    continue
                words.append(word)
        if stop:
            raise ParseError("unterminated command substitution")
        finish()
        self.read_heredoc_bodies(pending)
        return commands

    # ------------------------------------------------------------ redirections

    def at_redirection(self):
        index = self.i
        while index < len(self.text) and self.text[index].isdigit():
            index += 1
        return (index < len(self.text) and self.text[index] in "<>"
                and not self.text.startswith("(", index + 1))

    def read_redirection(self, state, pending, nested):
        while self.peek().isdigit():
            self.i += 1
        operator = next(op for op in REDIRECTIONS if self.startswith(op))
        self.i += len(operator)
        target = self.read_word(required=True, nested=None if operator in ("<<", "<<-") else nested)
        if operator in ("<<", "<<-"):
            pending.append([str(target), operator == "<<-", None, state])
        elif operator == "<<<":
            state["stdin"] = str(target)

    def read_heredoc_bodies(self, pending):
        for delimiter, strip_tabs, command, _state in pending:
            lines = []
            while self.i < len(self.text):
                end = self.text.find("\n", self.i)
                line = self.text[self.i:] if end < 0 else self.text[self.i:end]
                self.i = len(self.text) if end < 0 else end + 1
                if (line.lstrip("\t") if strip_tabs else line) == delimiter:
                    break
                lines.append(line)
            if command is not None:
                command.stdin = "\n".join(lines)
        del pending[:]

    # ------------------------------------------------------------ words

    def skip_blanks(self):
        while self.peek() in (" ", "\t"):
            self.i += 1

    def read_word(self, required=False, nested=None):
        self.skip_blanks()
        start = self.i
        parts, dynamic, quoted = [], False, False
        nested = nested if nested is not None else []
        while self.i < len(self.text):
            c = self.peek()
            if c in "<>" and self.peek(1) == "(":
                parts.append(self.read_child_shell(nested))
                dynamic = True
            elif c in META:
                break
            elif c == "'":
                end = self.text.find("'", self.i + 1)
                if end < 0:
                    raise ParseError("unterminated single quote")
                parts.append(self.text[self.i + 1:end])
                self.i, quoted = end + 1, True
            elif c == '"':
                text, is_dynamic = self.read_double_quoted(nested)
                parts.append(text)
                dynamic, quoted = dynamic or is_dynamic, True
            elif c == "\\" and self.peek(1) == "\n":
                self.i += 2
            elif c == "\\":
                parts.append(self.peek(1))
                self.i, quoted = self.i + 2, True
            elif c == "$" and self.peek(1) == "'":
                parts.append(self.read_ansi_c())
                quoted = True
            elif c in "$`":
                text, is_dynamic = self.read_expansion(nested)
                parts.append(text)
                dynamic = dynamic or is_dynamic
            else:
                dynamic = dynamic or c in "*?["
                parts.append(c)
                self.i += 1
        if required and not parts and not quoted:
            raise ParseError("missing word after a redirection")
        source = self.text[start:self.i].replace("\\\n", "")
        return Word("".join(parts), dynamic, quoted, bool(ASSIGNMENT_PREFIX.match(source)))

    def read_double_quoted(self, nested):
        self.i += 1
        parts, dynamic = [], False
        while self.i < len(self.text):
            c = self.peek()
            if c == '"':
                self.i += 1
                return "".join(parts), dynamic
            if c == "\\" and self.peek(1) in '$`"\\\n':
                parts.append(self.peek(1))
                self.i += 2
            elif c in "$`":
                text, is_dynamic = self.read_expansion(nested)
                parts.append(text)
                dynamic = dynamic or is_dynamic
            else:
                parts.append(c)
                self.i += 1
        raise ParseError("unterminated double quote")

    def read_ansi_c(self):
        start = self.i + 2
        index = start
        while index < len(self.text) and self.text[index] != "'":
            index += 2 if self.text[index] == "\\" else 1
        if index >= len(self.text):
            raise ParseError("unterminated $'...' quote")
        self.i = index + 1
        return self.text[start:index]

    def read_expansion(self, nested):
        """Consume $name, ${...}, $(...), $((...)) or `...`; return (raw text, dynamic)."""
        start = self.i
        if self.peek() == "`":
            end = self.i + 1
            while end < len(self.text) and self.text[end] != "`":
                end += 2 if self.text[end] == "\\" else 1
            if end >= len(self.text):
                raise ParseError("unterminated backquote")
            nested.append(Lexer(self.text[self.i + 1:end]).parse())
            self.i = end + 1
        elif self.startswith("$(("):
            self.i = self.matching(self.i + 3, "(", ")", 2)
        elif self.startswith("$("):
            return self.read_child_shell(nested), True
        elif self.startswith("${"):
            self.i = self.matching(self.i + 2, "{", "}", 1)
        else:
            self.i += 1
            if self.peek().isalpha() or self.peek() == "_":
                while self.peek().isalnum() or self.peek() == "_":
                    self.i += 1
            elif self.peek() and self.peek() in "0123456789@*#?$!-":
                self.i += 1
            else:
                return "$", False
        return self.text[start:self.i], True

    def read_child_shell(self, nested):
        """Keep each $(...), <(...) or >(...) in a separate execution scope."""
        start = self.i
        self.i += 2
        nested.append(self.parse(stop=")"))
        return self.text[start:self.i]

    def matching(self, index, opening, closing, count):
        depth = count
        while index < len(self.text):
            if self.text[index] == opening:
                depth += 1
            elif self.text[index] == closing:
                depth -= 1
                if depth == 0:
                    return index + 1
            index += 1
        raise ParseError(f"unterminated {opening}")


def strip_wrappers(words):
    """Return the command words, whether Git's context may change, and assignments."""
    index, opaque, env_args = 0, False, False
    assignments = []
    while index < len(words):
        word = words[index]
        if word.assignment or (env_args and ASSIGNMENT_PREFIX.match(word)):
            assignments.append(word)
            opaque = opaque or bool(GIT_CONTEXT_ENV.match(word))
            index += 1
        elif Path(word).name in WRAPPERS:
            wrapper = Path(word).name
            env_args = wrapper == "env"
            index += 1
            while index < len(words) and words[index].startswith("-"):
                opaque = opaque or wrapper == "env"
                index += 1
        else:
            break
    rest = words[index:]
    if opaque and rest and Path(rest[0]).name != "git":
        # Wrapper options with values (env -C DIR ...): find the git command itself.
        git_index = next((i for i, word in enumerate(rest) if Path(word).name == "git"), 0)
        assignments.extend(word for word in rest[:git_index] if ASSIGNMENT_PREFIX.match(word))
        rest = rest[git_index:]
    return rest, opaque, assignments


def next_cwd(command, cwd, subshell_seen):
    """Working directory after a `cd`, or None when it cannot be known safely."""
    args = command.words[1:]
    if cwd is None or subshell_seen or len(args) != 1:
        return None
    target = args[0]
    if target.dynamic or target in ("", "-"):
        return None
    if target.startswith("~") and not target.quoted:
        target = os.path.expanduser(target)
    return os.path.normpath(os.path.join(cwd, target))


def commands_in_context(commands, cwd, opaque_context=False, assignments=()):
    """Yield commands with their working directories, following literal `cd` steps.

    Unknown (None) after a dynamic `cd`, `cd -`, pushd/popd, or any `cd` once a
    parenthesized group has been seen. Each substitution and literal `sh -c`
    inherits the caller's directory and leaves its changes in the child shell.
    A literal `sh -c` inherits its command's environment prefix. A substitution
    runs before that prefix applies and inherits only the surrounding assignments."""
    context, subshell_seen = cwd, False
    for command in commands:
        if command is SUBSHELL:
            subshell_seen = True
            continue
        for child in command.substitutions:
            yield from commands_in_context(child, context, opaque_context, assignments)
        words, opaque, own_assignments = strip_wrappers(command.words)
        if not words:
            continue
        command.words = words
        command.cwd = context
        command.assignments = list(assignments) + own_assignments
        command.opaque_context = opaque_context or opaque
        name = Path(words[0]).name
        if name in SHELLS and len(words) >= 3 and words[1] in ("-c", "-lc") and not words[2].dynamic:
            yield from commands_in_context(Lexer(words[2]).parse(), context,
                                           command.opaque_context, command.assignments)
            continue
        yield command
        if name == "cd":
            context = next_cwd(command, context, subshell_seen)
        elif name in ("pushd", "popd"):
            context = None


def parse_shell(text, cwd):
    """Read a command line in its starting directory without executing it."""
    return list(commands_in_context(Lexer(text).parse(), cwd))


class GitCall(object):
    def __init__(self, cwd, global_args, subcommand, args):
        self.cwd = cwd
        self.global_args = global_args
        self.subcommand = subcommand
        self.args = args

    @property
    def workdir(self):
        """Folder for message files: each -C applied to the command's cwd (None if unknown)."""
        folder = self.cwd
        for index, word in enumerate(self.global_args):
            if word == "-C" and index + 1 < len(self.global_args):
                value = self.global_args[index + 1]
                folder = None if folder is None or value.dynamic else os.path.join(folder, value)
        return folder

    @property
    def dynamic(self):
        """Some option or operand is expanded by the shell at run time."""
        return any(getattr(w, "dynamic", False) for w in self.global_args + self.args)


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


def part_of(word, text):
    """A slice of a word keeps its dynamic/quoted flags."""
    return Word(text, getattr(word, "dynamic", False), getattr(word, "quoted", False))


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
            values.append(part_of(word, word.split("=", 1)[1]))
        else:
            value, used_next = short_cluster_value(word, following, short, short_flags_ok)
            if value is not None:
                values.append(value if used_next else part_of(word, value))
            index += 1 if used_next else 0
        index += 1
    return values


def read_message_file(path, workdir, stdin):
    """Message file text, or None when its location cannot be known."""
    if path == "-":
        return stdin
    if path.dynamic or (workdir is None and not os.path.isabs(os.path.expanduser(path))):
        return None
    try:
        with open(os.path.join(workdir or "/", os.path.expanduser(path)), encoding="utf-8",
                  errors="replace") as handle:
            return handle.read(1024 * 1024)
    except OSError:
        return ""


def message_texts(command):
    """Effective commit / PR message texts of one command (None = unknown file)."""
    words = command.words
    call = git_call(words, command.cwd)
    if call and call.subcommand == "commit":
        texts = option_values(call.args, "m", ("--message",), "aensuvq")
        texts += [TRAILER_EQUALS.sub(r"\1:", value)
                  for value in option_values(call.args, "", ("--trailer",))]
        texts += [read_message_file(f, call.workdir, command.stdin)
                  for f in option_values(call.args, "F", ("--file",), "aensuvq")]
        return texts
    if len(words) >= 3 and Path(words[0]).name == "gh" and words[1:3] == ["pr", "create"]:
        args = words[3:]
        texts = option_values(args, "t", ("--title",)) + option_values(args, "b", ("--body",))
        texts += [read_message_file(f, command.cwd, command.stdin)
                  for f in option_values(args, "F", ("--body-file",))]
        return texts
    return []


def check_attribution(commands):
    """(AI attribution problems, reasons a message could not be inspected)."""
    problems, unknown = [], []
    for command in commands:
        for text in message_texts(command):
            if text is None:
                unknown.append("a commit or PR message file cannot be located from the "
                               "command line")
            else:
                problems.extend(attribution_problems(text))
    return problems, unknown


# ---------------------------------------------------------------- push

class Undetermined(Exception):
    """A failed local Git query left the push destination undetermined."""


def git_query(call, *args):
    """Run a local, read-only git query in the command's own context.

    The command's cwd comes first, then its repository-selecting global options
    (-C, -c, --git-dir, --work-tree, ...) in their original order.
    """
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0", LC_ALL="C")
    # Give the alarm time to interrupt subprocess.run before its own timeout.
    timeout = max(0.05, min(DEADLINE_SECONDS, hook_io.time_left())) + 0.5
    try:
        return subprocess.run(["git", "-C", call.cwd] + call.global_args + list(args),
                              capture_output=True, text=True, timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        if hook_io.time_left() <= 0:
            raise hook_io.DeadlineExpired()
        return None
    except OSError:
        return None


def git(call, *args):
    result = git_query(call, *args)
    if result is None or result.returncode not in (0, 1):
        raise Undetermined()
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
        if not explicit_dst:
            result = git_query(call, "show-ref", "--verify", "--quiet", f"refs/heads/{target}")
            if result is None or result.returncode not in (0, 1):
                return Destination(remote, unknown="local branch metadata could not be read")
            if result.returncode == 1:
                continue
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


def check_push(commands):
    """A push with unknown context or destination fails safe."""
    for command in commands:
        call = git_call(command.words, command.cwd or "/")
        if not call or call.subcommand != "push":
            continue
        if command.cwd is None or command.opaque_context:
            problem = ("the working directory or repository of this git push cannot be "
                       "determined from the command line")
        elif call.dynamic:
            problem = ("this git push uses a shell expansion ($VAR, $(...), backquotes or a "
                       "glob), so its remote or destination is unknown")
        else:
            try:
                problem = push_problem(call)
            except Undetermined:
                problem = "the destination of this git push cannot be determined (a local git query failed)"
        if problem:
            return (f"Pushing needs the user's explicit approval: {problem}. Agents must not "
                    "push to the default branch on their own.")
    return ""


# ---------------------------------------------------------------- hook bypass

HOOK_SKIPPING = {
    "commit": (
        {"--file", "--author", "--date", "--message", "--reedit-message", "--reuse-message",
         "--fixup", "--squash", "--trailer", "--template", "--cleanup", "--pathspec-from-file",
         "--unified", "--inter-hunk-context"},
        "mFCct", "uS",
    ),
    "am": (
        {"--quoted-cr", "--whitespace", "--directory", "--exclude", "--include",
         "--patch-format", "--resolvemsg", "--empty"},
        "Cp", "S",
    ),
    "push": (
        {"--repo", "--receive-pack", "--exec", "--push-option", "--recurse-submodules"},
        "o", "",
    ),
    "merge": (
        {"--cleanup", "--strategy", "--strategy-option", "--message", "--file", "--into-name"},
        "sXmF", "S",
    ),
    "pull": (
        {"--cleanup", "--strategy", "--strategy-option", "--upload-pack", "--depth", "--shallow-since",
         "--shallow-exclude", "--deepen", "--refmap", "--server-option", "--negotiation-tip"},
        "sXo", "Srj",
    ),
    "rebase": (
        {"--onto", "--trailer", "--whitespace", "--empty", "--exec", "--strategy", "--strategy-option"},
        "CxsX", "Sr",
    ),
}
SKIPS = "skips the repository's Git hooks"
BYPASS_REASON = "Skipping Git hooks needs the user's explicit approval: {what}."
NO_VERIFY = ("--no-verify", "--no-veri", "--no-verif")
SHORT_N_SKIPS_HOOKS = {"commit", "am"}
ENV_CONFIG_KEY = re.compile(r"(GIT_CONFIG_KEY_\d+)=(.*)", re.DOTALL)
CONFIG_LONG_OPTS_WITH_VALUE = {"--file", "--blob", "--type", "--default", "--comment", "--value"}
CONFIG_SHORT_OPTS_WITH_VALUE = "ft"
CONFIG_READS = {"get", "list", "edit", "-l", "--list", "-e", "--edit"}  # plus any option that starts with --get
CONFIG_KEY_WRITES = {"set", "unset", "--add", "--replace-all", "--unset", "--unset-all"}
CONFIG_SECTION_WRITES = {"remove-section": 1, "--remove-section": 1, "rename-section": 2, "--rename-section": 2}
CONFIG_ACTIONS = CONFIG_READS | CONFIG_KEY_WRITES | set(CONFIG_SECTION_WRITES)
CONFIG_SUBCOMMANDS = {action for action in CONFIG_ACTIONS if not action.startswith("-")}


def short_hook_flags(word, words, required, optional):
    """Read flags before a value-taking option and consume its separate value."""
    for index, option in enumerate(word[1:], start=1):
        if option in optional:
            return word[1:index]
        if option in required:
            if index == len(word) - 1:
                next(words, None)
            return word[1:index]
    return word[1:]


def option_bypass(subcommand, args):
    if subcommand not in HOOK_SKIPPING:
        return ""
    long_values, short_values, optional_values = HOOK_SKIPPING[subcommand]
    words = iter(args)
    for word in words:
        if word == "--":
            break
        if word in NO_VERIFY:
            return f"`{word}` on `git {subcommand}` {SKIPS}"
        if word in long_values:
            next(words, None)
        elif word.startswith("-") and not word.startswith("--"):
            flags = short_hook_flags(word, words, short_values, optional_values)
            if subcommand in SHORT_N_SKIPS_HOOKS and "n" in flags:
                return f"`-n` on `git {subcommand}` {SKIPS}"
    return ""


def override_bypass(assignments, global_args):
    for word in assignments:
        match = ENV_CONFIG_KEY.fullmatch(word)
        if match and match[2].lower() == "core.hookspath":
            return f"`{match[1]}=core.hooksPath` {SKIPS}"
    words = iter(global_args)
    for word in words:
        option, _, setting = word.partition("=")
        if word in GIT_OPTS_WITH_VALUE:
            setting = next(words, "")
        key, equals, _ = setting.partition("=")
        if key.lower() != "core.hookspath":
            continue
        if word == "-c":
            return f"`-c core.hooksPath` {SKIPS}"
        if option == "--config-env" and equals:
            return f"`--config-env=core.hooksPath` {SKIPS}"
    return ""


def config_action(args):
    """Return the effective config action and operands."""
    operands, action = [], ""
    words = iter(args)
    for word in words:
        if word == "--":
            operands.extend(words)
            break
        if word in CONFIG_LONG_OPTS_WITH_VALUE:
            next(words, None)
        elif not word.startswith("-"):
            operands.append(word)
        elif not action and (word in CONFIG_ACTIONS or word.startswith("--get")):
            action = word
        elif not word.startswith("--"):
            short_hook_flags(word, words, CONFIG_SHORT_OPTS_WITH_VALUE, "")
    if operands and operands[0] in CONFIG_SUBCOMMANDS:
        action = operands.pop(0)
    return action, operands


def config_bypass(args):
    action, operands = config_action(args)
    if action in CONFIG_SECTION_WRITES:
        names = operands[:CONFIG_SECTION_WRITES[action]]
        target = "core"
        description = "removing or renaming the `core` section"
    elif action in CONFIG_KEY_WRITES or (not action and len(operands) >= 2):
        names = operands[:1]
        target = "core.hookspath"
        description = "writing `core.hooksPath`"
    else:
        return ""
    for name in names:
        if name.dynamic:
            return ("this `git config` command changes a key or section that a shell expansion produces, "
                    f"and changing `core.hooksPath` {SKIPS}")
        if name.lower() == target:
            return f"`git config` {description} {SKIPS}"
    return ""


def check_hook_bypass(commands):
    for command in commands:
        call = git_call(command.words, command.cwd or "/")
        if not call:
            continue
        what = override_bypass(command.assignments, call.global_args)
        if not what:
            if call.subcommand == "config":
                what = config_bypass(call.args)
            else:
                what = option_bypass(call.subcommand, call.args)
        if what:
            return BYPASS_REASON.format(what=what)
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
            and handler.get("command") == command and handler.get("onFailure") == "block")


def grouped_has(groups, matcher, command):
    """A matcher group for exactly this matcher holds the generated command handler."""
    return isinstance(groups, list) and any(
        isinstance(g, dict) and g.get("matcher") == matcher and isinstance(g.get("hooks"), list)
        and any(is_command_handler(h, command) for h in g["hooks"])
        for g in groups)


def claude_has(doc, matcher, command):
    hooks = doc.get("hooks") if isinstance(doc.get("hooks"), dict) else {}
    return doc.get("disableAllHooks") is not True and grouped_has(hooks.get("PreToolUse"), matcher, command)


def readable(path):
    try:
        with open(path, "rb") as handle:
            handle.read(1)
    except OSError:
        return False
    return path.is_file()


def claude_config_dir():
    """Folder Claude Code reads user settings from: $CLAUDE_CONFIG_DIR, else ~/.claude."""
    configured = os.environ.get("CLAUDE_CONFIG_DIR")
    return Path(configured).expanduser() if configured else Path.home() / ".claude"


def profile_guard_active(client):
    """True when Claude Code's active user settings enable this guard with onFailure "block".

    Only Claude Code defers: a real session showed it invokes both copies and
    honors the profile copy's decision. Kiro, Antigravity and Codex keep the
    project copy deciding (Codex profile hooks also need a /hooks trust review
    that a hook cannot check), so those clients may report two decisions.
    """
    if client != "claude":
        return False
    scripts = Path.home() / hook_io.DEFAULT_SCRIPTS_DIR
    settings = claude_config_dir() / "settings.json"
    doc = load_json(settings)
    published = (scripts / "scripts/guard_git_policy.py", scripts / "lib/hook_io.py")
    if doc is None or not all(readable(path) for path in published):
        return False
    command = hook_io.profile_command(scripts, "guard_git_policy", client, "PreToolUse", settings)
    return claude_has(doc, hook_io.MATCHERS[client]["shell"], command)


# ---------------------------------------------------------------- hook

def handle(event, args):
    if event.kind != "shell":
        return hook_io.noop(event)
    command = hook_io.read_command(event.tool_input) if event.input_ok else None
    if command is None:
        return hook_io.guard_failure(event.client, "guard_git_policy",
                                     "the shell command is missing or not a string")
    if args.defer_to_profile and profile_guard_active(event.client):
        return hook_io.noop(event)
    try:
        commands = parse_shell(command, event.cwd)
    except ParseError as exc:
        if MENTIONS_GIT.search(command):
            return hook_io.pre_tool_decision(event, "ask", (
                f"This command mentions git or gh but could not be parsed ({exc}), so the "
                "commit, PR or push policy cannot be checked."))
        return hook_io.noop(event)
    problems, unknown = check_attribution(commands)
    if problems:
        return hook_io.pre_tool_decision(event, "deny", (
            "AI attribution is not allowed in commits or pull requests here: "
            + "; ".join(problems) + ". Remove it (human co-authors are fine)."))
    reason = check_push(commands)
    if not reason and unknown:
        reason = f"Committing needs the user's explicit approval: {unknown[0]}."
    reason = " ".join(filter(None, (check_hook_bypass(commands), reason)))
    if reason:
        return hook_io.pre_tool_decision(event, "ask", reason)
    return hook_io.noop(event)


def main():
    return hook_io.run(handle, "PreToolUse", __doc__.splitlines()[0], [
        (("--defer-to-profile",), {"action": "store_true",
                                   "help": "defer readable shell calls to an active Claude Code profile guard"}),
    ], fail_closed=True, deadline=DEADLINE_SECONDS)


if __name__ == "__main__":
    sys.exit(main())
