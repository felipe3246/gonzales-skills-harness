# AGENTS.md — gonzales-skills-harness

Project map for coding agents (Claude Code v2.1.295+, Codex, Kiro, Google
Antigravity). This repository curates Agent Skills, always-on guidelines,
subagents and hooks, and installs them into each client with `setup.sh`.
Keep this file a short index; procedures live in skills, file-specific
standards live in `rules/`.

People contributing to this repository: read [CONTRIBUTING.md](CONTRIBUTING.md).

Before delegating, read [TEAMS.md](TEAMS.md) for roles, briefs and acceptance
checks. Include its path and the relevant decisions in the child's brief.

## Edit only the canonical sources

| Source | What it is |
|---|---|
| `skills/<name>/SKILL.md` (+ `references/`, `scripts/`, `agents/openai.yaml`) | One folder per skill |
| `guidelines/AGENTS.md` | Global guidelines installed into every client's user scope |
| `rules/<name>.md` | File-scoped project rules (`description` + `globs` frontmatter) |
| `setup.sh` | The installer (user-scope skill copies, marked guidelines block, subagents via `scripts/install_agents.py`, hooks via `hooks/install_hooks.py`) |
| `hooks/` | Canonical hook scripts, `hook_io` library and `install_hooks.py` (see `hooks/README.md`) |
| `agents/<name>.md` | Canonical subagents (neutral frontmatter + system prompt), projected by `scripts/sync_project_configs.py` |

Note: `guidelines/AGENTS.md` is the *global* guidelines payload, not
instructions for this repository.

## Never edit generated or linked trees

- `.claude/skills/`, `.agents/skills/`, `.kiro/skills/`: symlinks to
  `../../skills/<name>`, one per skill in `skills/`. Edit the skill in
  `skills/`.
- `.claude/rules/`, `.agents/rules/`, `.kiro/steering/`: generated from
  `rules/` by `python3 scripts/sync_project_configs.py`. Files carrying the
  "Generated from rules/..." marker are overwritten or removed by the script;
  other files in those folders are left alone.
- `.claude/agents/`, `.agents/agents/`, `.codex/agents/`, `.kiro/agents/`:
  generated from `agents/` by the same script (marker on the first
  frontmatter line, first TOML line, or start of the Kiro `prompt`). Other
  agent files there are preserved; a foreign file declaring a generated
  agent's name makes the script fail.
- Regenerate and verify the projections after changing rules or agents.
  Include them in a commit only when the user requests one.

## Verify before you claim done

```bash
python3 -B -m unittest discover -s tests        # full suite (stdlib only)
python3 scripts/sync_project_configs.py --check  # rule and agent projections in sync
/bin/bash -n setup.sh                           # macOS Bash 3.2 syntax
./setup.sh --all --dry-run                      # in a test profile: no mutations, no vendor CLIs
# python3 .github/scripts/check_upstream.py     # after changing skills/ or a pinned source (needs network)
```

Never test the installer against your real profile; the tests use a
temporary `HOME`, and the dry run above runs in a test profile too, as
[CONTRIBUTING.md](CONTRIBUTING.md#run-the-checks) describes.

Before handoff, update affected references together, check incoming links
to renamed or retired content, and verify the documented workflow against
its observable result (a passing exit code alone does not prove output
contents or post-failure state). Report what you checked and any
unresolved discrepancy with the affected file or command, a minimal
example, revision, relevant client version, expected and actual behavior,
impact and missing evidence. Use
[Issues and pull requests](CONTRIBUTING.md#issues-and-pull-requests) for
ordinary problems and [Report privately](SECURITY.md#report-privately) for
security concerns. Redact sensitive data. Get authorization before sending
any report, including opening an issue.

## Root-file rules (pointers for clients without glob rules)

Before changing user-visible behavior or project policy, read
[Documentation parity](rules/docs-parity.md), even if the proposed edit
touches only code. Identify the guides, examples, help text and related
instructions that describe the behavior. Check the source and the intended
revision when the change starts in a guide.

Codex has no glob-scoped rules, and a nested `AGENTS.md` only loads when a
session starts in that folder. Before editing these files, read the rule:

- `setup.sh`, `tests/test_setup.py` → [Installer](rules/setup-installer.md)
- `README.md`, `CONTRIBUTING.md`, `SECURITY.md`, `AGENTS.md`, `TEAMS.md`,
  `docs/**`, `hooks/README.md` → [Documentation parity](rules/docs-parity.md)
- `skills/*/SKILL.md`, `skills/*/agents/openai.yaml` →
  [Skill authoring and limits](rules/skill-authoring.md)
- Other files under `skills/`. When a change alters what a skill runs,
  fetches, sends or writes, update its row and notes in
  [docs/skills.md](docs/skills.md#what-each-skill-runs-fetches-sends-and-writes).
  Before taking upstream text, follow
  [Review an upstream update](CONTRIBUTING.md#review-an-upstream-update).
- `guidelines/AGENTS.md` → [Guidelines budget](rules/guidelines-budget.md)

Claude Code (`.claude/rules`, `paths:`), Antigravity (`.agents/rules`,
`trigger: glob`) and Kiro (`.kiro/steering`, `inclusion: fileMatch`)
document loading these rules when a matching file is touched.
[Recorded rule check](docs/verification.md#project-instructions-and-rules)

## Commits and pull requests

- Do not add `Co-Authored-By:` or any other AI attribution trailer to commit
  messages or PR descriptions in this repository. Human co-authors are fine.
- Commit only on explicit request. Push requires explicit authorization
  covering the push, and never push to the default branch (`main`) unless
  the user explicitly asks for it (same rule as `skills/ub-mode`).
- Create a tag or publish a release only when the user asks. A published
  tag name can never be reused.
  [Release procedure](CONTRIBUTING.md#publish-a-release)
- Each commit says why, what changed and how it was proven.

## `CLAUDE.md` coexistence

`.gitignore` keeps `CLAUDE.md` untracked on purpose (it holds personal,
local instructions). In a clean clone with no `CLAUDE.md`,
`.claude/CLAUDE.md` or `CLAUDE.local.md` in the working directory or an
ancestor directory, Claude Code v2.1.277+ documents that it reads this
`AGENTS.md` directly.
If you keep any of those local files, import this map from it (Claude Code
resolves imports relative to the importing file): `@AGENTS.md` in a root
`CLAUDE.md` or `CLAUDE.local.md`, and `@../AGENTS.md` in `.claude/CLAUDE.md`.

## Known client caveats

- Claude Code's project hook file sets `"onFailure": "block"` on its
  `PreToolUse` handlers, which requires 2.1.295. Behavior with the key on an
  older client is unverified.
  [Claude Code hooks](https://code.claude.com/docs/en/hooks#block-the-action-when-a-hook-fails)
- Kiro documents that it loads every nested `AGENTS.md` in the workspace as
  always-included steering, so opening this repository in Kiro may also load
  `guidelines/AGENTS.md` (a duplicate of `~/.kiro/steering/project-guidelines.md`
  when installed).
- Claude Code (in a clean clone reading `AGENTS.md`) documents loading nested
  `AGENTS.md` files on demand when reading files under that subdirectory, which
  also applies to `guidelines/AGENTS.md`.
