# Deterministic hooks (Phase 2)

Canonical hook scripts for Claude Code, Codex, Kiro and Google Antigravity.
Python 3.9+ standard library only. After skills, guidelines and subagents,
`setup.sh` calls `hooks/install_hooks.py --per-client` once for all selected
clients in profile scope. Use `--no-hooks` to skip this layer.

| Path | Role |
|---|---|
| `lib/hook_io.py` | Parses each client's stdin (`--client` flag) into one event (`file_paths` list, Codex `apply_patch` included) and renders decisions in each client's own format. Also holds the profile layout shared with the installer |
| `scripts/guard_git_policy.py` | Checks supported shell commands before execution. Blocks AI attribution in commit and PR messages and requests confirmation or denies a recognized push to the default branch or an unknown destination |
| `scripts/guard_canonical_sources.py` | `PreToolUse` (write): project scope only; blocks edits in generated rule projections, generated subagent trees and the skill symlink trees |
| `scripts/validate_diagram_output.py` | `PostToolUse` (write): runs `validate-drawio.sh` on `.drawio` files and diagram-design `self_check.py` on HTML that carries the design-system signature |
| `scripts/precompact_snapshot.py` | `PreCompact` (Claude Code): saves a snapshot to `$TMPDIR/gonzales-harness-<uid>/precompact/` |
| `scripts/check_scratch_cleanup.py` | `Stop`: warns once if registered scratch files remain |
| `templates/ub-mode-post-edit.json` | Opt-in, per-project quality-gate example; never installed |
| `install_hooks.py` | Installs, updates and removes managed entries (profile or `--project`) |

## Verification status

Each client separates three claims: discovery, activation and verified
effect. Anything not listed as observed is still pending.

| Client | Observed | Pending |
|---|---|---|
| Claude Code 2.1.334 | At `b6adab6`, a headless session loaded the installed profile hooks and the project's `.claude/settings.json` in a temporary `HOME`. For a `git commit --dry-run` with an AI trailer, `--include-hook-events` showed two `PreToolUse:Bash` invocations. The project copy deferred to the profile, and the local Messages API mock received the reason for one denial. The Stop check is described below. | Interactive sessions and hooks beyond these two cases. |
| Codex CLI 0.173.0 | At `b6adab6`, app-server `hooks/list` reported 5 enabled hooks (3 profile, 2 project) awaiting trust in a disposable profile and project. Reviewing the profile's Git guard in `/hooks` changed it to `trusted`. The other four kept their `untrusted` status. In `codex exec`, the trusted guard denied a `git commit --dry-run` with an AI trailer and the local Responses API mock received its reason. | Execution of the remaining four hooks. |
| Kiro CLI V3 | At `469a03f`, `kiro-cli 2.37.0` started a V3 ACP session with the hooks installed in a disposable profile and project. The client requested an access token. Without credentials, the server advertised no `_kiro/hooks/list` method and the session updates did not identify any managed hook. | Discovery, activation and effect in a session that exposes hooks. |
| Antigravity | Not measured. | Discovery, activation and effect, including whether `PostToolUse` output reaches the model. |

At `81a4646`, Claude Code 2.1.334 also ran the profile's Stop hook with a
launcher-created scratch registry. In a headless session, the local mock
received the registered file's path once. The client invoked Stop a second
time and finished the turn.

At `e2ee96a`, `setup.sh` installed the profile guards in a temporary home.
In an empty Git project, each client denied a `git commit --dry-run` carrying
an AI trailer. In a second project with both registrations, Claude Code
reported two `PreToolUse:Bash` invocations and delivered one denial. In
Codex, `hooks/list` confirmed trust for both Git guards. A temporary
`python3` launcher recorded each guard's path before executing it, and the
local Responses API received one denial. When only the profile Git guard
was trusted, the same probe recorded only the profile script and received
the same denial.

Automated tests (`tests/test_hooks.py`) check the following, in temporary
profiles and repositories:

- the stdin and stdout shapes that each vendor's documentation describes;
- the installer.

Where the documentation is silent, the tests encode the shape adopted here,
and the limitations below say so.

## Installer

