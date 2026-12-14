# Hooks

This page explains what each installed hook does, what you see, how to turn it off, and how to register temporary files for the scratch reminder.

## What the hooks do

Setup installs the Git guard, diagram validator and scratch reminder in your
profile for each selected client. Claude Code also gets the PreCompact snapshot.

A fifth guard runs only in this repository's project and denies edits made
with the client's write tools to generated rule and subagent copies and the
skill symlink trees. [Hooks reference](../hooks/README.md)

In Codex a hook runs only after you review and trust it in `/hooks`, and
again whenever its definition changes. The launcher that adds guard-failure
denials requires a new `/hooks` review, and the guard stays off until you trust it
(unreleased, added after `v1.1.1`).

### Git guard

Before a shell command runs, the Git guard denies recognized `git commit`
and `gh pr create` commands whose messages credit an AI. For a push to the
default branch, or when local Git information leaves the context,
destination or default branch unclear, Claude Code and Antigravity ask you
to confirm, and Codex and Kiro deny the push. A failed local Git query
follows the same approval path (unreleased, added after `v1.1.1`).

Push directly or approve it when asked. Environment variables give no
permission to push to the default branch. If a named remote's default
branch is missing locally, run `git remote set-head <remote> --auto`.

The Git guard also checks recognized commands that skip Git hooks
(unreleased, added after `v1.1.1`). It checks `--no-verify`, `--no-veri`
and `--no-verif` on `git commit`, `push`, `merge`, `pull`, `am` and
`rebase`, `-n` on `commit` and `am`, `core.hooksPath` set through `-c`,
`--config-env` or a `GIT_CONFIG_KEY_<n>` assignment, and `git config`
writes to `core.hooksPath` or removal or renaming of the `core` section.
Claude Code and Antigravity ask you to approve the command. Codex and Kiro
deny it, and you can run it directly. `git push -n` and `git config` reads
keep their existing decisions. The guard checks commands it recognizes.
It does not confine the agent.
[Recognized commands](../hooks/README.md#commands-that-skip-git-hooks)

Run setup again to publish the updated script to your profile.
[Update](../README.md#update)

A related option of the hook installer, `--empty-claude-attribution`, sets
Claude Code's commit and PR `attribution` settings to empty strings only
where they are missing and keeps values you already set. `setup.sh` never
passes it. [Hook installer options](../hooks/README.md#installer)

### When a guard cannot decide

The Git guard and this repository's write guard deny a call they cannot read
or decide (unreleased, added after `v1.1.1`). The denial names the hook, says what failed and tells the agent to
leave the hook installed. If `python3` is missing, put `python3` 3.9 or later
on the client's `PATH` or [turn the hook off](#turn-hooks-off). If a single
call fails, you can run the command directly and report the failure.

An empty command and a command given as a list of words count as readable.
Each guard allows tools outside its scope, including MCP tools with no input.

In the Git guard, a Git query, message-file read or read from standard input
that never completes ends in a denial in all four clients after about 20
seconds.
The deadline starts after Python starts, imports the hook code and parses
its arguments. The denial reason reads
“gonzales-harness: guard_git_policy could not decide (the time limit of 20
seconds was reached). The user can run the command directly and report the
failure. Leave the hook installed.”

- Claude Code 2.1.295 is the minimum for `"onFailure": "block"`, and the
  behavior of older clients with the key is unverified.
- Codex, Kiro and Antigravity have no equivalent setting to deny when the
  client kills the hook process or the hook stalls before Python starts.
  A stall during startup, imports or argument parsing has no denial either,
  because the Git guard has yet to arm its deadline.
- In project scope, Codex, Kiro and Antigravity find the repository with
  `git` and step aside if `git` is missing or refuses.
- In Claude Code, the project copy does not recognize an older profile
  registration until you rerun setup, so both copies decide until then.
- A session opened before the update keeps the previous hook line, without
  the new launcher denials, until you restart it.
- A repeating failure such as missing `python3` denies every shell command
  in that client and every write-tool call in this repository, stopping
  unattended runs.

[Claude Code hooks](https://code.claude.com/docs/en/hooks#block-the-action-when-a-hook-fails) ·
[Hook limits](../hooks/README.md#known-limitations)

### Diagram validator

After a file is written, the diagram validator checks `.drawio` files and HTML
that carries the `diagram-design` signature. Claude Code and Codex return
problems to the agent, Kiro shows a warning, and Antigravity prints the
message to stderr only. The file is already written when a problem is
reported. [Hook decisions by client](../hooks/README.md#decisions-per-client)

### Scratch reminder

When the agent stops, the scratch reminder asks it to keep working if any
registered temporary files still exist. Setup creates no registry, so the
reminder is silent in a default session. [Register temporary files](#register-temporary-files)

With or without a registry, the same hook removes the hooks' own expired
files at each finished turn. It never deletes a registered file.
[Cleanup rules](../hooks/README.md#scratch-registry-stop)

### PreCompact snapshot

Before Claude Code compacts a conversation, this hook saves a record of the
branch, commit and `git status` in a private temporary folder,
`$TMPDIR/gonzales-harness-<uid>/precompact/`, and prints the file's path to
stderr. It keeps the snapshot it just wrote and prunes old snapshot files.
It also prunes a newer snapshot if its folder existed at capture and is
now proven gone. Any Claude Code session of the same account using the
same temporary folder can prune these snapshots at PreCompact. Snapshots
older than 14 days go at the next Stop or PreCompact that uses that folder.
The system may clear its temporary folder sooner.
[Cleanup rules](../hooks/README.md#scratch-registry-stop) · [Verification](verification.md#hooks)

## Turn hooks off

`--no-hooks` skips hooks for that run and leaves installed hooks in place.
Uninstall removes all hooks this installer added for a client, and a cached
hook command does nothing once its entry is gone. Stop sessions sharing the
temporary folder before cleanup, and follow the uninstall cleanup procedure
for shared scripts and temporary files.
[Uninstall](../README.md#uninstall) ·
[Uninstall cleanup and rollback](../hooks/README.md#installer)

- **Kiro and Antigravity.** Both clients document `"enabled": false` to
  turn off one hook. Set it on the hook in the `hooks` array of
  `~/.kiro/hooks/gonzales-harness-profile.json`, or in its `gonzales-harness-*`
  block in `~/.gemini/config/hooks.json`. The installer keeps `false` when
  it runs again, and `--uninstall` still removes the entry. In this
  repository's project, a Git guard you turned off this way stays off when
  you run [`--use-profile-git-guard`](../hooks/README.md#opt-in-leave-the-git-guard-to-the-profile---use-profile-git-guard)
  or go back.
  [Kiro](https://kiro.dev/docs/hooks/) · [Antigravity](https://antigravity.google/docs/hooks)
- **Codex.** Codex documents that `/hooks` can disable one hook without
  removing it and that a hook awaiting trust is skipped.
  [Codex hook controls](https://learn.chatgpt.com/docs/hooks#review-and-trust-hooks)
- **Claude Code.** Claude Code documents no way to disable one hook while
  keeping it configured. Set `"disableAllHooks": true` in a settings file
  such as `~/.claude/settings.json` to turn off user, project, local and
  plugin hooks, not only the ones installed here, along with any custom status line and
  file suggestion command. A higher-priority setting of `false` takes
  precedence. When you set it in your own settings, Claude Code still runs
  hooks set by your organization, Agent SDK hooks and hooks from plugins
  your organization requires.
  [Claude Code hooks](https://code.claude.com/docs/en/hooks#disable-or-remove-hooks) · [Settings reference](https://code.claude.com/docs/en/settings-reference#disableallhooks)

## Register temporary files

The scratch reminder checks paths registered for the current session. To use it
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
registry. At each finished turn, Stop in Claude Code, Codex, Kiro and
Antigravity refreshes the current registry and reports each set of remaining
paths once. It removes snapshot files and other sessions' registries past
the 14-day limit, and other sessions' warning markers of any age whose
registry is gone. The system may
clear its temporary folder sooner. For immediate cleanup, the launcher can
remove its registry and adjacent `<registry>.warned-*` files after the session
closes. Pruning removes only regular files you own with names the hooks write
in folders that pass the safety checks, leaving symlinks, FIFOs, folders and
other names in place. [Cleanup rules and folder checks](../hooks/README.md#scratch-registry-stop)
