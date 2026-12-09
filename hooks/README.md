# Hooks reference

This reference explains how hooks are installed, how they return decisions, and how they read the scratch registry. [Short guide](../docs/hooks.md)

Hook script sources for Claude Code, Codex, Kiro and Google Antigravity.
Python 3.9+ standard library only. After skills, guidelines and subagents,
`setup.sh` calls `hooks/install_hooks.py --per-client` once for all selected
clients in the profile. Use `--no-hooks` to skip this part.

| Path | Role |
|---|---|
| `lib/hook_io.py` | Parses each client's stdin (`--client` flag) into one event (`file_paths` list, Codex `apply_patch` included) and renders decisions in each client's own format. Also holds the profile layout shared with the installer, and the temporary-folder layout, file-name patterns, private-folder checks and pruning used by Stop, PreCompact and the uninstall cleanup |
| `scripts/guard_git_policy.py` | Checks supported shell commands before execution. Blocks AI attribution in commit and PR messages and requests confirmation or denies a recognized push to the default branch or an unknown destination |
| `scripts/guard_canonical_sources.py` | `PreToolUse` (write): project scope only; blocks edits in generated rule and subagent copies and the skill symlink trees |
| `scripts/validate_diagram_output.py` | `PostToolUse` (write): runs `validate-drawio.sh` on `.drawio` files and diagram-design `self_check.py` on HTML that carries the design-system signature |
| `scripts/precompact_snapshot.py` | `PreCompact` in Claude Code saves a snapshot to `$TMPDIR/gonzales-harness-<uid>/precompact/` and prunes other snapshot files by age or when a recorded folder is proven gone |
| `scripts/check_scratch_cleanup.py` | `Stop` in all four clients warns once if registered scratch files remain, prunes registries and snapshot files by age, and removes warning markers whose registries are gone |
| `templates/ub-mode-post-edit.json` | Opt-in, per-project quality-gate example; never installed |
| `install_hooks.py` | Installs, updates and removes managed entries (profile or `--project`) |

## Verification status