```bash
tmp_home=$(mktemp -d) && physical_home=$(cd "$tmp_home" && pwd -P) &&
  python3 hooks/install_hooks.py --client all --home "$physical_home" --dry-run
rmdir "$tmp_home"
python3 hooks/install_hooks.py --client claude --client codex [--empty-claude-attribution]
python3 hooks/install_hooks.py --client all --uninstall
python3 hooks/install_hooks.py --client all --project .   # this repository's project hooks
```

- **Order:** profile scope publishes `lib/` and `scripts/` to
  `~/.local/share/gonzales-harness/hooks/` (`--scripts-dir` overrides it)
  **before** registering them. It lists the registered clients in `installed.json`
  to recognize an earlier installation and remove shared scripts when the last
  client is uninstalled.
  A published script that differs from `hooks/` is replaced only when
  `installed.json` in that folder has the exact shape every version of
  this installer wrote: `{"clients": {...}}` with at least one known
  client, each mapped to its own list of profile hook names. Otherwise the
  run refuses before writing anything, so another tool's files are never
  overwritten. An `installed.json` of any other shape (another tool's file,
  an empty `clients`, an unknown client or hook list) is refused with its
  path in install, uninstall and `--dry-run` alike, and keeps its bytes.
  Byte-identical copies are adopted. Uninstall without `installed.json`
  removes only byte-identical copies.
  To move a profile installation, uninstall its clients using the original
  `--scripts-dir` before installing them in the new directory. Shared client
  settings files can remain as empty JSON objects after uninstall.
- **Ownership:** a managed entry is recognized only through schema fields.
  Anything else, including a lookalike, is a third-party entry and is kept.
  - Claude Code and Codex: a handler is managed only when all of these match
    what the installer generates for that client and scope:
    - its event;
    - its group `matcher`;
    - `type: "command"`;
    - the exact `command`: the generated launcher (see "Generated commands"),
      or the exact command line that earlier versions, up to `de880b3`,
      generated. Install replaces those older lines, and uninstall removes
      them.
  - Antigravity: only the known keys (`gonzales-harness-guard-git-policy`
    and the others generated here).
    - Unknown keys that share the prefix are kept.
    - A known key that holds something the installer did not generate is a
      collision, and the run refuses.
  - Kiro: the dedicated file `gonzales-harness-profile.json`. If it holds a
    hook name the installer does not generate, or is not `version: v1`, the
    run refuses.
- **Preservation:** an Antigravity or Kiro hook the user disabled
  (`"enabled": false`) stays disabled.
- **Malformed entries.** Claude and Codex groups accept an omitted, `null`
  or string `matcher`. A command handler requires a string `command`, and a
  Kiro hook requires a string `name`. For an invalid entry, the installer
  reports the file path and preserves its bytes. With `--per-client` it
  continues with the other clients.
- **Before writing:** every target is read and validated. The run refuses
  (exit code 2, nothing written) on any of these:
  - malformed JSON or duplicate keys;
  - a symlink in any existing folder above a target, including everything
    above `--home` and `--scripts-dir`, or a symlinked target;
  - a hard link or a non-regular file;
  - a change in a folder that is not writable and searchable, or below an
    ancestor that cannot be traversed (checked in `--dry-run` as well).
- **Publishing:** each changed file is written to a temporary file in the
  same folder and synced. Its stat and bytes are then compared with what
  was read, and only after that does `os.replace` run. Unchanged targets
  are checked again in the same pass, so a file edited during the run
  stops it. Unchanged files keep their `mtime`. Updates keep the existing
  mode. New configurations and libraries use `0644` and hook scripts use
  `0755`, both restricted by the process umask.
- **Rollback, best effort:** when publishing fails (a refusal or an
  `OSError`), every target this run touched is rolled back independently,
  newest first.
  - A file is restored or removed only if it still has exactly the bytes
    and identity this run published.
  - A file someone changed afterwards is left as is and reported.
  - Folders are removed only if this run created them, they are empty, and
    they are still the same folder (same device and inode). A folder that
    another process created or replaced is kept and reported.
  - Every conflict is listed in the error, and the exit code is 2.
  - This narrows the window but cannot exclude every race with a process
    that edits the same files at the same moment.
