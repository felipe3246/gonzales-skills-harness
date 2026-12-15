# Guidelines

This page explains what the guidelines say, where each client reads them, and how setup edits the file.

## What the guidelines say

`guidelines/AGENTS.md` contains coding principles intended for every session. It
covers five principles: thinking before coding, simplicity, surgical changes
and goal-driven execution, each with a short Wrong/Right example, and
cleaning up temporary work. It is the source of the short
`ub-mode` contract and its inheritance requirement for coding subagents.

The guidelines give a project's own instructions precedence when they
conflict. The guidelines include instructions for unattended runs and say that
skills cannot override the guidelines. They instruct agents to clean up
temporary work before reporting completion and to pass that instruction to any
subagents they spawn. The `ub-mode` contract tells agents to report, with its
output, a failing check they cannot fix, without weakening, skipping or deleting
the check (unreleased, added after `v1.1.1`). The fifth principle tells agents
to stay inside the task (unreleased, added after `v1.1.1`). It requires a
request before installing software outside the project, changing global or
profile configuration, or sending project data to services the task does not
name. Both instructions rely on the model to follow them. For recognized
commands that skip Git hooks, the Git guard asks for approval in Claude Code
and Antigravity, and denies the command in Codex and Kiro
(unreleased, added after `v1.1.1`).
The unattended append deliberately sets a stricter boundary.
Before delegating, the guidelines tell agents to read a root
`TEAMS.md` when the project has one and to put its path and the relevant
decisions in each brief. [Team charter](t3-code.md#write-a-project-team-charter) ·
[Guidelines sources](references.md#multicas-karpathy-inspired-guidelines) ·
[`ub-mode` source](references.md#robert-c-martins-ub-mode) ·
[Unattended append](steering-modes.md#the-unattended-append-instructions-for-one-run) ·
[Git guard](hooks.md#git-guard)

## Where each client reads the guidelines

| Client | Destination | Why there |
|---|---|---|
| Claude Code | `~/.claude/rules/project-guidelines.md` | User-level rules apply to every project and load before project rules. A file of our own, so a `~/.claude/CLAUDE.md` you write by hand is never touched |
| Codex | `~/.codex/AGENTS.md` | The instruction file Codex reads from your profile, loaded before the project's own `AGENTS.md` (`codex-rs/codex-home/src/instructions/mod.rs`). The block coexists with whatever is already there (the context7 plugin writes its own `<!-- context7 -->` block into this file). Caveat: Codex checks `~/.codex/AGENTS.override.md` first and, if that exists and is non-empty, ignores `AGENTS.md` entirely, so don't create one, or move the block there |
| Kiro | `~/.kiro/steering/project-guidelines.md` | Global steering; files without frontmatter are "always included", which is what we want |
| Antigravity | `~/.gemini/AGENTS.md` | Global rules for Antigravity App, CLI, and IDE. The block uses plain Markdown and is always active. [Antigravity rules](https://antigravity.google/docs/rules/) |

### Profile and project instructions

Profile and project instructions can conflict when a client loads both files.
Kiro documents formal precedence between user and project files.
Claude Code and Codex leave that precedence unspecified.

In this repository, the root `AGENTS.md` is a project map. Kiro may also load
the nested `guidelines/AGENTS.md` alongside its installed copy.

## How setup edits the file

`setup.sh` puts the guidelines between `<!-- project-guidelines:start -->`
and `<!-- project-guidelines:end -->`. The first line inside the block
records the source path.

| Destination state | What setup does |
|---|---|
| Missing file | Create the file with one block. |
| File without markers | Keep every existing byte and append the block after a blank line. |
| One marker pair, each on its own line, opening before closing | Replace only the marked block. Preserve every byte outside the markers, including the original line ending after the closing marker and whether the file ends with a newline. |
| Result matches the existing file | Keep the file and its timestamp. |
| Markers are isolated, reversed, repeated, nested, or embedded in another line | Leave the file intact and report the path and the marker problem. Fix the markers and rerun setup. |
| Non-regular destination, including a dangling symbolic link | Leave the destination intact and report the path and reason. |
| Symbolic link to a regular file | Follow the link and apply the checks to the target file. |
| Existing target needs an update and setup lacks write permission | Refuse the update and report the target path. |
| Existing target needs an update and has several hard links | Refuse the update. See [How setup publishes the file](#how-setup-publishes-the-file). |
| The file must be created or updated and its folder, or the nearest existing folder above a missing one, is not a directory, cannot be searched or cannot be written | Refuse the change and report the folder. |
| The new file cannot keep the mode, owner and group of the existing target | Refuse to publish the update and report the target path. |
| Setup detects that the target was created, replaced, or edited before publishing | Refuse to publish the update and report the target path. |

The marker, destination type, write permission, hard-link and folder checks
apply in install and dry-run mode. If a destination fails a check, setup
continues with the other selected destinations and exits with a nonzero
status. [Order and failures](installer.md#order-and-failures)

## How setup publishes the file

Setup writes the complete update beside the target file before publishing it
with a rename. Symbolic links keep pointing to the updated file. If several
hard links share a file that needs an update, setup reports the path and
leaves the shared file intact.

## Size limit

The file is deliberately small (108 lines and about 5 KiB, well under
Codex's 32 KiB combined instruction-file cap): it costs tokens in every
session. `tests/test_skill_payloads.py` keeps it within 95–110 lines.
Removing the closing paragraph made room for the additions within the
`ub-mode` contract and the fifth principle. The file has five principles.