The Git guard in Claude Code and Codex and the scratch reminder in Claude Code were Observed with a mock API. Hooks in Kiro and Antigravity are Installed (installer tests), with session checks Pending. [Verification status](../docs/verification.md#hooks)

Pruning and uninstall cleanup are Installed (hook tests). Pruning in
client sessions is Pending. [Hook checks](../docs/verification.md#hooks)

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
  run refuses before writing anything, so another program's files are never
  overwritten. An `installed.json` of any other shape (another program's file,
  an empty `clients`, an unknown client or hook list) is refused with its
  path in install, uninstall and `--dry-run` alike, and keeps its bytes.
  Byte-identical copies are adopted, for example after a first run stopped
  before writing `installed.json`. Uninstall without `installed.json`
  removes only byte-identical copies.
  To move a profile installation, uninstall its clients using the original
  `--scripts-dir` before installing them in the new directory. Shared client
  settings files can remain as empty JSON objects after uninstall.
- **Uninstall cleanup.** After the last profile client is successfully uninstalled
  from the account's home in the user database with the default scripts
  directory, the installer removes the hooks' files under
  `gonzales-harness-<uid>/` in the current temporary folder, and the folder
  itself when nothing else is in it. It keeps other entries, including an
  unsafe `precompact/` subfolder. Cleanup is skipped in these cases:
  - A client's profile hook file still names the scratch reminder or the
    PreCompact hook, or a profile hook file cannot be read. A default
    uninstall can leave hooks from a custom scripts directory registered,
    so use the same `--scripts-dir` you used to install them.
  - The uninstall runs with `HOME` set to another folder or with another
    `--home`. Either one selects another profile.

  After uninstalling from another profile or scripts directory, or when the
  hooks used a different temporary folder, delete
  `${TMPDIR:-/tmp}/gonzales-harness-$(id -u)/` by hand, with the `TMPDIR` the
  hooks ran with. Cleanup and deletion by hand both remove the hooks' files
  at any age. That includes files still in use by a session of the same
  account that runs from another profile, such as a test profile, with that
  temporary folder. The installer reports an unsafe or unreadable top folder
  as unchanged on stdout. It reports entries it cannot inspect or remove on
  stderr. The uninstall keeps its exit code.
- **Managed entries.** The installer recognizes them only through schema fields.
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
    they still have the same device and inode. A folder another process
    replaced is kept and reported when its device or inode differs. A
    folder another process created first or filled with files is kept
    without a report. See [Known limitations](#known-limitations).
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
  reported. Temporary-file cleanup starts after the last client is
  successfully uninstalled. Rerun the uninstall to finish interrupted
  cleanup, even after `installed.json` is gone.
- **`--per-client`** (used once by `setup.sh` in a real run and in
  `--dry-run`): the shared scripts are planned and published once, first.
  Each client's file is planned and published on its own: a refused client
  is printed as `refused [<client>]: …` and skipped, and a publish failure
  restores only that client. `installed.json` lists only the clients that
  succeeded, and no other client depends on them. If none succeeds, the
  scripts are rolled back too. Exit code 2 when any client failed. Without
  the flag, the run stays all or nothing.
- **`--dry-run`.** Prints one line per managed file and a line for the
  temporary folder when uninstall cleanup applies and the folder exists.
  The cleanup line can list up to 20 names of entries that would stay.
  File contents stay private. An entry that cannot be inspected is
  reported as one that would stay.
- **`--empty-claude-attribution`:** sets `attribution.commit` and
  `attribution.pr` to `""` only where they are missing. It reports, and
  keeps, values the user already set. Uninstall does not touch them.
  `setup.sh` leaves Claude Code's own `attribution` setting as it is
  because it never passes this flag.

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

**Claude Code** is the only client where the project copy steps aside.
Observed with a mock API. [Verification status](../docs/verification.md#hooks)

The project copy stays silent only when all of these hold:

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
- Kiro and Antigravity hooks are Installed (installer tests), with activation Pending.
  [Verification status](../docs/verification.md#hooks)

Execution of both trusted Git guards was Observed in Codex with a mock API.
Both are Installed in Kiro and Antigravity (installer tests), with combined
execution and feedback Pending. [Verification status](../docs/verification.md#hooks)

The deferral check reads the default scripts folder only. With a custom
`--scripts-dir`, the project copy keeps deciding.

#### Opt-in: leave the Git guard to the profile (`--use-profile-git-guard`)

The files committed in this repository are the **portable** configuration:
they carry their own Git guard, so a clone works for someone who never
ran the profile installer. Keep them that way in version control.

For a project whose every user has the profile hooks installed, a local
re-provisioning removes the duplicate guard, so each selected client
registers the Git guard only once. Profile-only activation was Observed
with a mock API in Claude Code and Codex. This mode is Installed in Kiro
and Antigravity (installer tests), with a session check Pending. [Verification status](../docs/verification.md#hooks)

```bash
python3 hooks/install_hooks.py --client claude --client codex   # profile, first
python3 hooks/install_hooks.py --project . --client claude --client codex --use-profile-git-guard
python3 hooks/install_hooks.py --project . --client claude --client codex   # back to portable
```

- Only the selected clients change. In their project file, this
  installer's own `guard_git_policy` entry is removed and the project-only
  hooks (`guard_canonical_sources`) stay. Third-party entries and the
  profile files are not touched.
- The committed project files carry an enabled Git guard, and the opt-in
  removes it. In Kiro and Antigravity, setting `"enabled": false` on a
  project guard records your local choice in that entry. The opt-in keeps
  it disabled in place, and the next portable run keeps it disabled. No other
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
  profile install a requirement for everyone who uses the clone; a user
  without it has no Git guard in that project. A `--project` run without
  the flag restores the portable files byte for byte.
- `setup.sh` never edits project files; this step is always explicit.
- Kiro and Antigravity accept the flag. Installed (installer tests), with session behavior Pending.
  [Verification status](../docs/verification.md#hooks)

## Decisions per client

| Situation | Claude Code | Codex | Kiro | Antigravity |
|---|---|---|---|---|
| Deny | JSON `permissionDecision: "deny"` | exit 2 + stderr | exit 2 + stderr | `{"decision": "deny"}` |
| Push to default branch, or unknown context or destination | `ask` | deny (Codex does not support `ask` yet) | deny using exit 2, including on older V3 versions | `force_ask` (plain `ask` would honor a cached "Always Allow") |
| `PostToolUse` problem | `{"decision": "block", "reason"}` | `{"decision": "block", "reason"}` | exit 1 + stderr (shown as a warning; the tool already ran) | `{}`; message on stderr only |
| Scratch reminder (`Stop`) | `decision: block`, guarded by `stop_hook_active` | same, guarded by `stop_hook_active` | `decision: block` with a reason on exit 0, bounded by the warn-once marker | `decision: continue`, guarded by `continuationActive` |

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

The scratch reminder checks paths in the current session's registry, which you
can create with `check_scratch_cleanup.py --new-registry` and pass to the hook by setting
`GONZALES_SCRATCH_REGISTRY` to its path. [Register temporary files](../docs/hooks.md#register-temporary-files)

Without `GONZALES_SCRATCH_REGISTRY`, the hook reads
`${TMPDIR:-/tmp}/gonzales-harness-<uid>/scratch-<session_id>`. Antigravity
supplies this ID as `conversationId`. Register paths this way only when
the shell knows the session ID. A session with no registered paths gets
no reminder.

The folder and the registry are ignored, with a note on stderr, when any of
these holds:

- they are symlinks;
- they belong to another user;
- the folder is not a directory or the registry is not a regular file;
- the folder grants group or other permissions.

The "already warned" marker is created with
`O_CREAT | O_EXCL | O_NOFOLLOW`.

At each finished turn, Stop in Claude Code, Codex, Kiro and Antigravity
refreshes the registry it read, if present: it sets the registry's
modification time to now, so an active registry does not expire. It keeps
this session's registries (the default name and, if set, the one in
`GONZALES_SCRATCH_REGISTRY`) and their markers.
It removes other registries past the 14-day limit and markers of any age
whose registry entry is gone. Stop removes snapshots and unfinished snapshot
files by age, using the same 14-day limit. Stop does not prune on a Stop-hook
continuation or when the folder or registry fails its checks.

After saving a snapshot, PreCompact in Claude Code keeps the new file and
prunes other snapshot files past 14 days. It checks a newer snapshot's
recorded repository (or working folder outside Git) only if that folder
was present when the snapshot was saved. It removes the snapshot if the
path is missing and its parent still exists as a directory. Snapshots
without confirmation that the folder was present expire by age. A dangling
symlink at the recorded path counts as an existing entry. A snapshot that
confirmed a Git worktree's presence can go at the next PreCompact after the
worktree is removed. That run must use the same account and temporary folder.
The system may clear its temporary folder sooner.

Pruning removes only regular files you own with names the hooks write in
folders that pass the checks above, leaving symlinks, FIFOs, folders and other
names in place.

## Known limitations

- **Temporary files:**
  - PreCompact in Claude Code can remove a snapshot whose recorded folder
    is on a drive that is not mounted, when the drive's mount point folder
    still exists.
  - PreCompact judges a recorded folder from the file system that the
    compacting session sees. A temporary folder shared by one account
    across machines, containers or chroots can lose snapshots of
    repositories that exist only in the other view.
  - A stalled network mount can hold PreCompact until its timeout. The
    snapshot is already saved and compaction can still proceed.
  - After 14 days without a finished turn, another session's Stop can
    remove the idle session's registry. Appending a path later starts a
    new one.
  - Each hook sees only `gonzales-harness-<uid>/` in the temporary
    folder it uses.
  - Session IDs containing `.warned-` followed by 32 hexadecimal
    characters are unsupported: another session's Stop treats that registry
    as a warning marker and removes it at once, so its leftovers are never
    reported.
- On file systems that reuse inode numbers, installer rollback can remove an empty
  folder that another process recreated.
- **Codex:**
  - In Codex a hook runs only after you review and trust it in `/hooks`, and
    again whenever its definition changes. Codex documents a new review after
    a script change only for hooks bundled in a plugin. The hooks installed
    here are entries in `~/.codex/hooks.json` and, in this repository's
    project, `.codex/hooks.json`, not plugin hooks, and the Codex
    documentation does not say that editing their scripts asks for a new
    review.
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
    scratch reminder records each reminder before requesting that turn.
    Installed by the automated tests. Effect in a Kiro session is Pending.
    [Agent Stop](https://kiro.dev/docs/hooks/types/#agent-stop) ·
    [Verification status](../docs/verification.md#hooks)
  - No per-OS command field is documented. The commands use POSIX shell
    syntax (`python3`, `$(git rev-parse …)`). On Windows they need a POSIX shell.
- **Antigravity:**
  - `PostToolUse` returns `{}`. Nothing promises that its feedback reaches
    the model, so diagram problems are only printed to stderr.
    Whether feedback reaches the model is Pending. [Verification status](../docs/verification.md#hooks)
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
  - It does not inspect PR tools outside the shell (MCP or client PR
    tools), `eval`, editor-composed messages, or scripts that run git
    internally.
  - Attribution means either:
    - a `Co-Authored-By` trailer whose full display name identifies an AI
      product or model, or whose address identifies a known bot (for example
      `noreply@anthropic.com`, `codex@openai.com` or
      `…+Copilot@users.noreply.github.com`); or
    - a line that starts with `Generated with|by|using <AI product or model>`, emoji
      prefixes included.
  - Human co-authors are allowed at any domain, including `@anthropic.com`,
    `@openai.com`, `noreply@<other domain>` and GitHub privacy addresses.
    The same words inside prose are allowed.
- **`guard_canonical_sources`:** checks write and edit tools, not shell
  redirections or `sed -i`.
- **`validate_diagram_output`:**
  - Validators run only from trusted places: `--skills-dir`, the `skills/`
    folder next to the hook's own `hooks/` folder, and the client's profile
    skill folder. They never run from the project being edited, and no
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