- **Signals.** An inherited ignored SIGHUP stays ignored, including under
  `nohup`. A handled SIGINT, SIGTERM or SIGHUP while publishing removes the run's
  temporary file, rolls back like a failure (signals are ignored while
  restoring) and exits with 128 + the signal number. Each `mkdir`, temp
  file creation, `os.replace` and `unlink` is booked together with the
  record rollback needs; a signal that arrives inside that short window is
  raised right after it, so no change goes untracked. Anywhere else,
  including while waiting before a publish, the signal is raised at once.
  A file someone edited after this run published it is left as is and
  reported.
- **`--per-client`** (used by `setup.sh`): the shared scripts are planned and
  published once, first. Each client's file is planned and published on its
  own: a refused client is printed as `refused [<client>]: …` and skipped, a
  publish failure restores only that client, and `installed.json` lists only
  the clients that succeeded. If none succeeds, the scripts are rolled back
  too. Exit code 2 when any client failed. Without the flag, the run stays
  all or nothing.
- **`--dry-run`:** prints one line per managed file and never the file
  contents.
- **`--empty-claude-attribution`:** sets `attribution.commit` and
  `attribution.pr` to `""` only where they are missing. It reports, and
  keeps, values the user already set. Uninstall does not touch them.

| Client | Profile file | Project file in this repo |
|---|---|---|
| Claude Code | `~/.claude/settings.json` | `.claude/settings.json` |
| Codex | `~/.codex/hooks.json` | `.codex/hooks.json` |
| Kiro (CLI V3) | `~/.kiro/hooks/gonzales-harness-profile.json` | `.kiro/hooks/gonzales-harness-project.json` |
| Antigravity | `~/.gemini/config/hooks.json` | `.agents/hooks.json` |

### Generated commands

Each POSIX `sh` launcher first checks its registration in the client's
hook file. Its ASCII marker identifies the client, event and script path
even when a directory name needs quoting.

- **Normal case:** if the entry is registered and the hook script and `lib/hook_io.py` are both
  readable, the launcher runs `python3 -B <script> --client <client>`.
- **Active but damaged install:** if a registered script or its library
  is missing or unreadable, or reading the hook file fails, the launcher prints a
  diagnostic to stderr:
  - it names the hook and the hook file;
  - for a profile hook, it says to re-run `hooks/install_hooks.py` or use
    `--uninstall`;
  - for a project hook, it says to restore `hooks/` or use `--project .
    --uninstall`.

  After the diagnostic, the `PreToolUse` guards still deny (Claude Code JSON
  deny, Antigravity `deny`, exit 2 elsewhere). The other hooks return the
  client's no-op output, so a broken `Stop`, `PostToolUse` or `PreCompact`
  hook never blocks or loops.
- **No longer declared:** when an uninstall or checkout removes the hook
  file or its registration, the cached launcher returns the client's no-op
  output. Other clients can continue using the same installed scripts.

Changing these commands needs a new `/hooks` trust review in Codex.

### Project hooks and the "one decision" rule

The project files register `guard_canonical_sources` and `guard_git_policy`.
With a profile install, both scopes register `guard_git_policy`. The project
copy runs with `--defer-to-profile`. In Codex, trust is reviewed per entry.

**Claude Code** is the only client where the project copy steps aside. A
real headless session showed both copies invoked and exactly one effective
decision (see the status table above). The project copy stays silent only
when all of these hold:

- Claude Code's active user settings, `$CLAUDE_CONFIG_DIR/settings.json` (or
  `~/.claude/settings.json` when that variable is unset), register the
  guard under `PreToolUse` / `Bash` with `type: "command"` and the exact
  generated launcher;
- that launcher points at that same settings file;
- `disableAllHooks` is not `true`;
- both published files, the script and `lib/hook_io.py`, are readable.

A settings file that merely exists, an entry that is incomplete or
ambiguous, or `installed.json` alone keeps the project copy deciding.

**Codex, Kiro and Antigravity:** the project copy always decides, because
no hook can prove that the profile copy is active:

- Codex needs a `/hooks` trust review that cannot be checked from a hook;
- Kiro and Antigravity have no observed activation.

