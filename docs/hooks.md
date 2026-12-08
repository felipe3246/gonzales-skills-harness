# Hooks

This page explains what each installed hook does, what you see, and how to turn it off.

The Git guard in Claude Code and Codex and the scratch reminder in Claude Code were Observed with a mock API, and hooks in Kiro and Antigravity are Installed (installer tests), with session checks Pending. [Verification status](verification.md#hooks)

## What the hooks do

Setup installs the Git guard, diagram validator and scratch reminder in each
selected profile. Claude Code also gets the PreCompact snapshot.

A fifth guard runs only in this repository's project and denies edits to
generated rule and subagent copies and the skill symlink trees. [Project hook files](../hooks/README.md)

In Codex a hook runs only after you review and trust it in `/hooks`, and
again whenever its definition changes.

### Git guard

Before a shell command runs, the Git guard denies recognized `git commit`
and `gh pr create` commands whose messages credit an AI. For a push to the
default branch, or when local Git information leaves the context,
destination or default branch unclear, Claude Code and Antigravity ask you
to confirm, and Codex and Kiro deny the push.

Push directly or approve it when asked. Environment variables give no
permission to push to the default branch. If the guard cannot find the
default branch for a named remote, run `git remote set-head <remote> --auto`.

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

### PreCompact snapshot

Before Claude Code compacts a conversation, this hook saves a record of the
branch, commit and `git status` in a private temporary folder. It prints
the path to stderr so you can open the snapshot yourself.

## Turn hooks off

`--no-hooks` only skips installation for that run. Uninstall removes all
hooks this installer added for a client. A cached hook command does nothing
once its entry is gone. [Uninstall](../README.md#uninstall)

- **Kiro and Antigravity.** Both clients document `"enabled": false` to
  turn off one hook. Set it on the hook in the `hooks` array of
  `~/.kiro/hooks/gonzales-harness-profile.json`, or in its `gonzales-harness-*`
  block in `~/.gemini/config/hooks.json`. The installer keeps `false` when
  it runs again, and `--uninstall` still removes the entry. The project Git
  guard keeps this setting when you switch to the profile guard or back.
  The effect in a session is Pending.
  [Kiro](https://kiro.dev/docs/hooks/) · [Antigravity](https://antigravity.google/docs/hooks) · [Pending checks](verification.md#pending-checks)
- **Codex.** Codex documents that `/hooks` can disable one hook without
  removing it and that a hook awaiting trust is skipped.
  [Codex hook controls](https://learn.chatgpt.com/docs/hooks#review-and-trust-hooks)
- **Claude Code.** Claude Code documents no way to disable one hook while
  keeping it configured. Set `"disableAllHooks": true` in a settings file
  such as `~/.claude/settings.json` to turn off user, project, local and
  plugin hooks across the client, along with any custom status line and
  file suggestion command. A higher-priority setting of `false` takes
  precedence. When you set it in your own settings, Claude Code still runs
  hooks set by your organization, Agent SDK hooks and hooks from plugins
  your organization requires.
  [Claude Code hooks](https://code.claude.com/docs/en/hooks#disable-or-remove-hooks) · [Settings reference](https://code.claude.com/docs/en/settings-reference#disableallhooks)

The hook installer option `--empty-claude-attribution` fills in missing Claude Code commit and PR attribution with empty strings. `setup.sh` never passes it.

## Register temporary files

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
