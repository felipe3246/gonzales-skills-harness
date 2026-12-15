# Hooks reference

This reference explains how hooks are installed, how they return decisions, and how they read the scratch registry. [Short guide](../docs/hooks.md)

Hook script sources for Claude Code, Codex, Kiro and Google Antigravity.
Python 3.9+ standard library only. After skills, guidelines and subagents,
`setup.sh` calls `hooks/install_hooks.py --per-client` once for all selected
clients in the profile. Use `--no-hooks` to skip this part and leave installed
hooks in place.

| Path | Role |
|---|---|
| `lib/hook_io.py` | Parses each client's stdin (`--client` flag) into one event (`file_paths` list, Codex `apply_patch` included) and renders decisions in each client's own format. Also holds the profile layout shared with the installer, and the temporary-folder layout, file-name patterns, private-folder checks and pruning used by Stop, PreCompact and the uninstall cleanup |
| `scripts/guard_git_policy.py` | Checks supported shell commands before execution. Blocks AI attribution in commit and PR messages and requests confirmation or denies a recognized push to the default branch, a push to an unknown destination, or a recognized command that skips Git hooks. It denies when it cannot decide. |
| `scripts/guard_canonical_sources.py` | Checks write calls in project scope and blocks edits in generated rule and subagent copies and the skill symlink trees. It denies when it cannot decide. |
| `scripts/validate_diagram_output.py` | `PostToolUse` (write): runs `validate-drawio.sh` on `.drawio` files and diagram-design `self_check.py` on HTML that carries the design-system signature |
| `scripts/precompact_snapshot.py` | `PreCompact` in Claude Code saves a snapshot to `$TMPDIR/gonzales-harness-<uid>/precompact/` and prunes other snapshot files by age or when a recorded folder is proven gone |
| `scripts/check_scratch_cleanup.py` | `Stop` in all four clients warns once if registered scratch files remain, prunes registries and snapshot files by age, and removes warning markers whose registries are gone |
| `templates/ub-mode-post-edit.json` | Opt-in, per-project quality-gate example; never installed |
| `install_hooks.py` | Installs, updates and removes managed entries (profile or `--project`) |

## Verification status