With both guards trusted, the Codex headless probe above executed both and
returned one denial to the model for the tested command. Kiro and
Antigravity still need a session measurement of execution and combined
feedback with both registrations.

The deferral check reads the default scripts folder only. With a custom
`--scripts-dir`, the project copy keeps deciding.

#### Opt-in: leave the Git guard to the profile (`--use-profile-git-guard`)

The files committed in this repository are the **portable** configuration:
they carry their own Git guard, so a checkout works for someone who never
ran the profile installer. Keep them that way in version control.

For a project whose every user has the profile hooks installed, a local
re-provisioning removes the duplicate guard, so each selected client
registers the Git guard only once. At `3ba15c3`, headless Claude Code
2.1.334 and Codex CLI 0.173.0 each ran the installed profile Git guard
once and delivered one denial for the test commit. Codex used a trusted
profile entry. Kiro and Antigravity still need a session measurement.

```bash
python3 hooks/install_hooks.py --client claude --client codex   # profile, first
python3 hooks/install_hooks.py --project . --client claude --client codex --use-profile-git-guard
python3 hooks/install_hooks.py --project . --client claude --client codex   # back to portable
```

- Only the selected clients change. In their project file, this
  installer's own `guard_git_policy` entry is removed and the project-only
  hooks (`guard_canonical_sources`) stay. Third-party entries and the
  profile files are not touched.
- Canonical vs. explicitly disabled entries: the canonical project files
  carry an enabled Git guard, and the opt-in removes it. In Kiro and
  Antigravity, a project guard you set to `"enabled": false` is a choice,
  not part of the canonical file: the opt-in keeps it in place, still
  disabled (inert), and the next portable run keeps it disabled. No other
  file records that choice. Claude Code and Codex have no `enabled` field.
- Before writing anything, including in `--dry-run`, the run refuses unless
  `$HOME`'s profile file for each selected client registers the Git guard
  exactly as the profile installer generates it at the default scripts
  folder, not disabled (`disableAllHooks` in Claude Code, `"enabled": false`
  in Kiro and Antigravity), in the file the client reads (`CLAUDE_CONFIG_DIR`
  and `CODEX_HOME`, when set, must point at `~/.claude` and `~/.codex`), with
  the script and `lib/hook_io.py` readable.
- Codex still runs a profile hook only after its own `/hooks` trust review.
  The installer prints that reminder and never trusts anything.
- The mode rewrites the project files in place. Committing them makes the
  profile install a requirement for everyone who uses the checkout; a user
  without it has no Git guard in that project. A `--project` run without
  the flag restores the portable files byte for byte.
- `setup.sh` never edits project files; this step is always explicit.
- Kiro and Antigravity accept the flag, and the files are checked offline;
  their session behavior is not measured.

## Decisions per client

| Situation | Claude Code | Codex | Kiro | Antigravity |
|---|---|---|---|---|
| Deny | JSON `permissionDecision: "deny"` | exit 2 + stderr | exit 2 + stderr | `{"decision": "deny"}` |
| Push to default branch, or unknown context or destination | `ask` | deny (Codex does not support `ask` yet) | deny using exit 2 across supported V3 versions | `force_ask` (plain `ask` would honor a cached "Always Allow") |
| `PostToolUse` problem | `{"decision": "block", "reason"}` | `{"decision": "block", "reason"}` | exit 1 + stderr (shown as a warning; the tool already ran) | `{}`; message on stderr only |
| `Stop` reminder | `decision: block`, guarded by `stop_hook_active` | same, guarded by `stop_hook_active` | `decision: block` with a reason on exit 0, bounded by the warn-once marker | `decision: continue`, guarded by `continuationActive` |

No environment variable authorizes a push to the default branch. The user
pushes, or approves the push, directly.

### How the push context and destination are resolved (local only)

The hook reads only local Git metadata. It never contacts a remote and never
runs or evaluates the user's command.

