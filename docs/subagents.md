# Subagents

This page describes the four subagents, the files each client receives, and how name collisions are handled.

Subagent discovery and activation were Observed with a mock API in Claude Code and Codex. Profile subagents are Installed in Kiro and Antigravity (installer tests), with session checks Pending. [Verification status](verification.md#subagents)

## The four subagents

| Agent | Job | Capabilities | `ub-mode` |
|---|---|---|---|
| `researcher` | Primary-source research. Returns one cited Markdown report. The `research` skill saves it; without the agent, the skill keeps its old background-agent flow | `read`, `web` | No |
| `coding-worker` | One scoped implementation change, with report and action log | `read`, `write`, `shell` | Contract and cleanup rule copied verbatim from `guidelines/AGENTS.md` |
| `verifier` | Closes the `verification-planning` evidence path without editing the code under test | `read`, `shell` | Same as `coding-worker` |
| `interface-designer` | One Design It Twice alternative (`codebase-design`) | `read` | No |

On Claude Code, `coding-worker` and `verifier` use the `ub-mode` contract
embedded in their prompts. Their tool lists omit `Skill`, and their project
definitions do not preload `ub-mode`.

## Source format

Each agent has one source, `agents/<name>.md`: a neutral frontmatter
(`name`, `description`, `capabilities`) and a body that becomes the system
prompt. `python3 scripts/sync_project_configs.py` writes the four native
project files, and `--check` reports drift. Other agent files in those folders
are preserved. Before writing, the script checks the project files and name
forms listed below for collisions. It also rejects reserved names in the
agent sources.

## What each client receives

The four sources leave model and effort selection to each client. [Model and effort](steering-modes.md#model-and-effort)

| Client | Generated copy | Tools | Write limits |
|---|---|---|---|
| Claude Code | `.claude/agents/<name>.md` | `read`→`Read, Grep, Glob`, `web`→`WebFetch, WebSearch`, `write`→`Edit, Write`, `shell`→`Bash`. No `Agent`, so no nesting | The verifier's direct tool limits were Observed with a mock API. `Bash` can still write when the parent allows it. [Verification status](verification.md#subagents) |
| Codex | `.codex/agents/<name>.toml` | No per-agent tool list. The child keeps the parent's tools. Observed with a mock API. [Verification status](verification.md#subagents) | Sandbox, approvals and MCP come from the parent, and an agent file cannot set `sandbox_mode`. With a mock API, writes by the verifier were Observed with `workspace-write` and blocked with `read-only`. [Verification status](verification.md#subagents) |
| Kiro V3 | `.kiro/agents/<name>.json` | Tags `read`, `web`, `write`, `shell` | Agents without `write` get a `fs_write` deny rule. Documented: as a subagent, the stricter of its own and the parent's policy applies. The verifier's shell can still write. Permission checks in a session are Pending. [Pending checks](verification.md#pending-checks) |
| Antigravity | `.agents/agents/<name>.md` | `read`→`read_file`, `web`→`search_web`, `write`→`edit_file, write_file`, `shell`→`run_command, manage_task` (mapping from the guide shipped in `agy` 1.5.13). `subagent: true`, `mainAgent: false` | Documented allowlist. Subagents inherit the parent's command prefixes, directory scopes and sandbox. Pending. [Pending checks](verification.md#pending-checks) |

[Claude Code subagents](https://code.claude.com/docs/en/sub-agents) ·
[Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents) ·
[Kiro agent configuration](https://kiro.dev/docs/custom-agents/configuration-reference/) ·
[Antigravity subagents](https://antigravity.google/docs/subagents)

Installed (CLI check): `kiro-cli agent upgrade --dry-run` reports
`researcher`, `verifier` and `interface-designer` as V3-only and
`coding-worker` as universal, so Kiro's V2 engine skips those three. A V2
session check is Pending. [Verification status](verification.md#subagents)

**Profile.** `setup.sh` runs `scripts/install_agents.py`, which renders
the same four files into `~/.claude/agents/`, `~/.codex/agents/`,
`~/.kiro/agents/` and `~/.gemini/config/agents/`. A profile file is managed
only when it carries its generated marker. When a subagent's source leaves
`agents/`, the installer removes its generated profile copy for each
selected client after checking its generated marker.

Only a file that carries the generated marker is checked strictly as a
candidate for removal, so a third-party agent with its own name,
hard-linked or not, never blocks subagent installation.
A file the installer does not manage at a generated path, or one the client
loads that declares one of the four names, refuses that client until you
move it.

## Precedence

When this repository is open, the project copies and the profile copies share names:

- Claude Code documents that a project agent wins over a user agent of the
  same name.
- Codex loads roles per config layer: `$CODEX_HOME/agents/` for the user and
  `.codex/agents/` for the project (`codex-rs/agent-roles/src/loader.rs`).
- Kiro scans `.kiro/agents/` and `~/.kiro/agents/`. A V3 launch on
  2.37 or later also upgrades V2-format agents in both folders and keeps a
  `.json.bak`. [Kiro agent upgrade](https://kiro.dev/docs/cli/v3/upgrade-agent/)
- Antigravity documents both folders.

Which copy Codex, Kiro and Antigravity pick when both exist is Pending.
[Pending checks](verification.md#pending-checks)

The files are identical, so the choice changes nothing until the two copies
drift.

## Name collisions

- **Files scanned for names.** Only the files each client loads count:
  - Claude Code: `**/*.md` in `.claude/agents/`, identified by `name` alone.
  - Codex 0.173.0: `**/*.toml` in `.codex/agents/`, identified by the top-level
    `name`. Its loader keeps the first file in sorted order and only warns about
    the rest.
    The sorted walk is in `codex-rs/agent-roles/src/discovery.rs`, and
    duplicate handling is in `codex-rs/agent-roles/src/loader.rs`.
  - Antigravity: `*.md` and `*/agent.md` in `.agents/agents/`.
  - Kiro: `*.json` and `*.md` in `.kiro/agents/`.

  Antigravity and Kiro fall back to the file or folder name. Kiro subfolders
  are not scanned because none are documented. Only root-level `name` keys
  count; a `name` nested in a table, mapping or string does not. Names are
  compared after trimming whitespace, as Codex trims them.
- **Name forms the reader understands.**
  - TOML: Python 3.11+ uses `tomllib`. A file it cannot parse counts as having
    no name, because Codex skips it. On Python 3.9 and 3.10 a line scan reads a
    bare or quoted `name` before the first table. Single-line triple-double-quoted
    names support JSON-compatible escapes, and triple-single-quoted names are literal.
  - In YAML frontmatter the reader handles a root mapping at any indentation,
    a literal `name` key with optional quotes, plain or quoted single-line
    values, and `|`/`>` block scalars. A `#` at the block's content indentation
    belongs to the name. A less-indented comment ends the block.
  - Both modes report the file and exit with status 2 before writing when
    the fallback reader encounters a multiline TOML name, or the YAML
    reader encounters a tagged, anchored, aliased or multiline flow value,
    a flow mapping containing `name`, or duplicate `name` keys. An escape
    the reader does not recognize in a quoted name also produces this
    diagnostic. A plain single-line `name` works across the readers.
  - The line scan does not validate TOML, so on Python 3.9 and 3.10 it can
    report a collision for a file Codex would skip.
- **Reserved built-in names.** Claude Code: `Explore`, `Plan`,
  `general-purpose`, `claude`, `statusline-setup`, `claude-code-guide`,
  `web-fetch`. Codex: `default`, `worker`, `explorer`. Antigravity: `self`,
  `browser`, `research`, `deepagent`, `review-agent`. No Kiro built-ins are
  reserved because none are documented.
- **Not checked.** Roles declared in Codex `config.toml` under `[agents]`,
  agents at user or managed scope, and the `--agents` flag.
  The name check skips Markdown frontmatter with a UTF-8 BOM before the
  opening `---` or trailing spaces on a delimiter. Claude Code discovery of
  agents written in those forms is Pending. [Pending checks](verification.md#pending-checks)
