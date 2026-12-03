#!/usr/bin/env python3
"""PreToolUse guard for shell tools: AI attribution trailers and default-branch pushes.

Blocks:
  * `git commit` / `gh pr create` whose message (inline -m/--message, heredoc
    or a readable -F/--file/--body-file file) carries an AI attribution
    trailer (Co-Authored-By naming an AI tool or vendor address, or a
    "Generated with <AI tool>" line). Human co-authors are allowed.
  * `git push` whose real destination is the remote's default branch
    (explicit refspec such as HEAD:main, refs/heads/main, `origin main`,
    --all/--mirror, or the upstream / current branch when no refspec is
    given). Clients with interactive confirmation (claude, antigravity) get
    "ask"; the others get "deny". No environment variable can authorize it.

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

AI_NAME = re.compile(
    r"\b(anthropic|codex|openai|chatgpt|gpt-?\d|antigravity|gemini|kiro|cursor|copilot|"
    r"devin|aider|windsurf|claude[ -]?(code|opus|sonnet|haiku|fable|ai|\d))\b", re.IGNORECASE)
CLAUDE_ALONE = re.compile(r"^\s*claude\s*(<|$)", re.IGNORECASE)
AI_EMAIL = re.compile(r"@(anthropic\.com|openai\.com|cursor\.(com|sh)|anysphere\.\w+)\b",
                      re.IGNORECASE)
AI_BOT_EMAIL = re.compile(r"<(claude|codex|copilot|cursor|gemini|kiro|antigravity)(\[bot\]|-?bot|-?agent)?@",
                          re.IGNORECASE)
# A trailer may start a line, follow a literal "\n" typed inside a quoted -m
# argument, or follow the opening quote of an argument.
TRAILER = re.compile(r"(?:^|(?<=\\n)|(?<=[\s\"'(]))co-authored-by:[ \t]*(.+?)[ \t]*(?=$|\\n|[\"'])",
                     re.IGNORECASE | re.MULTILINE)
GENERATED = re.compile(
    r"generated\s+(with|by|using)\b[^\n]*\b(claude|anthropic|codex|openai|chatgpt|gemini|"
    r"antigravity|kiro|cursor|copilot)\b", re.IGNORECASE)
HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1[^\n]*\n(.*?)\n[ \t]*\2[ \t]*(?=\n|$)",
                     re.DOTALL)
GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path",
                       "--config-env", "--super-prefix"}
PUSH_OPTS_WITH_VALUE = {"--repo", "-o", "--push-option", "--receive-pack", "--exec"}
WRAPPERS = {"command", "builtin", "exec", "nohup", "time", "env", "sudo"}
SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
OPERATORS = {"&&", "||", ";", "|", "&", "|&", ";;", "(", ")", "\n"}
FALLBACK_DEFAULTS = ("main", "master")
PROFILE_MANIFEST = Path.home() / ".local/share/gonzales-harness/hooks/installed.json"


def is_ai_coauthor(value):
    if CLAUDE_ALONE.search(value):
        return True
    return bool(AI_NAME.search(value) or AI_EMAIL.search(value) or AI_BOT_EMAIL.search(value)
                or "noreply@anthropic.com" in value.lower())


def attribution_problems(text):
    problems = []
    for value in TRAILER.findall(text):
        if is_ai_coauthor(value):
            problems.append(f"Co-Authored-By: {value}")
    for match in GENERATED.finditer(text):
        problems.append(match.group(0).strip())
    return problems


def split_commands(text):
    """Tokenize shell text into simple commands (lists of words)."""
    lexer = shlex.shlex(text.replace("\\\n", " "), posix=True, punctuation_chars=";&|()\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    commands, current = [], []
    try:
        for token in lexer:
            if token in OPERATORS or set(token) <= set(";&|()\n"):
                if current:
                    commands.append(current)
                current = []
            else:
                current.append(token)
    except ValueError:
        # Unbalanced quotes: fall back to whitespace split so we still inspect it.
        return [line.split() for line in re.split(r"[;&|\n]+", text) if line.split()]
    if current:
        commands.append(current)
    expanded = []
    for words in commands:
        words = strip_wrappers(words)
        if len(words) >= 3 and Path(words[0]).name in SHELLS and words[1] in ("-c", "-lc"):
            expanded.extend(split_commands(words[2]))
        elif words:
            expanded.append(words)
    return expanded


def strip_wrappers(words):
    index = 0
    while index < len(words):
        word = words[index]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", word):
            index += 1
        elif Path(word).name in WRAPPERS:
            index += 1
            while index < len(words) and words[index].startswith("-"):
                index += 1
        else:
            break
    return words[index:]


def git_subcommand(words):
    """Return (git_dir_override, subcommand, args) for a git invocation, or None."""
    if not words or Path(words[0]).name != "git":
        return None
    index, workdir = 1, None
    while index < len(words) and words[index].startswith("-"):
        word = words[index]
        if word in GIT_OPTS_WITH_VALUE:
            if word == "-C" and index + 1 < len(words):
                workdir = words[index + 1] if workdir is None else os.path.join(workdir, words[index + 1])
            index += 2
        else:
            index += 1
    if index >= len(words):
        return None
    return workdir, words[index], words[index + 1:]


def message_files(args, flags):
    files = []
    for index, word in enumerate(args):
        for flag in flags:
            if word == flag and index + 1 < len(args):
                files.append(args[index + 1])
            elif flag.startswith("--") and word.startswith(flag + "="):
                files.append(word[len(flag) + 1:])
            elif not flag.startswith("--") and word.startswith(flag) and len(word) > len(flag):
                files.append(word[len(flag):])
    return files


def read_text(path, cwd):
    if path == "-":
        return ""
    full = os.path.join(cwd, os.path.expanduser(path))
    try:
        with open(full, encoding="utf-8", errors="replace") as handle:
            return handle.read(1024 * 1024)
    except OSError:
        return ""


def check_attribution(command, cwd):
    sources = []
    wants_check = False
    for words in split_commands(command):
        git = git_subcommand(words)
        if git and git[1] == "commit":
            wants_check = True
            base = os.path.join(cwd, git[0]) if git[0] else cwd
            sources.extend(read_text(f, base) for f in message_files(git[2], ("-F", "--file")))
        elif len(words) >= 3 and Path(words[0]).name == "gh" and words[1:3] == ["pr", "create"]:
            wants_check = True
            sources.extend(read_text(f, cwd) for f in message_files(words[3:], ("-F", "--body-file")))
    if not wants_check:
        return []
    return attribution_problems("\n".join([command] + sources))


def git(cwd, *args, timeout=5):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="true", LC_ALL="C")
    try:
        result = subprocess.run(["git", "-C", cwd] + list(args), capture_output=True, text=True,
                                timeout=timeout, env=env)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


def default_branches(cwd, remote):
    head = git(cwd, "symbolic-ref", "--quiet", "--short", f"refs/remotes/{remote}/HEAD")
    if head.startswith(remote + "/"):
        return {head[len(remote) + 1:]}
    for line in git(cwd, "ls-remote", "--symref", remote, "HEAD").splitlines():
        match = re.match(r"^ref:\s+refs/heads/(\S+)\s+HEAD$", line)
        if match:
            return {match.group(1)}
    return set(FALLBACK_DEFAULTS)


def branch_name(ref, cwd):
    ref = ref.lstrip("+")
    if ref in ("HEAD", "@"):
        ref = git(cwd, "symbolic-ref", "--quiet", "--short", "HEAD") or ref
    if ref.startswith("refs/heads/"):
        return ref[len("refs/heads/"):]
    if ref.startswith("refs/"):
        return ""
    return ref


def push_arguments(args):
    """Split `git push` arguments into (positional words, touches every branch)."""
    positional, everything, index = [], False, 0
    while index < len(args):
        word = args[index]
        if word == "--":
            return positional + args[index + 1:], everything
        if word in ("--all", "--mirror", "--branches"):
            everything = True
        elif word in PUSH_OPTS_WITH_VALUE:
            index += 1
        elif word.startswith("--repo="):
            positional.insert(0, word.split("=", 1)[1])
        elif not word.startswith("-"):
            positional.append(word)
        index += 1
    return positional, everything


def implicit_target(cwd, current):
    """Destination of a push without refspec: the upstream branch, else the current one."""
    merge = git(cwd, "config", f"branch.{current}.merge") if current else ""
    name = branch_name(merge, cwd) if merge else current
    return [name] if name else []


def push_targets(args, cwd):
    """Return (remote, [destination branches], touches_everything)."""
    positional, everything = push_arguments(args)
    current = git(cwd, "symbolic-ref", "--quiet", "--short", "HEAD")
    remote = positional[0] if positional else (
        (git(cwd, "config", f"branch.{current}.remote") if current else "") or "origin")
    refspecs = positional[1:]
    if not refspecs:
        return remote, implicit_target(cwd, current), everything
    targets = []
    for spec in refspecs:
        dst = spec.split(":", 1)[1] if ":" in spec else spec
        name = branch_name(dst, cwd) if dst else ""
        if name:
            targets.append(name)
    return remote, targets, everything


def check_push(command, cwd):
    for words in split_commands(command):
        parsed = git_subcommand(words)
        if not parsed or parsed[1] != "push":
            continue
        workdir = os.path.join(cwd, parsed[0]) if parsed[0] else cwd
        remote, targets, everything = push_targets(parsed[2], workdir)
        defaults = default_branches(workdir, remote)
        hit = sorted(set(targets) & defaults)
        if everything or hit:
            branch = ", ".join(hit) or ", ".join(sorted(defaults))
            return (f"git push to the default branch ({remote} {branch}) requires the user's "
                    "explicit approval; the repository policy forbids agents pushing to it.")
    return ""


def without_heredocs(command):
    return HEREDOC.sub(lambda m: m.group(0).split("\n", 1)[0], command)


def deferred_to_profile(client):
    try:
        data = json.loads(PROFILE_MANIFEST.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    hooks = data.get("clients", {}).get(client, []) if isinstance(data, dict) else []
    return isinstance(hooks, list) and "guard_git_policy" in hooks


def handle(event, args):
    if event.kind != "shell" or (args.defer_to_profile and deferred_to_profile(event.client)):
        return hook_io.noop(event)
    command = event.command
    problems = check_attribution(command, event.cwd)
    if problems:
        return hook_io.pre_tool_decision(event, "deny", (
            "AI attribution is not allowed in commits or pull requests here: "
            + "; ".join(problems) + ". Remove it (human co-authors are fine)."))
    reason = check_push(without_heredocs(command), event.cwd)
    if reason:
        return hook_io.pre_tool_decision(event, "ask", reason)
    return hook_io.noop(event)


if __name__ == "__main__":
    sys.exit(hook_io.run(handle, "PreToolUse", __doc__.splitlines()[0], [
        (("--defer-to-profile",), {"action": "store_true",
                                   "help": "do nothing when the profile install already runs this guard"}),
    ]))