- **Reading the command line:** a small lexer splits it into simple
  commands. It is not a shell interpreter.
  - It handles quotes, backslashes, comments, line continuations, control
    operators and redirections (`2>&1`, `>file` and `&>` are not
    arguments).
  - It handles heredocs and here-strings: their text becomes the command's
    stdin.
  - It recognizes leading `NAME=value` assignments with a literal variable
    name and a quoted or unquoted value. With `env`, it reads these
    assignments after shell quote removal.
  - In command arguments and redirection targets, the lexer checks simple
    commands inside command and process substitutions.
  - Commands after `if`, `then`, `elif`, `else`, `do`, `while`, `until`,
    `{` and `!` are recognized.
  - Ordinary argument text, such as a quoted message passed to `printf`,
    stays an argument. The lexer skips comments.
- **Dynamic words:** each word records whether the shell would expand it at
  run time: `$VAR`, `${...}`, `$(...)`, backquotes, process substitutions,
  or an unquoted glob.
  - A push whose remote, refspec or option is dynamic fails safe (ask,
    `force_ask` or deny).
  - So does a command that mentions git or gh but cannot be parsed.
  - Literal words, quoted or not, keep their normal decision.
- **Working directory:** the payload's `cwd`.
  - In a sequential list of foreground commands, the guard follows a
    literal `cd <path>` when resolving a later push or a relative `-F`
    message file.
  - Each command substitution, process substitution and literal `sh -c`
    starts in the caller's directory. A `cd` inside it applies only there.
  - These make the context unknown: `cd` with a dynamic word or `-`,
    `pushd`/`popd`, a `cd` once a subshell or command group has appeared, a
    `GIT_DIR`-like environment prefix, and `env` with options.
  - An unknown context fails safe for a push. For a commit, a relative or
    dynamic `-F` file in an unknown location asks.
- **Repository:**
  - `git -C`, `-c`, `--git-dir`, `--work-tree`, `--namespace` and
    `--config-env` are replayed, in their original order, on the read-only
    queries (`config`, `symbolic-ref`, `show-ref`). When a local branch
    lookup fails, the guard reports that the destination is unknown.
  - Other global options, such as `--exec-path`, are never replayed.
- **Remote:** as in git, an explicit `<repository>` argument wins over
  `--repo`. Then come `branch.<b>.pushRemote`, `remote.pushDefault`,
  `branch.<b>.remote`, and finally `origin`.
- **Refspecs:** explicit refspecs first, then `remote.<remote>.push`, then
  `push.default`:
  - `nothing`: no branch is pushed.
  - `current`: the current branch.
  - `upstream` or `tracking`: the upstream branch.
  - `simple`: both the current and the upstream branch names are checked.
  - `matching`: every branch (fail safe).
- **Fail safe:** a matching (`:`) or wildcard refspec, `--all`, `--mirror`,
  a detached HEAD without a refspec, and an unknown `push.default` all lead
  to "ask" or "deny".
- **Default branch:** read only from `refs/remotes/<remote>/HEAD`. If it is
  missing, which also covers pushes to a URL, the push is not allowed
  silently. The user can run `git remote set-head <remote> --auto`.

## Scratch registry (Stop)

The Stop reminder checks paths registered for the current session. To use it
with the profile installation, create a private registry and pass its path to
one client process. For example, launch Claude Code from the same shell:

```sh
scratch_hook="$HOME/.local/share/gonzales-harness/hooks/scripts/check_scratch_cleanup.py"
registry=$(python3 -B "$scratch_hook" --new-registry) &&
  GONZALES_SCRATCH_REGISTRY="$registry" claude
```

The same convention works when the launcher passes the variable to both
the hook and the agent's shell. The installed guidelines tell the agent to
append one absolute scratch path per line. Each launch gets its own
registry. At Stop, the hook reports each set of remaining paths once.
After the session closes, the launcher can remove its registry and any
adjacent `<registry>.warned-*` files.

Without the launcher variable, the hook reads
`${TMPDIR:-/tmp}/gonzales-harness-<uid>/scratch-<session_id>`. Antigravity
supplies this ID as `conversationId`. Register paths this way only when
the shell knows the session ID. A session with no registered paths gets
no reminder.

The folder and the registry are ignored, with a note on stderr, when any of
these holds:

- they are symlinks;
- they belong to another user;
- the folder grants group or other permissions.

The "already warned" marker is created with
`O_CREAT | O_EXCL | O_NOFOLLOW`.

## Known limitations

