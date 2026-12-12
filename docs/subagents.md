# Subagents

This page describes the six subagents, how the lead runs reviews with them, the files each client receives, and how name collisions are handled. Delegation rules and the seven-field brief live in the [Team charter](../TEAMS.md).

Discovery of the original four roles and activation of `researcher` and `verifier` were Observed in Claude Code and Codex sessions with a mock API. All six profile subagents are Installed (installer tests) across all four clients. Native session checks for the revised `coding-worker` and the two reviewers are Pending. [Verification status](verification.md#subagents)

## Agent roles

| Agent | Job | Capabilities | `ub-mode` |
|---|---|---|---|
| `researcher` | Primary-source research. Returns one cited Markdown report. The `research` skill saves it; without the agent, the skill keeps its old background-agent flow | `read`, `web` | No |
| `coding-worker` | One bounded implementation task, with readiness status (`DONE`, `DONE_WITH_CONCERNS`, `NEEDS_CONTEXT`, `BLOCKED`), diff self-review, report and action log | `read`, `write`, `shell` | Contract and cleanup rule copied verbatim from `guidelines/AGENTS.md` |
| `change-reviewer` | Independent read-only review of one task against its acceptance criteria, applicable project rules and test evidence, or of an integrated branch against the complete plan and deferred findings. Returns separate spec and quality verdicts | `read` | Evaluates `ub-mode` without editing; review rubric embedded in prompt |
| `adversarial-reviewer` | Independent read-only review of a complete PR or frozen worktree at integrated stage or plan completion. Traces changes across tasks before seeing other verdicts and classifies candidates as `supported`, `ruled out` or `unresolved` | `read` | No |
| `verifier` | Closes the `verification-planning` evidence path and settles disputed or unresolved runtime claims without editing the code under test | `read`, `shell` | Same as `coding-worker` |
| `interface-designer` | One Design It Twice alternative (`codebase-design`) | `read` | No |

Only `coding-worker` declares `write`. `verifier` declares `read` and `shell`
(no direct write tools, though shell commands can write unless restricted by
the parent sandbox). `researcher` declares `read` and `web`. The three
read-only roles—`change-reviewer`, `adversarial-reviewer` and
`interface-designer`—declare only `read`, with no write or shell tools where
the client supports per-agent permissions (Claude Code, Kiro V3 and
Antigravity). Codex inherits the parent's tools and sandbox, so run read-only
reviews under a read-only parent sandbox when enforced write limits are
required.

On Claude Code, `coding-worker` and `verifier` use the `ub-mode` contract
embedded in their prompts. Their tool lists omit `Skill`, and their project
definitions do not preload `ub-mode`. Both `change-reviewer` and
`adversarial-reviewer` embed their full review procedures in their prompts so
they work without invoking a skill.

## Review workflow

Use the [Team charter](../TEAMS.md) to decide when to keep a one-step change
with the lead and when to delegate. When delegating a plan task, the lead
assigns one bounded task to a fresh `coding-worker`, resolves any
`NEEDS_CONTEXT` or `BLOCKED` return before review, captures the exact review
input, sends the task to a fresh `change-reviewer`, and runs an independent
`adversarial-reviewer` only at integrated scope (plan completion or a
meaningful integrated stage).

### Capturing the review input

Give each reviewer an immutable patch file or inline diff **and** readable
source and test files from the exact same snapshot. A newly created worktree
at the starting commit cannot show unpublished local edits on its own.

If the reviewer can open files only by path, list the patch, relevant callers,
tests, instruction files and matching rules in the brief. If it has no file
reader that works without a shell, include the frozen diff and the relevant
source, tests and rule clauses inline. The reviewer identifies any missing
evidence in its report. The lead supplies the missing inputs or asks
`verifier` to run the specific check.

- **Committed task.** Compare the task's starting commit to its reviewed head:
  `git diff --binary "$task_base" "$task_head"`.
- **Pull request targeting `main`.** Record the merge base and reviewed head
  with `git merge-base origin/main HEAD` and `git rev-parse HEAD`, then
  capture `git diff --binary origin/main...HEAD` at that reviewed head. If the
  PR is missing local work needed for the stage, review the integrated
  worktree instead.
- **Uncommitted worktree.** Record the starting commit (`$plan_base`) before
  making edits, then capture all tracked changes—plan commits, staged edits
  and unstaged edits—with `git diff --binary "$plan_base"`. For a single
  task in a worktree that already contains earlier tasks, freeze the files
  at task start and at handoff, then compare those two snapshots.
- **New (untracked) files.** Inventory untracked files with
  `git ls-files --others --exclude-standard` and supply the full contents of
  **each new in-scope file**, because `git diff` omits untracked files.
- **Unrelated pre-existing edits.** Identify any unrelated pre-existing edits
  in the worktree and exclude them from task or plan scope so the reviewer
  does not treat them as part of the change.

If any in-scope file or local edit is missing from the snapshot,
`adversarial-reviewer` reports the missing inputs and limits its conclusion
rather than calling an incomplete review clean.

### Worked handoff

Use all seven fields from the [Delegation brief](../TEAMS.md#delegation-brief).
The example below hands a completed dry-run task to `change-reviewer` with
the charter, applicable file-scoped rule, exact frozen diff and worker test
evidence:

```text
BRIEF FOR   change-reviewer (fresh context; use the model selected by the user, if any)
ROLE        Independently review this bounded installer dry-run task against its
            acceptance criteria, applicable project rules and test evidence.
GOAL        Judge whether dry-run handling for the new installer destination leaves
            the profile untouched and whether tests actually detect a write.
CONTEXT     Charter: TEAMS.md. Project instructions and matching rule: AGENTS.md
            and rules/setup-installer.md.
            Snapshot: frozen task diff from base commit <task_base> to reviewed
            worktree (patch inline or at <immutable-patch-path>), covering setup.sh
            and tests/test_setup.py, with readable source from the same snapshot;
            no new untracked files; unrelated pre-existing edits excluded.
            Worker evidence: coding-worker reported DONE after running
            `python3 -B -m unittest discover -s tests -p test_setup.py` (exit 0,
            all tests passed) and `./setup.sh --all --dry-run` in a temporary HOME
            (exit 0).
DONE WHEN   Every acceptance criterion and the zero-mutations/zero-vendor-CLI
            clause of rules/setup-installer.md are checked against setup.sh and
            tests/test_setup.py, and you identify which observable assertion in
            tests/test_setup.py detects a write if dry-run mistakenly creates or
            modifies a destination file (or cite the exact gap if none does).
DO NOT      Edit files, run commands, implement fixes yourself, or rely on the
            worker's summary in place of the diff, source and tests.
RETURN      Report Reviewed scope, separate Spec verdict (`met`, `gap`, `unknown`)
            and Quality verdict (`approve`, `changes requested`, `inconclusive`),
            the exact assertion that detects a write (or the cited gap and smallest
            fix), any Runtime claims for `verifier`, Limits, and confirmation of
            cleanup (no temporary files created or left behind).
```

### Triage and final review

- **Confirmed defect.** Return the finding to `coding-worker` with its
  location, trigger, violated rule or criterion and expected outcome.
- **Scoped re-review after a fix.** Send the original finding, acceptance
  criterion, fix delta and updated snapshot to a fresh `change-reviewer` to
  recheck the affected behavior.
- **Disputed or unresolved runtime claim.** Route it to `verifier` with the
  starting state (or input), command or fixture, and expected result.
  Agreement between agents alone does not settle a disputed runtime claim.
  Record the guard or measurement that rules out a disproved finding, and keep
  any unresolved acceptance criterion visible to the user.
- **Plan-completion spec and quality review.** When all tasks are integrated,
  a fresh `change-reviewer` checks the complete cumulative change against the
  full plan, code quality and any deferred findings.
- **Independent adversarial review (integrated scope only).** Run
  `adversarial-reviewer` at plan completion (the default) or when a staged
  plan completes a meaningful integrated stage delivering a complete behavior
  (including earlier integrated changes so callers across stages are visible).
  Give a fresh `adversarial-reviewer` the complete cumulative change, readable
  integrated source and tests, intended outcome, supported starting states and
  applicable invariants **before** sharing the author's explanation or other
  reviewers' verdicts. Route `supported` defects to `coding-worker` and
  `unresolved` runtime claims to `verifier`. After a fix, recheck the affected
  path on the updated integrated snapshot with the original finding and fix
  delta. One adversarial pass covers an identical final-stage and final-plan
  scope.

## Source format

Each agent has one source, `agents/<name>.md`: a neutral frontmatter
(`name`, `description`, `capabilities`) and a body that becomes the system
prompt. `python3 scripts/sync_project_configs.py` writes the four native
project files, and `--check` reports drift. Other agent files in those folders
are preserved. Before writing, the script checks the project files and name
forms listed below for collisions. It also rejects reserved names in the
agent sources.

## What each client receives

All six sources leave model and effort selection to each client. [Model and effort](steering-modes.md#model-and-effort)

| Client | Generated copy | Tools | Write limits |
|---|---|---|---|
| Claude Code | `.claude/agents/<name>.md` | `read`→`Read, Grep, Glob`, `web`→`WebFetch, WebSearch`, `write`→`Edit, Write`, `shell`→`Bash`. No `Agent`, so no nesting | The verifier's direct tool limits were Observed with a mock API (original four roles). Both review roles receive only `Read, Grep, Glob` (session checks Pending). `Bash` can still write when the parent allows it. [Verification status](verification.md#subagents) |
| Codex | `.codex/agents/<name>.toml` | No per-agent tool list. The child keeps the parent's tools. Observed with a mock API (original four roles). [Verification status](verification.md#subagents) | Sandbox, approvals and MCP come from the parent, and an agent file cannot set `sandbox_mode`. With a mock API (original four roles), writes by the verifier were Observed with `workspace-write` and blocked with `read-only`. Run reviews under a read-only parent sandbox to limit writes. [Verification status](verification.md#subagents) |
| Kiro V3 | `.kiro/agents/<name>.json` | Tags `read`, `web`, `write`, `shell` | Agents without `write` (including both review roles) get a `fs_write` deny rule. Documented: as a subagent, the stricter of its own and the parent's policy applies. The verifier's shell can still write. Permission checks in a session are Pending. [Pending checks](verification.md#pending-checks) |
| Antigravity | `.agents/agents/<name>.md` | `read`→`read_file`, `web`→`search_web`, `write`→`edit_file, write_file`, `shell`→`run_command, manage_task` (mapping from the guide shipped in `agy` 1.5.13). `subagent: true`, `mainAgent: false` | Documented allowlist. Subagents inherit the parent's command prefixes, directory scopes and sandbox. Pending. [Pending checks](verification.md#pending-checks) |

[Claude Code subagents](https://code.claude.com/docs/en/sub-agents) ·
[Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents) ·
[Kiro agent configuration](https://kiro.dev/docs/custom-agents/configuration-reference/) ·
[Antigravity subagents](https://antigravity.google/docs/subagents)

Installed (CLI check on the original four roles): `kiro-cli agent upgrade --dry-run`
reported `researcher`, `verifier` and `interface-designer` as V3-only and
`coding-worker` as universal, so Kiro's V2 engine skips those three. A V2
session check, and Kiro V2 compatibility for `change-reviewer` and
`adversarial-reviewer`, are Pending. [Verification status](verification.md#subagents)

**Profile.** `setup.sh` runs `scripts/install_agents.py`, which renders
the same six files into `~/.claude/agents/`, `~/.codex/agents/`,
`~/.kiro/agents/` and `~/.gemini/config/agents/`. A profile file is managed
only when it carries its generated marker. When a subagent's source leaves
`agents/`, the installer removes its generated profile copy for each
selected client after checking its generated marker.

Only a file that carries the generated marker is checked strictly as a
candidate for removal, so a third-party agent with its own name,
hard-linked or not, never blocks subagent installation.
A file the installer does not manage at a generated path, or one the client
loads that declares one of the six names, refuses that client until you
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