The hook tests exercise pruning, uninstall cleanup and the registrations
written for each client. Headless Claude Code and Codex runs also exercised
the Git guard with a local model API fixture. [Hook checks](../docs/verification.md#hooks)

## Installer

Before uninstalling, stop sessions sharing the hooks' temporary folder,
including sessions in other clients and profiles under the same account.

```bash
tmp_home=$(mktemp -d) && physical_home=$(cd "$tmp_home" && pwd -P) &&
  python3 hooks/install_hooks.py --client all --home "$physical_home" --dry-run
rmdir "$tmp_home"
python3 hooks/install_hooks.py --client claude --client codex [--empty-claude-attribution]
python3 hooks/install_hooks.py --client all --uninstall
python3 hooks/install_hooks.py --client all --project .   # this repository's project hooks
```

- **Order and script storage.** Profile scope publishes `lib/` and `scripts/`
  to `~/.local/share/gonzales-harness/hooks/` (`--scripts-dir` overrides it)
  **before** registering them. The installer keeps accumulated client
  registrations in `installed.json` in the scripts folder. It uses this
  record to recognize earlier installations and remove the shared scripts
  once the last registered client is uninstalled.
  A published script that differs from `hooks/` is replaced only when
  `installed.json` in that folder has the exact shape every version of
  this installer wrote, `{"clients": {...}}` with at least one known
  client mapped to its own list of profile hook names. Otherwise the
  run refuses before writing anything, so another program's files are never
  overwritten. An `installed.json` of any other shape (another program's file,
  an empty `clients`, an unknown client or hook list) is refused with its
  path in install, uninstall and `--dry-run` alike, and keeps its bytes.
  Byte-identical copies are adopted, for example after a first run stopped
  before writing `installed.json`. Uninstall without `installed.json`
  removes only byte-identical copies. Leave the scripts folder in place while
  hook entries remain registered.
  To move a profile installation, uninstall its clients using the original
  `--scripts-dir` before installing them in the new directory. Shared client
  settings files can remain as empty JSON objects after uninstall.
- **Uninstall cleanup.** Installed scripts under
  `~/.local/share/gonzales-harness/hooks` (or `--scripts-dir`) are distinct
  from runtime temporary files under `${TMPDIR:-/tmp}/gonzales-harness-<uid>/`.
  Sessions running under the same account and `TMPDIR` can share that temporary
  folder across clients and profiles, including test profiles.

  Automatic temporary-file cleanup runs only when all of these conditions hold.

  - The final profile client uninstall succeeds with exit code 0, with no
    refused or failed client, rollback or interruption, and removes
    `installed.json` (or `installed.json` is already absent).
  - The target profile resolves to the account's home directory in the user
    database, so running with `HOME` or `--home` set to another profile skips
    cleanup.
  - The uninstall uses the default scripts directory
    `~/.local/share/gonzales-harness/hooks`, not a custom `--scripts-dir` and
    not `--project`.
  - No client's profile hook file still names `check_scratch_cleanup.py` or
    `precompact_snapshot.py`, and every existing profile hook file is a
    readable regular file. An unreadable or non-regular profile hook file
    prevents cleanup.

  When automatic cleanup runs, it inspects only `gonzales-harness-<uid>/` in
  the current `TMPDIR` and removes eligible regular hook files you own (scratch
  registries, warning markers, snapshots and unfinished snapshot temp files) at
  any age. That can delete files still used by another session of the same
  account running from another profile with that `TMPDIR`. It removes
  `precompact/` and `gonzales-harness-<uid>/` only when empty. It leaves
  unknown entries, symlinks, non-regular files, files owned by another user,
  occupied directories and unsafe paths (such as a symlinked or group- or
  world-accessible folder or `precompact/` subfolder) in place. The installer
  reports an unsafe or unreadable top folder as unchanged on stdout and reports
  entries it cannot inspect or remove on stderr while keeping exit code 0.

  After a partial, refused or interrupted uninstall, or when using a custom
  profile or scripts directory, identify the original registration and
  script location first. Check which `TMPDIR` the sessions used. Uninstall
  can only clean the temporary directory it sees when it runs. Resolve any
  refusal and repeat `--uninstall` with the matching `--scripts-dir`,
  `--home` and temporary directory. A retry against the account home with
  the default scripts directory can finish interrupted temporary-file cleanup
  even after `installed.json` is gone. If manual cleanup is still necessary, do
  not remove the whole folder blindly. Confirm the exact `TMPDIR` location,
  verify that you own each file, and confirm that no session from any profile
  or client still uses it. Remove only the specific disposable hook files,
  leave symlinks, unknown entries and data used by other sessions in place, and
  remove a directory only when verified empty.
- **Managed entries.** The installer recognizes them only through schema fields.
  Anything else, including a lookalike, is a third-party entry and is kept.
  - Claude Code and Codex: a handler is managed only when all of these match
    what the installer generates for that client and scope:
    - its event;
    - its group `matcher`;
    - `type: "command"`;
    - the exact `command` from the current launcher, the simple line generated
      through `de880b3`, or the launcher generated at `e944e1c`. Install
      replaces the older lines, and uninstall removes them.

    `onFailure` is not one of these fields: a handler is recognized with or
    without it.
  - Antigravity: only the known keys (`gonzales-harness-guard-git-policy`
    and the others generated here).
    - Unknown keys that share the prefix are kept.
    - A known key must hold generated commands from one of those three
      generations. The run refuses a collision at that key.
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
- **Rollback, best effort.** In default mode, the selected clients, shared
  scripts and `installed.json` are planned together before any write. When
  publishing fails with a refusal or an `OSError`, every target this run
  touched is rolled back independently, newest first.
  - A file is restored or removed only if it still has exactly the bytes
    and identity this run published.
  - A change detected after publication is left as is and reported.
  - Folders are removed only if this run created them, they are empty, and
    they still have the same device and inode. A folder another process
    replaced is kept and reported when its device or inode differs. A
    folder another process created first or filled with files is kept
    without a report. See [Known limitations](#known-limitations).
  - Every conflict is listed in the error, and the exit code is 2.
  - This narrows the window but cannot exclude every race with a process
    that edits the same files at the same moment.
- **Signals and interruptions.** An inherited ignored `SIGHUP` stays ignored,
  including under `nohup`. A handled `SIGINT`, `SIGTERM` or `SIGHUP` while
  publishing removes the run's temporary file, rolls back every target touched
  so far while ignoring signals, and exits with 128 plus the signal number.
  Each `mkdir`, temp file creation, `os.replace` and `unlink` is booked
  together with the record rollback needs, and a signal arriving inside that
  short window is raised right after it so no change goes untracked. Anywhere
  else, including while waiting before a publish, the signal is raised at once.
  `SIGKILL` or power loss bypasses rollback and can leave partial state.
  A hidden `.<file>.*.tmp` beside a destination can contain configuration
  data. Rerunning the command leaves that file in place.
- **`--per-client`.** Used once by `setup.sh` in a real run and in `--dry-run`.
  Planning skips a refused client and prints `refused [<client>]: …`.
  Installation publishes shared scripts once before the accepted client
  files. A local publish failure triggers rollback for that client alone
  while the other selected clients continue. The direct command exits 2
  when any client fails. If no client succeeds, the
  shared script changes from that run are rolled back too. A failure while
  publishing the shared scripts, a finalization error while updating
  `installed.json` or removing shared scripts on uninstall, or a handled
  termination signal triggers wider best-effort rollback across every target
  this run touched, subject to the rollback limits above.
  On a fresh install, a refused client gains no
  registration. On a repeat run after an earlier successful install, a client
  that is refused or fails keeps its previous entry alongside clients that
  succeeded in this run. Use the command's exit status and stderr diagnostics
  to judge the result of the latest run. Without `--per-client`, the run plans
  and publishes every selected target together.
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
| Kiro | `~/.kiro/hooks/gonzales-harness-profile.json` | `.kiro/hooks/gonzales-harness-project.json` |
| Antigravity | `~/.gemini/config/hooks.json` | `.agents/hooks.json` |

### Generated commands

Each POSIX `sh` launcher first checks its registration in the client's
hook file. Its ASCII marker identifies the client, event and script path
even when a directory name needs quoting.

- **Normal case.** If the entry is registered and the script and
  `lib/hook_io.py` are readable, `PostToolUse`, `PreCompact` and `Stop`
  use `exec python3 -B <script> --client <client>`. A `PreToolUse` guard
  runs `python3` as a child, forwards its output on status 0, and also
  passes through status 2 and the child's stderr in Codex and Kiro.
- **Guard that cannot decide.** Status 127 gets the reason
  `could not run because python3 was not found on the PATH of this client`.
  Other unexpected statuses get
  `could not decide (python3 stopped before the hook decided)`.
  The launcher captures the child's stdout and discards it on failure so
  Claude Code receives a single JSON denial. Claude Code documents plain-text
  stdout as success. Only the Claude Code `PreToolUse` handlers carry
  `"onFailure": "block"`, which also blocks when the hook times out or
  fails to start. The key requires Claude Code 2.1.295 or later. Behavior
  with the key on an older client is unverified.
  [Claude Code hooks](https://code.claude.com/docs/en/hooks#block-the-action-when-a-hook-fails) ·
  [Exit code output](https://code.claude.com/docs/en/hooks#exit-code-output)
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

In project scope, the Codex, Kiro and Antigravity launchers use `git` to
find the repository and step aside if `git` is missing or refuses.

A session opened before the update keeps the previous line, without the
new launcher denials, until it restarts.
A `python3` that exits 0 with empty output is read as an allow in Claude Code,
Codex and Kiro because the script uses that response when it allows a call.
Antigravity denies it. The launcher forwards non-empty output on status 0
unchecked in all four clients, and client handling of output other than a
decision is unverified.
Exit 127 alone gets the missing-interpreter reason.
Any status other than 0 or 127 gets the stopped-interpreter reason, except
status 2 in Codex and Kiro. A substitute `python3` that asks for command-line
tools and exits with an unexpected status gets the stopped-interpreter reason.
In Codex and Kiro, status 2 from an interpreter that stopped before running
the script is indistinguishable from the script's denial, and its stderr
supplies the reason.

Changing these commands needs a new `/hooks` trust review in Codex, and the
guard stays off until that review.

### Project hooks and the "one decision" rule

The project files register `guard_canonical_sources` and `guard_git_policy`.
With a profile install, both scopes register `guard_git_policy`. The project
copy runs with `--defer-to-profile`. In Codex, trust is reviewed per entry.

**Claude Code** is the only client where the project copy steps aside.
A headless test exercised this path with a mock API. [Hook checks](../docs/verification.md#hooks)

The project copy defers a readable shell call only when all of these hold:

- Claude Code's active user settings, `$CLAUDE_CONFIG_DIR/settings.json` (or
  `~/.claude/settings.json` when that variable is unset), register the
  guard under `PreToolUse` / `Bash` with `type: "command"` and the exact
  generated launcher and `"onFailure": "block"`;
- that launcher points at that same settings file;
- `disableAllHooks` is not `true`;
- both published files, the script and `lib/hook_io.py`, are readable.

A settings file that merely exists, an entry that is incomplete or
ambiguous, or `installed.json` alone keeps the project copy deciding.

In Claude Code, both copies decide until setup runs again to refresh an
older profile registration the project copy cannot recognize.
Even when every deferral condition holds, the project copy denies a call
it cannot read or decide, so Claude Code can receive two denials.

**Codex, Kiro and Antigravity:** the project copy always decides, because
no hook can prove that the profile copy is active:

- Codex needs a `/hooks` trust review that cannot be checked from a hook;
- in Kiro and Antigravity the installer can inspect the registrations on disk.

In a Codex session backed by a mock API, both trusted Git guards ran.
[Hook checks](../docs/verification.md#hooks)

The deferral check reads the default scripts folder only. With a custom
`--scripts-dir`, the project copy keeps deciding.

#### Opt-in: leave the Git guard to the profile (`--use-profile-git-guard`)

The files committed in this repository are the **portable** configuration:
they carry their own Git guard, so a clone works for someone who never
ran the profile installer. Keep them that way in version control.

For a project whose every user has the profile hooks installed, a local
re-provisioning removes the duplicate guard, so each selected client
registers the Git guard only once. [Profile-only guard checks](../docs/verification.md#hooks)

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
  in Kiro and Antigravity), with `"onFailure": "block"` in Claude Code,
  in the file the client reads (`CLAUDE_CONFIG_DIR` and `CODEX_HOME`, when
  set, must point at `~/.claude` and `~/.codex`), with the script and
  `lib/hook_io.py` readable.
- Codex still runs a profile hook only after its own `/hooks` trust review.
  The installer prints that reminder and never trusts anything.
- The mode rewrites the project files in place. Committing them makes the
  profile install a requirement for everyone who uses the clone; a user
  without it has no Git guard in that project. A `--project` run without
  the flag restores the portable files byte for byte.
- `setup.sh` never edits project files; this step is always explicit.
- For Kiro and Antigravity the installer tests compare the resulting registrations.
  [Verification status](../docs/verification.md#hooks)

## Decisions per client

| Situation | Claude Code | Codex | Kiro | Antigravity |
|---|---|---|---|---|
| Deny | JSON `permissionDecision: "deny"` | exit 2 + stderr | exit 2 + stderr | `{"decision": "deny"}` |
| Guard cannot decide | JSON `permissionDecision: "deny"` with reason on stdout and exit 0 | exit 2 with reason on stderr | exit 2 with reason on stderr | JSON `decision: "deny"` with reason on stdout and exit 0 |
| Push to default branch, unknown context or destination, or a command that skips Git hooks | `ask` | deny (Codex does not support `ask` yet) | deny using exit 2 | `force_ask` (plain `ask` would honor a cached "Always Allow") |
| `PostToolUse` problem | `{"decision": "block", "reason"}` | `{"decision": "block", "reason"}` | exit 1 + stderr (shown as a warning; the tool already ran) | `{}`; message on stderr only |
| Scratch reminder (`Stop`) | `decision: block`, guarded by `stop_hook_active` | same, guarded by `stop_hook_active` | `decision: block` with a reason on exit 0, bounded by the warn-once marker | `decision: continue`, guarded by `continuationActive` |

- Both guards deny empty stdin, invalid JSON or a JSON value other than an
  object, a missing or non-string tool name, and exceptions while deciding.
  Both guards also deny when `python3` is missing or stops as described under
  [Generated commands](#generated-commands).
- The Git guard denies a shell call with non-object input or no readable
  command and allows write tools. An empty command and a command given as a
  list of words both count as readable.
- The write guard denies a write call with non-object input or no readable
  path and allows shell tools.
- Each guard allows tools outside its scope, including MCP tools with no input.
- The Git guard has one 20-second decision deadline within its registered
  30-second timeout. It starts in `hook_io.run` after the interpreter starts,
  imports the code and parses its arguments. It covers stdin, parsing,
  message-file reads and local Git queries. Each query gets the time left
  with a 0.05-second floor and 0.5 seconds of slack for the alarm to fire.
- A failed local Git query follows the `ask` path. A query still running
  when the deadline expires ends in a deadline denial. Git queries capture
  stdout and stderr with `capture_output=True` so a surviving child cannot
  hold open the script's stdout pipe, which the launcher reads to end-of-file.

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
  - Each command substitution, process substitution and recognized literal
    child shell (such as `sh -c`) starts in the caller's directory. A `cd`
    inside it applies only there.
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
- **Fail safe.** A matching (`:`) or wildcard refspec, `--all`, `--mirror`,
  a detached HEAD without a refspec, an unknown `push.default`, and a
  failed local Git query all lead to the same `ask` path.
- **Default branch.** The guard reads only `refs/remotes/<remote>/HEAD`.
  If that reference is missing for a named remote, the guard takes the
  `ask` path and suggests `git remote set-head <remote> --auto`. A bare
  folder name is read as a remote name and gets the same suggestion. For a
  remote given as a URL, an absolute path, or a path starting with `./` or
  `../`, the lookup fails with the same decision and the reason
  `the destination of this git push cannot be determined (a local git query failed)`.

### Commands that skip Git hooks

| Command form | Decision |
|---|---|
| `--no-verify`, `--no-veri` or `--no-verif` on `git commit`, `push`, `merge`, `pull`, `am` or `rebase` | ask |
| `-n` on `git commit` or `git am`, alone or in a group before the first short option that takes a value | ask |
| `-n` on `git push`, `--no-verify-signatures`, `git commit -uno`, `git commit -m -n` | unchanged |
| `git -c core.hooksPath=<value> …`, `git --config-env=core.hooksPath=<name> …` (also with a space after `--config-env`), or a `GIT_CONFIG_KEY_<n>=core.hooksPath` assignment before the command | ask |
| `git config` writing `core.hooksPath` in any scope or file through `set`, `unset`, `--add`, `--replace-all`, `--unset`, `--unset-all`, or the key followed by a value | ask |
| `git config` removing the `core` section or renaming a section from or to `core`, in option or subcommand form ([limits](#known-limitations)) | ask |
| `git config` reads through `get`, `list`, `--get*`, `-l` or the key alone | unchanged |

The guard matches whole option words for the six subcommands in the first row.
It skips values consumed by known options and stops looking for flags
at `--`. In a short option group, a required value takes the rest of the word
or the next word. An optional value takes only the rest of the word.

| Subcommand | Short options with required values | Short options with optional attached values |
|---|---|---|
| `commit` | `mFCct` | `uS` |
| `am` | `Cp` | `S` |
| `push` | `o` | |
| `merge` | `sXmF` | `S` |
| `pull` | `sXo` | `Srj` |
| `rebase` | `CxsX` | `Sr` |

Git 2.54.0 rejects both abbreviations on `merge` and `pull` as ambiguous,
and the guard asks for approval for those forms too. The scan treats
`-U` on `git commit` as a flag, so an `n` after it in a group asks for
approval for a command Git rejects because `-U` takes a number.
[Git option syntax](https://git-scm.com/docs/gitcli) · [Git commit](https://git-scm.com/docs/git-commit)

In `git config`, `--` ends option parsing and leaves the rest as operands.
A recognized subcommand takes precedence over the first action option.
With neither, one operand reads and two or more operands write. The guard
skips values of `-f` and `-t`, including in short option groups, and of
`--file`, `--blob`, `--type`, `--default`, `--comment` and `--value`
before counting operands. It compares keys and section names
case-insensitively and asks about writes whose key or section name comes
from a shell expansion. For `-c` and `--config-env`, the guard
matches the literal key before the first `=`, even when the value comes from
an expansion. For `GIT_CONFIG_KEY_<n>` it compares the assignment's value
to the key. [Git config](https://git-scm.com/docs/git-config)

The guard checks these forms through `env`, `sudo`, leading assignments,
literal programs given to `sh`, `bash`, `zsh`, `dash` or `ksh` with exactly
`-c` or `-lc`, and command substitutions. It keeps assignments before `git`
that follow an `env` option with a value.
A recognized literal child shell inherits the command's prefix. A command
substitution runs before its own command's prefix applies.

The Git guard denies unreadable commands before checking profile deferral
and returns for deferred commands before parsing, so the profile copy
makes the approval decision for those commands. The bypass check reads
the parsed command directly. Attribution denials take precedence. Otherwise
the reason names the option or configuration change and also includes any
push or message-file approval reason.
[Guard failures](../docs/hooks.md#when-a-guard-cannot-decide)

The guard returns `permissionDecision: "ask"` to Claude Code and
`decision: "force_ask"` to Antigravity, both as JSON on stdout with exit 0.
For Codex and Kiro, it exits 2 and writes the reason to stderr with this suffix.
`This hook cannot ask for confirmation, so the action is blocked: the user must run or approve it directly.`

The script supplies the approval reason through the existing registered
commands. Codex's documentation leaves open whether editing the script
behind a `hooks.json` entry requires a new `/hooks` review.
[Generated commands](#generated-commands) · [Codex limits](#known-limitations)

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

- **Guards that cannot decide:**
  - Codex, Kiro and Antigravity have no equivalent to `onFailure`, so a
    hook process that the client kills or that stalls before Python starts
    has no client-side denial. The same limit applies during Python
    startup, hook imports and argument parsing, before `hook_io.run` arms
    the Git guard's deadline.
  - Claude Code 2.1.295 is the minimum for the key, and behavior in an
    older client with that key is unverified.
  - In project scope, Codex, Kiro and Antigravity use `git` to find the
    repository and step aside if `git` is missing or refuses.
  - A repeat failure such as missing `python3` denies every shell command
    in that client and every write-tool call in this repository, stopping
    unattended runs.
  - The guards read fixed keys for commands (`command`, `CommandLine`,
    `cmd`) and paths (`file_path`, `notebook_path`, `path`, `filePath`,
    `Path`, `TargetFile`, `AbsolutePath`, `target_file`, `paths`,
    `file_paths`, or file headers from a Codex patch).
  - A client that moves the command or path to another key or sends
    non-object input now gets a denial on every such call. Those calls
    previously passed unchecked. The Kiro and Antigravity payload shapes
    rest only on vendor documentation and test fixtures.
  - With a `git` shim that never answered, the guard denied after about
    20 seconds on macOS 27.2.1 arm64 with Git 2.54.0. On Python 3.15.2,
    it took 20.048 s for Claude Code (JSON, exit 0) and 20.058 s for
    Codex (exit 2). On Python 3.9.6, it took 20.112 s and 20.111 s in
    those same formats. Kiro, Antigravity, a named pipe and open stdin
    were exercised only with the 1-second test deadline. The repeated alarm
    can add up to a second when a finalizer discards the first alarm.
    [Recorded checks](../docs/verification.md#hooks)
  - The guard does not terminate processes created by the Git subprocess
    it started.
  - A query being started when the deadline expires can keep running
    after the denial.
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
- **Kiro:**
  - The hooks recognize the built-in tool names `execute_bash`,
    `execute_pwsh`, `fs_write`, `fs_append`, `str_replace` and
    `delete_file`, plus the `shell` and `write` aliases. The installer
    registers the category matchers `shell` and `write`.
  - Kiro documents that `PreToolUse` exit 2 blocks the call.
    Other non-zero codes display a warning and let it proceed. The guard
    uses exit 2 when it denies a command.
    [Pre Tool Use](https://kiro.dev/docs/hooks/types/#pre-tool-use)
  - For `Stop`, Kiro documents that `decision: "block"`
    with a `reason` on stdout and exit 0 starts another agent turn. The
    scratch reminder records each reminder before requesting that turn.
    [Agent Stop](https://kiro.dev/docs/hooks/types/#agent-stop) ·
    [Verification status](../docs/verification.md#hooks)
  - No per-OS command field is documented. The commands use POSIX shell
    syntax (`python3`, `$(git rev-parse …)`). On Windows they need a POSIX shell.
- Native Windows Python lacks `signal.SIGALRM` and `signal.setitimer`, so the
  Git guard cannot arm the deadline and denies every call with
  `internal error: AttributeError`. Windows is outside the platforms checked here.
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
    those contexts. The child-shell and function limits below also apply
    to the push and attribution checks.
  - When a later line fails to parse, the fallback looks only for the bare
    word `git` or `gh` followed by white space or the end of the text, so it
    can allow an earlier command with a quoted or path-qualified Git
    executable, or with `git` followed directly by a redirection, that Bash
    runs before reporting the parse error.
  - The guard leaves ANSI-C escapes in `$'…'` undecoded, so an escaped
    hook-skipping option can pass the check.
  - After an assignment or `env` prefix that makes the command context
    opaque, the guard can treat a later `git` argument as a command and ask
    for approval, as in `GIT_DIR=.git echo git commit -n`.
  - Directory tracking assumes sequential foreground execution.
    Pipelines and background jobs can give the shell a different working
    directory from the one used for the guard's local Git and message-file
    lookups.
  - For attribution, it reads only the effective message: `git commit -m/--message`,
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
  - **Commands that skip Git hooks**
    - In Claude Code, a current profile registration makes the project copy
      defer to the profile script, so setup must republish that script to
      give the profile the hook bypass check.
    - With a profile registration from before the launcher change, both
      copies decide and the project copy already applies the new decisions.
      [Project hook deferral](#project-hooks-and-the-one-decision-rule)
    - In a run where nobody can answer, `ask` is a denial.
    - Git aliases, shorter abbreviations and options supplied by a shell
      expansion such as `git commit $FLAGS` fall outside the check.
      That includes abbreviated `git config` actions such as `--remove-s`,
      `--rename-s` and `--unset-a`.
    - Other shells (such as `fish -c`), child shells started with options
      other than exactly `-c` or `-lc` (such as `bash -ec`, `bash -l -c` or
      `zsh -ic`) and bodies defined with the `function name { ...; }` keyword
      form fall outside the check.
    - Unrecognized wrappers such as `timeout`, `xargs`, `sudo -u`, `eval`
      and scripts fall outside the check.
    - The check leaves out `GIT_CONFIG_*` variables exported earlier or set
      in another form, and configuration written separately outside the
      repository.
    - `git config --edit` and edits to `.git/config` or hook files with a
      file tool or shell command fall outside the check.
    - Hook-manager commands and switches such as `pre-commit uninstall`
      and `HUSKY=0` fall outside the check.
    - The guard has no dedicated checks for `git send-pack`, `git update-ref`,
      tag pushes, `gh pr merge` or `gh release create`.
    - The guard checks commands it recognizes. It does not confine the agent.
    - A key supplied by shell expansion in `-c`, `--config-env` or
      `GIT_CONFIG_KEY_<n>` falls outside the check.
    - A `GIT_CONFIG_KEY_<n>` prefix is recognized on `git` or a supported
      literal shell invocation such as `sh -c`. Before any other command,
      such as `make` or a script that runs Git, the prefix falls outside
      the check.
    - An `env` option with a separate value, such as `-u NAME` or `-C DIR`,
      hides a following `sh -c`, its prefix and its inner command from all
      of the guard's checks, including attribution.
    - A lone `git config "$KEY"` counts as a read.
    - A config write with an expanded key asks for approval even when the
      literal text rules out `core.hooksPath`, as in
      `git config "branch.$B.remote" origin`.
    - With `help.autocorrect` set to run corrections, Git can run a
      misspelled subcommand such as `comit` that the guard allows.
    - Git can take `--` as the value of an abbreviated option, so the guard
      allows `git commit --mes -- --no-verify` and asks when `--message`
      is spelled out.
    - The guard allows `-c core.hooksPath=…` after the `clone` subcommand,
      where Git writes the setting into the new clone.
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