- **Codex:**
  - Hooks run only after review and trust in `/hooks`, and every change to
    a hook definition or script needs a new review.
  - `.codex/hooks.json` loads only in trusted projects.
  - The installer writes to `<home>/.codex` and does not read
    `$CODEX_HOME`.
- **Kiro (CLI V3):**
  - The hooks recognize the built-in tool names `execute_bash`,
    `execute_pwsh`, `fs_write`, `fs_append`, `str_replace` and
    `delete_file`, plus the `shell` and `write` aliases. The installer
    registers the category matchers `shell` and `write`.
  - The CLI V3 reference specifies that `PreToolUse` exit 2 blocks the call.
    Other non-zero codes display a warning and let it proceed. CLI 3.4.0
    introduced a structured `ask` that keeps the usual permission prompt.
    The guard uses exit 2 so older V3 versions enforce the policy as well.
    [Pre Tool Use](https://kiro.dev/docs/hooks/types/#pre-tool-use)
  - For `Stop`, the CLI V3 reference specifies that `decision: "block"`
    with a `reason` on stdout and exit 0 starts another agent turn. The
    scratch hook records each reminder before requesting that turn. Its
    effect in a Kiro session is pending. [Agent Stop](https://kiro.dev/docs/hooks/types/#agent-stop)
  - No per-OS command field is documented. Commands are POSIX (`python3`,
    `$(git rev-parse …)`), and Windows without a POSIX shell is unsupported.
- **Antigravity:**
  - `PostToolUse` returns `{}`. Nothing promises that its feedback reaches
    the model, so diagram problems are only printed to stderr.
  - The write-tool names in the matcher come from the docs plus earlier
    releases.
- **`guard_git_policy`:**
  - Shell analysis covers simple assignments and command positions.
    Extended assignments, expansions inside heredoc bodies or parameter
    and arithmetic expressions, `case` patterns and dynamic child-shell
    programs fall outside that coverage. The guard can miss a command in
    those contexts.
  - Directory tracking assumes sequential foreground execution.
    Pipelines and background jobs can give the shell a different working
    directory from the one used for the guard's local Git and message-file
    lookups.
  - It reads only the effective message: `git commit -m/--message`,
    `--trailer` (with `:` or Git's `=` separator), `-F/--file` (a heredoc or
    here-string fed to `-F -` included, a relative file after a literal
    `cd`), and
    `gh pr create --title/--body/--body-file`.
  - It does not inspect PR tools outside the shell (MCP or harness PR
    tools), `eval`, editor-composed messages, or scripts that run git
    internally.
  - Attribution means either:
    - a `Co-Authored-By` trailer whose full display name identifies an AI
      product or model, or whose address identifies a known bot (for example
      `noreply@anthropic.com`, `codex@openai.com` or
      `…+Copilot@users.noreply.github.com`); or
    - a line that starts with `Generated with|by|using <AI tool>`, emoji
      prefixes included.
  - Human co-authors are allowed at any domain, including `@anthropic.com`,
    `@openai.com`, `noreply@<other domain>` and GitHub privacy addresses.
    The same words inside prose are allowed.
- **`guard_canonical_sources`:** checks write and edit tools, not shell
  redirections or `sed -i`.
- **`validate_diagram_output`:**
  - Validators run only from trusted places: `--skills-dir`, the `skills/`
    folder next to the hook's own `hooks/` folder, and the client's profile
    skill folder. They never run from the workspace being edited, and no
    environment variable can redirect them.
  - Each validator runs from its own folder with the diagram's absolute
    path. `self_check.py`, which imports only the standard library, runs
    with `python -I`. `validate-drawio.sh` feeds its program to
    `python3 -I -`, so modules in the current folder are never imported.
  - Registration happens only here; `SKILL.md` frontmatter declares no
    hook, so the validators never run twice.
  - The HTML signature combines four parts:
    - the Geist Mono Google Fonts link;
    - an inline `<svg>`;
    - the full paper/ink/muted/accent palette;
    - a template mark: brand accent, `eyebrow` class or `data-motion-root`.

    It matches every bundled template and example (the gallery
    `index.html` excepted) and rejects ordinary pages that share only some
    of these tokens.
