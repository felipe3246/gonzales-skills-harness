# Gonzales Skills and Harness

My personal curation of Agent Skills and plugins for coding agents. This isn't
a general-purpose skill store — it's the specific set I picked, adapted, and
cross-wired to work the way I work, across whichever of **Claude Code**,
**Codex**, **Kiro**, or **Google Antigravity** I happen to be using that day. Clone it, run
`./setup.sh`, pick your tool(s), and install the shared skills and the
catalog packages available for each client.

## What's in here

- `AGENTS.md` — concise repository map for coding agents (Claude Code v2.1.277+,
  Codex, Kiro, Antigravity).
- `skills/` — the canonical copy of every skill, one directory per skill,
  each with a `SKILL.md`. Edit skills only here.
- `rules/` — canonical file-scoped rules for this repository, projected into
  `.claude/rules/`, `.agents/rules/`, and `.kiro/steering/` by
  `scripts/sync_project_configs.py`. Edit rules only here.
- `guidelines/AGENTS.md` — always-on coding guidelines (Karpathy's four
  principles, the `ub-mode` coding contract for implementation workflows,
  plus my additions), installed into each tool's global instruction file.
  Same rule: edit only here. See "Guidelines" below.
- `agents/` — four canonical subagents (`researcher`, `coding-worker`,
  `verifier`, `interface-designer`), projected into `.claude/agents/`,
  `.agents/agents/`, `.codex/agents/` and `.kiro/agents/` by the same
  script. `setup.sh` installs the same files in each client's user scope
  with `scripts/install_agents.py`. See "Subagents" below.
- `.claude/skills/`, `.agents/skills/`, `.kiro/skills/` point each client
  to the same project skills.
- `hooks/` — deterministic hooks (git policy, canonical sources, diagram
  validation, PreCompact snapshot, scratch cleanup) and
  `hooks/install_hooks.py`. The installer merges managed entries into each
  client's own hook file, and `setup.sh` calls it for each selected client. This repository
  registers its project hooks in `.claude/settings.json`, `.codex/hooks.json`,
  `.kiro/hooks/` and `.agents/hooks.json`. Tests with disposable profiles
  and local model fixtures observed the Git guard in Claude Code and Codex,
  plus the Stop reminder in Claude Code. In Codex the guard ran after its
  `/hooks` trust review. Live Kiro and Antigravity checks are pending.
  [Per-client verification](hooks/README.md#verification-status).
- `setup.sh` installs, per client, user-scope copies of the skills, a marked
  block of guidelines, the four subagents and the profile hooks. It can also
  install each client's selected catalog packages.
- `docs/steering-modes.md` — output styles, the per-run unattended append
  (`guidelines/unattended-append.md`) and the model/effort dials per client.

## Quick start

```bash
git clone <this-repo> gonzales-skills-harness
cd gonzales-skills-harness
./setup.sh                       # interactive menu
./setup.sh --all                 # all four tools
./setup.sh --claude --codex      # pick tools via flags
./setup.sh --antigravity --no-plugins  # Antigravity skills and guidelines
./setup.sh --all --with-plugins  # also install the curated plugins, no prompt
./setup.sh --all --dry-run       # show what it would do, change nothing
./setup.sh --all --no-agents     # skip the subagents
./setup.sh --all --no-hooks      # skip the hooks
```

**Requirements.**
- Bash 3.2 or later (macOS `/bin/bash` works).
- **Python 3.9 or later** as `python3` on `PATH` for the subagent and hook
  layers only. Without it, or with an older version, those two layers fail
  for each selected client with their own diagnostic, and the skills and
  guidelines still install. `--no-agents --no-hooks` needs no Python.
- For a real run, one lock helper on `PATH`: `python3` (any version), Perl
  with its core `Fcntl` module (shipped with macOS and most Linux
  distributions), or util-linux `flock`. With none of them, a real run stops
  before writing anything. `--dry-run` needs no lock helper.
- The installed hooks call `python3` when the client runs them.

In an interactive terminal, `--all` offers plugins once. Press Enter to
install the local layers only. Without a terminal, `--all` defaults to the
local layers. Use `--with-plugins` to include the catalog packages.

Setup publishes the layers in this order: skills, guidelines, subagents,
hooks, then the optional catalog packages. Each layer of each client is an
independent step: a failure is listed in the final summary (exit 1) and the
other steps still run, so a re-run after fixing the cause completes the
rest.

| Layer | Claude Code | Codex | Kiro | Antigravity | How it is managed |
|---|---|---|---|---|---|
| Skills | `~/.claude/skills/` | `~/.agents/skills/` | `~/.kiro/skills/` | `~/.gemini/config/skills/` | Copies with `.installed-from`; foreign folders move to `.bak-*` |
| Guidelines | `~/.claude/rules/project-guidelines.md` | `~/.codex/AGENTS.md` | `~/.kiro/steering/project-guidelines.md` | `~/.gemini/AGENTS.md` | Marked block; bytes outside it are kept |
| Subagents (`--no-agents`) | `~/.claude/agents/<name>.md` | `~/.codex/agents/<name>.toml` | `~/.kiro/agents/<name>.json` | `~/.gemini/config/agents/<name>.md` | Generated marker; foreign files and name collisions refuse that client |
| Hooks (`--no-hooks`) | `~/.claude/settings.json` | `~/.codex/hooks.json` | `~/.kiro/hooks/gonzales-harness-profile.json` | `~/.gemini/config/hooks.json` | Scripts in `~/.local/share/gonzales-harness/hooks/` first, then managed entries; third-party entries are kept |

The subagent and hook installers share one set of guarantees. They read
and validate every target before writing and refuse (nothing written for
that client) a malformed JSON file, a hard link, a non-regular file, or a
symlinked file or folder above it, including `HOME` itself. They publish
each file atomically. New files respect the process umask, updates preserve
the existing mode, and unchanged files keep their `mtime`. They also refuse,
in `--dry-run` too, a change in a folder
that is not writable and searchable, so the dry run and the real run fail
on the same files. A target that changes while they run, or a SIGINT,
SIGTERM or handled SIGHUP while they publish, stops the run, removes that
run's temporary file and rolls back that run's changes. An inherited
ignored SIGHUP stays ignored under `nohup`. Only a file that carries
the generated marker is checked strictly as a candidate for removal, so a
third-party agent with its own name, hard-linked or not, never blocks the
layer. When a canonical agent is retired, the selected
agent installer removes its generated profile copy after verifying its
ownership marker. `--no-agents` and `--no-hooks` leave the respective
installed layer in place. To uninstall profile hooks, run
`python3 hooks/install_hooks.py --client all --uninstall`.
[Hook installer and rollback](hooks/README.md#installer)

Setup writes to `~/.claude` and `~/.codex`. If `CLAUDE_CONFIG_DIR` or
`CODEX_HOME` points somewhere else, it prints a warning, because that client
will not read these copies. Claude Code's native `attribution` setting is
left as it is; `python3 hooks/install_hooks.py --client claude
--empty-claude-attribution` sets it to empty strings where it is missing.

One real run per profile. Before its first write, setup opens `HOME` on file
descriptor 9 and takes an exclusive `flock()` on that folder through the
first helper that works: `python3`, `perl` or `flock`. All three lock the same
descriptor, so runs exclude each other whichever helper each one uses. The
lock belongs to the physical profile folder, so it holds across `TMPDIR`
values and paths that reach the same folder through a symlink. It writes
nothing and changes no `mtime`. The kernel releases the lock when the last
process holding the descriptor exits. If only the top-level shell receives
SIGTERM, the step already running can finish and the lock can remain held
until its wrapper exits. Send SIGTERM to the setup process group to interrupt
the Python publisher and trigger rollback. A second
real run on the same profile exits before writing anything, and so does a
run that cannot take the lock (no helper, unreadable `HOME`). `--dry-run`
takes no lock. The `python3` and Perl helpers were tested on macOS. The
util-linux `flock` call (`flock -n -E 75 9`) was tested only with a stand-in,
because macOS does not ship it. Vendor CLIs and the Python installers start without descriptor 9,
so a background process they leave behind cannot keep the lock. Network
file systems may not honor `flock()`.

In Codex, review and trust the new hooks in `/hooks`; every change to a
hook definition needs a new review.

The 15 skills are installed as **user-scope copies** in `~/.claude/skills`,
`~/.agents/skills` (Codex), `~/.kiro/skills`, and `~/.gemini/config/skills`
(Antigravity). They include references and scripts. Subagents are rendered
from `agents/` and hook scripts are copied to
`~/.local/share/gonzales-harness/hooks/`, so every layer keeps working if
you move or delete the clone. Re-run `./setup.sh` to publish edits from
`skills/`, `guidelines/`, `agents/` and `hooks/`.

`.installed-from` records the source path of each managed copy. Re-running
setup keeps identical copies, refreshes changed ones, and converts links
from earlier versions that point to this checkout. Other destinations move
to a unique `.bak-<timestamp>` path before the new copy takes their place.
Make your edits in `skills/<name>/`. Setup replaces the whole managed copy
when it differs from the source, including any files you added locally.

`--no-plugins` works without vendor CLIs. With `--with-plugins`, each CLI
manages its own registrations and packages. Setup tries independent installs
after a failure, preserves the CLI's diagnostic, and exits with an error
listing the affected packages. The installed skills and guidelines remain
available while you resolve the failure and retry.

`--dry-run` checks the selected destinations, reports which files would
change, and prints the requested plugin commands. It makes zero vendor CLI
calls and leaves the profile untouched. It still runs `python3 -I -B`
(no bytecode written) to plan subagents and hooks, with the same checks and
refusals as a real run.

Hooks are planned in one `hooks/install_hooks.py --per-client` call for all
selected clients, in both modes. The shared scripts in
`~/.local/share/gonzales-harness/hooks/` are listed and published once,
before any registration. Each client's hook file is planned and published
on its own, so a refused client is reported in the summary under its own
file, and the others go ahead. `installed.json` lists only the clients whose
registration succeeded; no other client depends on them. A refusal of the
shared scripts concerns every client and is reported once, under `Hooks`.
The dry run prints the same per-file lines as the real run, with "would".

A shared script that differs from `hooks/` is replaced only when
`installed.json` in that folder records an earlier install. Otherwise the
hook layer is refused before any of its files is written, so another
tool's `lib/hook_io.py` is never overwritten. A byte-identical copy is
adopted, for example after a first run stopped before writing
`installed.json`. Uninstall without `installed.json` removes only
byte-identical copies.

## How it works

All four clients use the Agent Skills format.
Each skill has a directory with a `SKILL.md` that declares its `name` and
`description`. Three symlink trees handle project discovery, and `setup.sh`
makes user-scope copies. [Agent Skills specification](https://agentskills.io/specification)

- `skills/<name>/` — the source. Edit here.
- `.claude/skills/<name>` → symlink to `../../skills/<name>` (Claude Code,
  project scope).
- `.agents/skills/<name>` → symlink to `../../skills/<name>` (Codex and
  Antigravity App, CLI, and IDE).
- `.kiro/skills/<name>` → symlink to `../../skills/<name>` (Kiro workspace
  skills). Kiro CLI 3.7.1+ also discovers `.agents/skills/` and
  `~/.agents/skills/`, and gives `.kiro/skills/` priority in the same scope.
  [Kiro CLI 3.7.1](https://kiro.dev/changelog/cli/3-7/#patch-3-7-1)

The project links resolve directly to `skills/`. Git tracks them as symlinks
(mode `120000`) on macOS and Linux. On Windows, project links require
`git config core.symlinks true` and Developer Mode or admin rights. The
user-scope installer uses independent copies.

In Antigravity, check *Customizations* or `/skills` to see which copy is
active. In the CLI, a skill of the same name under
`~/.gemini/antigravity-cli/skills/` or `~/.gemini/skills/` can take priority
over `~/.gemini/config/skills/`. In Kiro, check *Agent Skills*.
[Antigravity discovery and precedence](https://antigravity.google/docs/customization-discovery/) · [Kiro skills](https://kiro.dev/docs/skills/)

The project links and `setup.sh` cover all 15 skills in `skills/`; there is
no exclusion list.

## Subagents

Each agent has one source, `agents/<name>.md`: a neutral frontmatter
(`name`, `description`, `capabilities`) and a body that becomes the system
prompt. `python3 scripts/sync_project_configs.py` writes the four native
project files, and `--check` reports drift. Other agent files in those folders
are preserved. Before writing, the script checks the project files and name
forms listed below for collisions. It also rejects reserved names in canonical
sources.

- **Files scanned for names.** Only the files each client loads count:
  - Claude Code: `**/*.md` in `.claude/agents/`, identified by `name` alone.
  - Codex 0.173.0: `**/*.toml` in `.codex/agents/`, identified by the top-level
    `name`. Its loader keeps the first file in sorted order and only warns about
    the rest.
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
    a flow mapping containing `name`, or duplicate `name` keys. An unsupported
    escape in a quoted name also produces this diagnostic. A plain single-line
    `name` works across the readers.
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
  opening `---` or trailing spaces on a delimiter. Whether Claude Code
  discovers agents written in those forms remains unverified.

| Agent | Job | Capabilities | `ub-mode` |
|---|---|---|---|
| `researcher` | Primary-source research. Returns one cited Markdown report. The `research` skill saves it; without the agent, the skill keeps its old background-agent flow | `read`, `web` | No |
| `coding-worker` | One scoped implementation change, with report and action log | `read`, `write`, `shell` | Contract and cleanup rule copied verbatim from `guidelines/AGENTS.md` |
| `verifier` | Closes the `verification-planning` evidence path without editing the code under test | `read`, `shell` | Same as `coding-worker` |
| `interface-designer` | One Design It Twice alternative (`codebase-design`) | `read` | No |

The four sources leave model and effort selection to each client. Optional per-agent overrides are
`claude-model`, `claude-effort`, `codex-model`, `codex-effort`, `kiro-model`
and `antigravity-model`. None is set.

| Client | Projection | Tools | Model and effort | Write limits |
|---|---|---|---|---|
| Claude Code | `.claude/agents/<name>.md` | `read`→`Read, Grep, Glob`, `web`→`WebFetch, WebSearch`, `write`→`Edit, Write`, `shell`→`Bash`. No `Agent`, so no nesting | `model: inherit`. No `effort`, so the session level applies | The tool list is enforced. `Bash` can still write |
| Codex | `.codex/agents/<name>.toml` | No per-agent tool list. The child keeps the parent's tools | Both fields are omitted. Codex uses explicit spawn options first, then configured `[agents]` defaults, then the parent's settings | Sandbox, approvals and MCP come from the parent, and an agent file cannot set `sandbox_mode`. Writes are blocked only when the parent session is read-only |
| Kiro V3 | `.kiro/agents/<name>.json` | Tags `read`, `web`, `write`, `shell` | No documented inherit value, so an omitted `model` uses Kiro's default model. No effort field | Agents without `write` get a `fs_write` deny rule. As a subagent, the stricter of its own and the parent's policy applies (documented). The verifier's shell can still write |
| Antigravity | `.agents/agents/<name>.md` | `read`→`read_file`, `web`→`search_web`, `write`→`edit_file, write_file`, `shell`→`run_command, manage_task` (mapping from the guide shipped in `agy` 1.5.13). `subagent: true`, `mainAgent: false` | `model` omitted, documented default `inherit`. No effort field | Documented allowlist. Subagents inherit the parent's command prefixes, directory scopes and sandbox. Not measured |

[Claude Code subagents](https://code.claude.com/docs/en/sub-agents) ·
[Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents) ·
[Kiro agent configuration](https://kiro.dev/docs/custom-agents/configuration-reference/) ·
[Antigravity subagents](https://antigravity.google/docs/subagents)

**User scope.** `setup.sh` runs `scripts/install_agents.py`, which renders
the same four files into `~/.claude/agents/`, `~/.codex/agents/`,
`~/.kiro/agents/` and `~/.gemini/config/agents/`. A profile file is managed
only when it carries its generated marker. Managed files whose source left
`agents/` are removed. A foreign file at a generated path, or a foreign file
the client loads that declares one of the four names, refuses that client
until you move it. When this repository is open, the project copies and the
profile copies share names:

- Claude Code documents that a project agent wins over a user agent of the
  same name.
- Codex loads roles per config layer: `$CODEX_HOME/agents/` for the user and
  `.codex/agents/` for the project (`codex-rs/agent-roles/src/loader.rs`).
- Kiro scans `.kiro/agents/` and `~/.kiro/agents/`. A V3 launch on
  2.37 or later also upgrades V2-format agents in both folders and keeps a
  `.json.bak`. [Kiro agent upgrade](https://kiro.dev/docs/cli/v3/upgrade-agent/)
- Antigravity documents both folders.

Which copy Codex, Kiro and Antigravity pick when both exist has not been
observed. The files are identical, so the choice changes nothing until the
two copies drift.

On Claude Code, `coding-worker` and `verifier` use the `ub-mode` contract
embedded in their prompts. Their tool lists omit `Skill`, and their project
definitions do not preload `ub-mode`.

Verification ran at commit `71eea18` in disposable profiles, on a scratch
export of the commit. Local API mocks returned scripted replies, so these
runs show discovery, the tools each subagent received, inheritance and the
return channel. They do not show that a real model follows the prompts.
A later commit changed the Markdown projections to quote `name` as a string.
The CLI runs were not repeated after that change. Ruby Psych, `tomllib` and
`json` parsed all 16 files to the same definitions before and after it.

| Client | Observed | Pending |
|---|---|---|
| Claude Code 2.1.334 | Headless `claude -p` with a Messages API mock. The `Agent` tool listed all four agents. `researcher` ran with `Read, WebFetch, WebSearch, Grep, Glob`, the parent's model and effort, and its body as the system prompt. Its Markdown reached the parent in the task notification, and no file was written. `verifier` received `Read, Bash` (this build offers no `Grep`/`Glob` alongside `Bash`) and ran `sync_project_configs.py --check`. Its `Write` call failed with "No such tool available". A `Bash` redirect wrote a scratch file because the parent allowed `Bash` | Interactive sessions and a real model |
| Codex CLI 0.173.0 | `codex exec` with a Responses API mock. `spawn_agent` listed all four agents as `agent_type`, including the hyphenated names. Each child received its body as a developer message, plus the parent's model, sandbox and tools. The `researcher` report reached the parent in `subagent_notification`, and no file was written. `verifier` ran the sync check. Its shell write succeeded under `workspace-write` and failed under `-s read-only` with "operation not permitted" | A real model |
| Kiro CLI 2.37.0 | Signed out, `kiro-cli agent upgrade --dry-run .kiro/agents` read the four files with 0 errors. It reported `coding-worker` as "already universal" and the other three as "v3-only", so the V2 engine skips them. `agent validate` and `agent list` require login | Discovery, activation and permissions in a signed-in V3 session |
| Antigravity CLI 1.5.13 | Signed out, `agy agents` printed nothing, and the log reported "not logged into Antigravity" | Discovery, activation and tool limits |

## Guidelines

Skills load on demand. `guidelines/AGENTS.md` is the opposite kind of
content: short behavioral rules that should be in context in **every**
session, whichever tool is running. It is Andrej Karpathy's four principles
(think before coding, simplicity first, surgical changes, goal-driven
execution), each with a one-line Wrong/Right example condensed from the
upstream `EXAMPLES.md`,
plus the short `ub-mode` coding contract and its sub-agent inheritance rule
(see "From `unclebob/ub-mode`" below; the guidelines paragraph is the single
source of that contract). Also included: a rule that a project's own
instructions win over these guidelines when they contradict (Claude Code and
Codex have no formal precedence between user-level and project files; only
Kiro does), a rule for unattended runs, where the agent cannot stop to ask,
a rule that skills never override the guidelines, and a fifth
principle about deleting temporary work (scratch files, downloaded archives,
throwaway clones, worktrees) before reporting done, and passing that
instruction on to any sub-agent it spawns.

`setup.sh` puts the guidelines between `<!-- project-guidelines:start -->`
and `<!-- project-guidelines:end -->`. The first line inside the block
records the source path.

| Tool | Destination | Why there |
|---|---|---|
| Claude Code | `~/.claude/rules/project-guidelines.md` | User-level rules apply to every project and load before project rules. A file of our own, so a `~/.claude/CLAUDE.md` you write by hand is never touched |
| Codex | `~/.codex/AGENTS.md` | Codex's global instruction file, loaded before the project's own `AGENTS.md` (verified in `codex-rs/codex-home/src/instructions/mod.rs`). The block coexists with whatever is already there (the context7 plugin writes its own `<!-- context7 -->` block into this file). Caveat: Codex checks `~/.codex/AGENTS.override.md` first and, if that exists and is non-empty, ignores `AGENTS.md` entirely, so don't create one, or move the block there |
| Kiro | `~/.kiro/steering/project-guidelines.md` | Global steering; files without frontmatter are "always included", which is what we want |
| Antigravity | `~/.gemini/AGENTS.md` | Global rules for App, CLI, and IDE. The block uses plain Markdown and is always active. [Antigravity rules](https://antigravity.google/docs/rules/) |

Setup creates a missing file, adds the block after a blank line in an
unmarked file, or replaces an existing block. A replacement preserves every
byte outside the delimiters, including the original line ending after the
closing marker. If the resulting file matches, setup keeps the file and its
timestamp. Malformed markers produce an error with the file path and reason
in both install and dry-run mode and leave that file intact.

Setup writes the complete update beside the target file before publishing it
with a rename. Symbolic links keep pointing to the updated file. If several
hard links share a file that needs an update, setup reports the path and
leaves the shared file intact.

The file is deliberately small (110 lines and about 5 KiB, well under
Codex's 32 KiB combined instruction-file cap): it costs tokens in every
session. `tests/test_skill_payloads.py` keeps it within 95–110 lines. The full
upstream `EXAMPLES.md` is ~500 lines and is not installed; the Wrong/Right
pairs in the guidelines are condensed from it.

In this repository, the root `AGENTS.md` is a project map. Kiro may also
load the nested `guidelines/AGENTS.md` alongside its installed copy.

## Supported tools

| Skill | Claude Code | Codex | Kiro | Antigravity | Runtime requirements |
|---|---|---|---|---|---|
| `grill-me` | Manual | Manual | Slash or description | Shares `/grill-me` with a built-in command | Project skill calls `grilling` |
| `grill-with-docs` | Manual | Manual | Slash or description | Slash invocation documented for skills | Uses `grilling` and `domain-modeling` |
| `grilling` | Agent Skill | Agent Skill | Agent Skill | Agent Skill | User interaction |
| `domain-modeling` | Agent Skill | Agent Skill | Agent Skill | Agent Skill | Workspace file access |
| `handoff` | Manual | Manual | Slash or description | Slash invocation documented for skills | Workspace file access |
| `teach` | Manual | Manual | Slash or description | Slash invocation documented for skills | Maintains learning files in the working directory |
| `reflect` | `/reflect` | `$reflect` in `codex exec` | Chat activation pending | Chat activation pending for standalone and plugin skills | Reads project guidance and recent sessions; writes only the changes the user approves |
| `codebase-design` | Agent Skill | Agent Skill | Agent Skill | Agent Skill | `DESIGN-IT-TWICE.md` needs at least three parallel subagents |
| `research` | Delegation | Delegation available. Skill run unverified | Delegation | Delegation | Uses a research subagent and access to primary sources |
| `diagram-design` | Agent Skill | Agent Skill | Agent Skill | Agent Skill | Bundled checks use Python. PNG export uses Playwright and Chromium |
| `drawio` | Agent Skill | Agent Skill | Agent Skill | Agent Skill | Produces native `.drawio` files. PNG/SVG/PDF export and Mermaid conversion need the draw.io Desktop CLI. The bundled validator needs Python 3 and can use `xmllint` |
| `skill-creator` | Agent Skill | Agent Skill | Agent Skill | Agent Skill | Parallel evals need subagents. Packaging needs Python with PyYAML and the `present_files` tool. Description optimization requires `claude -p` |
| `frontend-design` | Agent Skill | Agent Skill | Agent Skill | Agent Skill | Design guidance included in basic setup |
| `verification-planning` | Agent Skill | Agent Skill | Agent Skill | Agent Skill | Uses `ub-mode` for implementation and delegates research when evidence is missing |
| `ub-mode` | Agent Skill | Agent Skill | Agent Skill | Agent Skill | Uses project checks or the optional quality-gate tools below |

Both `drawio` and `diagram-design` can trigger on architecture diagrams and
flowcharts. Ask for an editable `.drawio` file or AWS icons to select
`drawio`. Ask for HTML or SVG to select `diagram-design`.

Claude Code uses `disable-model-invocation: true` for the five manual skills.
Codex uses `policy.allow_implicit_invocation: false` in each skill's
`agents/openai.yaml`. Kiro documents both `/name` and matching by description.
Its `inclusion: manual` setting belongs to steering files.
[Kiro skills](https://kiro.dev/docs/skills/) · [Kiro manual steering](https://kiro.dev/docs/steering/#manual-inclusion)

Antigravity documents `disable-model-invocation` for plugin skills. Its effect
on standalone skills is pending verification. For `/grill-me`, check the
active source in *Customizations* or `/skills` and confirm that the project
version hands off to `grilling`.
[Antigravity plugins](https://antigravity.google/docs/build-plugins/) · [Built-in `/grill-me`](https://antigravity.google/docs/commands/grill-me/)

## Skills — sources and credits

### From `mattpocock/skills` (MIT)

- `grill-me/` — a relentless interview to sharpen a plan or decision. Depends
  on `grilling/`.
- `grilling/` — the reusable interview skill behind grill-me.
- `grill-with-docs/` — same as grill-me, but also maintains `GLOSSARY.md`/ADRs.
  Depends on `grilling/` and `domain-modeling/`.
- `domain-modeling/` — builds and sharpens a project's domain model (glossary
  + ADRs).
- `handoff/` — compacts the current conversation into a handoff document for
  another agent to continue.
- `teach/` — teaches the user a topic across multiple sessions, using the
  current directory as a stateful learning workspace.
- `codebase-design/` — shared vocabulary for deep modules, seams, adapters.
- `research/` — spins up a background agent to investigate something against
  primary sources.

All eight ship an `agents/openai.yaml` for Codex (display name and short
description; the four manual-only skills also set
`policy.allow_implicit_invocation: false`). Last synced with upstream v1.3.1
(2026-10-05), which renamed the `CONTEXT.md`/`CONTEXT-MAP.md` convention to
`GLOSSARY.md`/`GLOSSARY-MAP.md`; a project that already has a `CONTEXT.md`
written by these skills needs `git mv CONTEXT.md GLOSSARY.md`.

### From `multica-ai/andrej-karpathy-skills` (MIT)

- `guidelines/AGENTS.md` — the four principles and the condensed examples
  come from that repo's `CLAUDE.md` and `EXAMPLES.md`; the project-precedence
  clause, the unattended-run clause in principle 1, all of principle 5, the
  ub-mode coding contract, and the coding-workflow-agent inheritance rule are
  mine (ub-mode detail credited separately below). Upstream also ships the
  same Karpathy text as a Claude Code plugin and a Cursor rule; neither is
  used here. The block install covers all four tools.

### From `anthropics/claude-code` (plugin `frontend-design`)

- `frontend-design/` — guidance for distinctive, intentional visual design.

### From `anthropics/skills`

- `skill-creator/` — **Apache 2.0**, copied locally as `skill-creator/`.
  Creates, edits, and benchmarks other skills.
- `claude-api`, `docx`, `pdf`, `pptx`, `xlsx` — **built-in, not copied**. These
  ship under Anthropic's own proprietary skill license, which forbids
  retaining copies outside Claude/Claude Code. They're already bundled with
  the product, so there's nothing to install.

### From `cathrynlavery/diagram-design` (MIT)

- `diagram-design/` — architecture, flowchart, sequence, ER, Gantt, Sankey,
  and 40+ other diagram types as self-contained HTML/SVG, with its own
  editorial design system (palette, typography, grid, complexity budget) and
  `.drawio`/`.excalidraw`/Mermaid import. Only `skills/diagram-design/` was
  copied — the repo's `commands/` and `scripts/verify-*.py` are that plugin's
  own dev tooling (tests, lint, README screenshots), not part of the
  installed skill.

### From `akitaonrails/my-skills`

- `verification-planning/` — verification planning for non-trivial coding
  work: forces building an "evidence path" (what must become true, how the
  system can reveal that, when to add a verification affordance, when to
  research before committing to an approach) before implementing. Adapted
  here to hand off execution to `ub-mode` once the path is set.
- `reflect/` — rewritten as a manual, client-neutral review that proposes the
  smallest steering change (seven forms plus no change, and five
  anti-patterns with examples from this repository), following Anthropic's
  [Steering Claude Code](https://claude.com/blog/steering-claude-code-skills-hooks-rules-subagents-and-more)
  article. Installed like the other skills.

This source has no explicit license file. Its own README says these are
"Fabio Akita's personal skills... published for reference and inspiration"
and explicitly asks people to avoid reusing them verbatim rather than adapting
them. I'm keeping both anyway (`verification-planning` adapted, `reflect`
rewritten), credited, in a private repo for my own
use — not redistributing them further. If you're reading this from a public
fork, don't assume that permission extends to you; go read the source and
make your own call.

### From `unclebob/ub-mode`

- `ub-mode/` — default coding discipline (First Make it Work → Then Make it
  Right → Practice), loosely based on poteto-mode/pstack principles and paired
  upstream with deterministic quality-gate tools. Adapted for this harness:
  soft gates (use [crapper](https://github.com/unclebob/crapper) /
  [dryer](https://github.com/unclebob/dryer) /
  [mutator](https://github.com/unclebob/mutator) when installed, otherwise
  project equivalents); wired to `domain-modeling`, `verification-planning`,
  and `codebase-design`; redesign and "Make it Right" refactors stay inside
  the touched scope; commit/push only when asked; cleanup follows guideline
  principle 5. A short contract
  also lives in `guidelines/AGENTS.md` so coding workflow agents inherit it
  even when the skill is not explicitly invoked. Companion CLIs and
  [uml-viewer](https://github.com/unclebob/uml-viewer) are **not** installed
  by `setup.sh` — see "Suggested, not installed" below.

Upstream ships no license file. Copied and adapted here, credited, for my own
use in this harness — not redistributed further as a verbatim fork.
If you're reading this from a public fork, don't assume that permission
extends to you; go read the source and make your own call.

## Plugins I pair with this

`--with-plugins` installs the catalog packages below. Claude Code registers
`anthropics/claude-plugins-official` with `--scope user` and uses
`claude plugin install ... --scope user -y`. Codex registers the Anthropic
marketplace and the separate Superdesign marketplace when needed by its
selection. For manual setup, register the repository with
`/plugin marketplace add anthropics/claude-plugins-official` in Claude Code or
`codex plugin marketplace add anthropics/claude-plugins-official` in Codex.

| Package | What it does | Claude Code | Codex | Antigravity | Kiro |
|---|---|---|---|---|---|
| `code-review` | Reviews a PR for bugs and posts inline findings | `/plugin install code-review@claude-plugins-official` | `codex plugin add code-review@claude-plugins-official` | Adapt the agents and tools for PR access and inline comments | Adapt the agents and tools for PR access and inline comments |
| `context7` | Looks up current library and SDK documentation through MCP | `/plugin install context7@claude-plugins-official` | `codex plugin add context7@claude-plugins-official` | `agy plugin install context7@antigravity-plugins-partners` | `kiro-cli powers install context7` |
| `frontend-design` | Guides typography, layout, and visual design for interfaces | `/plugin install frontend-design@claude-plugins-official` | `codex plugin add frontend-design@claude-plugins-official` | Skill included in basic setup | Skill included in basic setup |
| `playwright` | Automates browsers and reads screenshots, network activity, and console output | `/plugin install playwright@claude-plugins-official` | `codex plugin add playwright@claude-plugins-official` | Configure Microsoft's Playwright MCP. [Microsoft](https://github.com/microsoft/playwright-mcp#installation) | Configure the same server from the [Kiro MCP directory](https://kiro.dev/mcp/#mcp-playwright) |
| `ralph-loop` | Repeats a task in the same session until completion or cancellation | `/plugin install ralph-loop@claude-plugins-official` | `codex plugin add ralph-loop@claude-plugins-official` | Adapt the `Stop` hook, local state, transcript access, and cancellation | Adapt the `Agent Stop` hook, state, transcript access, continuation, and cancellation. [Kiro hooks](https://kiro.dev/docs/hooks/types/#agent-stop) |
| `superdesign` | Builds and compares designs for pages, slides, and posters on a canvas | `/plugin install superdesign@claude-plugins-official` | `codex plugin marketplace add superdesigndev/superdesign-skill`<br>`codex plugin add superdesign@superdesign` | Add the vendor's skill and CLI, then run `superdesign login` | Add the vendor's skill and CLI, then run `superdesign login`. [Superdesign](https://github.com/superdesigndev/superdesign-skill) |
| `superpowers` | Provides workflows for brainstorming, planning, TDD, debugging, and code review | `/plugin install superpowers@claude-plugins-official` | `codex plugin add superpowers@openai-api-curated` | `agy plugin install superpowers@antigravity-plugins-partners` | Import the vendor's skills and adapt startup behavior from Claude's `SessionStart` hook. [Skills and hooks](https://github.com/obra/superpowers) |
| `terraform` | Accesses Terraform Registry providers, modules, policies, and HCP Terraform workspaces | `/plugin install terraform@claude-plugins-official` | `codex plugin add terraform@claude-plugins-official` | Configure [HashiCorp's Terraform MCP server](https://github.com/hashicorp/terraform-mcp-server) | `kiro-cli powers install terraform`. The server runs in Docker. |

The `code-review` plugin provides `/code-review`. Claude Code bundles
`/simplify`. The Playwright MCP needs Node.js 20+ for `npx`.
[Code review plugin](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/code-review) · [Claude Code skills](https://code.claude.com/docs/en/skills) · [Playwright MCP](https://github.com/microsoft/playwright-mcp)

In `superdesign@superdesign`, the first name identifies the plugin and the
second identifies its marketplace. The vendor publishes both as `superdesign`
in the `superdesigndev/superdesign-skill` repository.
[Plugin manifest](https://github.com/superdesigndev/superdesign-skill/blob/main/.claude-plugin/plugin.json) · [Marketplace manifest](https://github.com/superdesigndev/superdesign-skill/blob/main/.claude-plugin/marketplace.json)

When using Superpowers with this harness, apply its TDD technique during
`ub-mode`'s *First Make it Work* phase and its systematic debugging technique
when fixing root causes. [Coding guidelines](guidelines/AGENTS.md)

Antigravity's partner marketplace requires an active CLI sign-in. In the
App or IDE, use the Antigravity marketplace. Kiro CLI added `powers install`
in 2.25.0. Kiro documents Power loading in the V3 chat engine. On CLI 2.37.0,
start that engine with `kiro-cli chat --v3`. The test profile reached the sign-in
prompt. Kiro IDE 1.4.26+ shows Powers installed from the CLI in
its *Powers* panel, where you can also install them directly.
[Antigravity marketplace](https://antigravity.google/docs/marketplace/) · [Kiro CLI 2.25.0](https://kiro.dev/changelog/cli/2-25/) · [Kiro Powers installation](https://kiro.dev/docs/powers/installation/)

Configure standalone MCP servers in `~/.gemini/config/mcp_config.json`
(Antigravity) or `~/.kiro/settings/mcp.json` (Kiro). Check existing server
entries before enabling the same integration through a catalog package.
Kiro CLI 3.7.0+ also discovers skills served by compatible MCP servers,
using names such as `mcp/docs::pdf-forms`.
[Antigravity MCP](https://antigravity.google/docs/mcp/) · [Kiro MCP](https://kiro.dev/docs/mcp/) · [Kiro CLI 3.7.0](https://kiro.dev/changelog/cli/3-7/)

## Verification

### Support matrix by layer

Each cell separates three claims: the client **finds** the file
(discovery), **loads** it when expected (activation) and **changes behavior**
(effect). "Installed" means only that the automated tests checked the files
`setup.sh` writes; it says nothing about a client reading them. Session
evidence comes from the tables below and from
[hooks/README.md](hooks/README.md#verification-status). Kiro and Antigravity
sessions are reserved for a manual check by the repository owner.

| Layer | Claude Code | Codex | Kiro | Antigravity |
|---|---|---|---|---|
| Root `AGENTS.md` (project) | Pending | Pending | Pending | Pending |
| Guidelines (user) | Complete installed body reached the request | Complete installed body reached the request | Installed. Activation pending | Installed. Activation pending |
| Rules (project) | Activation observed once during development (`docs-parity` on reading `README.md`) | No glob rules: root pointers only | Pending | Pending |
| Skills (user) | Installed. `/reflect` body reached the request (Phase 4) | Installed. `$reflect` body reached the request (Phase 4) | Installed. Stopped at sign-in | Installed. `agy plugin validate --strict` counted 15 skills; chat stopped at sign-in |
| Subagents (project) | Discovery and tool scope observed with a mock API | Discovery and spawn observed with a mock API | Files read by `agent upgrade --dry-run`; session pending | Pending |
| Subagents (user) | All four listed. The spawned `researcher` received its installed prompt | All four listed. The spawned `researcher` received its installed prompt | Installed. Session pending | Installed. Session pending |
| Hooks (user + project) | Portable project hooks invoked two Git guards. Profile-only Git guard invoked once. Both runs delivered one denial | Both trusted portable guards ran. Profile-only Git guard invoked once after trust review. Both runs delivered one denial | Installed. No hook exposed in a signed-out session | Installed. Not measured |
| Output styles / per-run append | Selected custom style and per-run append reached the request in separate runs | Selected config profile and per-run instructions reached the request in separate runs | Documentation only | Documentation only |

**Phase 5 headless acceptance at `e2ee96a`.** `setup.sh --claude --codex
--no-plugins` installed into a disposable profile. The exported checkout
was deleted before Claude Code 2.1.334 and Codex CLI 0.173.0 opened an empty
Git project. Both clients sent the full guidelines, explicitly invoked
`reflect` body and unattended appendix to local API fixtures. Both listed
the four profile agents and sent the installed `researcher` prompt in a
child request. Responses were scripted. Model adherence remains unmeasured.
[Steering modes](docs/steering-modes.md)

In a second project with both hook registrations, the same harmless
`git commit --dry-run` produced one denial visible to the model in both
clients. Claude's hook events showed two invocations. A transparent Python
launcher recorded both Codex script paths when both Git guards were trusted.
Trusting only the profile Git guard in the disposable Codex profile produced
one invocation and the same denial.

**Profile-only Git guard at `3ba15c3`.** A fresh disposable installation
used `--project` with `--use-profile-git-guard` for Claude Code and Codex.
Each client retained its project source guard. After the source export was
removed, the launcher recorded one execution of the installed profile Git
guard per client. Each client returned one denial to its local API fixture.
The separate empty-project runs also confirmed the four profile roles and
the complete `researcher`, `reflect` and unattended instructions.
[Project hook configuration](hooks/README.md#opt-in-leave-the-git-guard-to-the-profile---use-profile-git-guard)

At `714c859`, a fresh installation repeated those checks and then restored
the portable configuration in the same disposable project. With all Codex
hook registrations trusted in each mode, its launcher recorded one Git
guard invocation in profile-only mode and two in portable mode. Claude Code
recorded the same counts. Each run returned one denial to the model fixture.

### Installer (automated, offline)

Run `python3 -m unittest discover -s tests` for the full suite. The setup
tests install into disposable profiles with a restricted `PATH` and fake
vendor CLIs. The headless client checks above also redirected `HOME`,
`TMPDIR`, `CLAUDE_CONFIG_DIR`, `CODEX_HOME` and the XDG folders to private
temporary directories. Run the suite with `/usr/bin/python3` on macOS to
cover Python 3.9.
`tests/test_setup.py` and `tests/test_install_agents.py` check:

- `--all --no-plugins` installs, in each of the four clients, 15 skills, the
  guidelines block, four subagents byte-identical to the committed project
  projections, and the profile hooks. The hook scripts match `hooks/`. A
  second run leaves every file's content, mode and `mtime` unchanged.
- `--dry-run` changes nothing in the profile, writes no `__pycache__` in the
  checkout and calls no vendor CLI, even with `--with-plugins`. It reports
  the same per-file decisions and refusals as a real run.
- `--no-agents --no-hooks` works without `python3`. A missing or pre-3.9
  `python3` is reported for the two layers of each selected client, and
  skills and guidelines still install.
- Third-party entries in `settings.json` and `hooks.json` survive with their
  mode. A corrupt `~/.codex/hooks.json` fails only that step and stays
  byte-identical, and the next run completes once it is fixed.
- A hard-linked hook file and a symlinked `~/.gemini/config` are refused
  with a diagnostic, and nothing is written through the link.
- A run stopped with SIGINT or `kill -9` while installing the Codex
  subagents leaves no temporary file, and the next run converges to the
  state a single run produces. A handled SIGTERM, SIGINT or SIGHUP inside the
  Python publishing step removes that run's temporary file and rolls back.
- While a run, or another process, holds the profile lock, a second real run
  with another `TMPDIR`, through a symlinked path to the same profile,
  exits before writing. Two real runs with different `TMPDIR` values are
  serialized and leave no nested skill copy.
- A foreign `lib/hook_io.py` without `installed.json` blocks only the hook
  layer and keeps its bytes. With a corrupt hook file in one client and an
  unwritable folder in another, `--dry-run` and the real run print the same
  per-file lines, list the shared scripts and `installed.json` once and
  report the same failed clients.
- A guidelines file edited while setup runs is not overwritten.
- From an exported copy of the repository that is deleted after setup, the
  registered commands of each client run from the profile in an empty Git
  project. The Git guard denies an AI co-author trailer and allows
  `git status`, and the diagram validator resolves `validate-drawio.sh` from
  the installed skill copy.
- With the profile installed, this repository's project guard defers to the
  profile copy in Claude Code (one decision), while both copies decide in
  Codex, as documented in `hooks/README.md`.

These are file and command-level checks. They do not show that a client
loads the files in a session.

**Offline acceptance at `323bed8`.** The commit was exported with
`git archive` to a scratch folder. `HOME`, `TMPDIR`, `CLAUDE_CONFIG_DIR`,
`CODEX_HOME` and the XDG folders pointed into one private temporary folder,
with `PATH=/usr/bin:/bin` (Python 3.9.6). From the export:

| Step | Result |
|---|---|
| `./setup.sh --all --dry-run` | Exit 0. Nothing created in the profile. 16 subagent files listed as "would create" |
| `./setup.sh --all --no-plugins` | Exit 0. 60 skill copies, 4 guidelines blocks, 16 subagent files, 5 hook scripts, `installed.json` listing the 4 clients |
| Same command again | Exit 0. Every path, mode, size and `mtime` unchanged (same listing hash), no write reported |
| Export deleted; each client's registered command run with its own payload in an empty Git project | Git guard: AI co-author trailer denied in all four (Claude Code JSON deny, Codex and Kiro exit 2, Antigravity `deny`). `git status` allowed. Broken `.drawio`: `block` with the validator report in Claude Code and Codex, exit 1 with the report in Kiro, `{}` with the report on stderr only in Antigravity |

These runs show that the files are installed and that their commands work
without the clone. Whether each client loads and runs them in a session is
what the support matrix above tracks.

The following Phase 4 checks used the skill definitions at `963c788` and
fresh profiles. Claude Code and Codex sent requests to a local API fixture
that returned a fixed acknowledgment. The observations cover the text sent
to the model. A model's execution of the reflection and approval workflow
remains unverified.

| Client | Observed |
|---|---|
| Claude Code 2.1.334 | In headless chat, `/reflect` loaded the full skill. A fresh session given only a matching description omitted `reflect` from the model's skill list and request body. With all five invocations and manual `/compact` in one continuous CLI process, the next request contained the full bodies of `reflect`, `diagram-design`, `drawio`, `skill-creator`, and `ub-mode`. The previous `diagram-design` at `46a52f0` retained only 19,922 of its 22,451 UTF-8 body bytes in the control session (outer whitespace excluded). |
| Codex CLI 0.173.0 | `$reflect` in `codex exec` included the full body. The literal `/reflect` and a description-matching prompt each omitted it in separate runs. |
| Kiro CLI 2.37.0, V3 chat | Both the explicit `/reflect` and the description-matching prompt stopped at sign-in. Discovery, activation and manual exclusivity in chat still need an authenticated session. |
| Antigravity CLI 1.5.23 | `agy plugin validate --strict --json` counted 15 skills with zero warnings or errors. Installing the local fixture produced one enabled plugin listing `reflect`. Both prompts stopped at sign-in with the standalone project skill and with the plugin. Chat activation and manual exclusivity remain pending for both layouts. |

Earlier catalog and client checks used separate disposable profiles.

| Surface | Observed | Pending |
|---|---|---|
| Antigravity CLI 1.5.13 | A local fixture reinstalled as one enabled plugin. The partner installs returned `unknown marketplace` with an empty plugin list in the signed-out profile. `/skills` requested sign-in in both the checkout and an empty project. | Authenticated catalog install and repetition. Confirm project and global discovery and rule loading. |
| Kiro CLI 2.37.0, V3 chat | Context7 and Terraform installed from the catalog and updated on the second run. One of each remained on disk. V3 chat required login in both projects. | Confirm project and global discovery, rules, and Power activation in an authenticated V3 session. |
| Antigravity App 2.36.0 and Antigravity IDE | App bundle version inspected. | Discovery, rules, and chat activation in reserved sessions on both surfaces. |
| Kiro IDE 1.4.121 | IDE bundle version inspected. | Discovery, rules, and the installed Power panel in a reserved session. |

Signed-in chat still needs to exercise explicit and description-based
invocation of `grill-me`, `grill-with-docs`, `handoff`, and `teach`, a skill
that reads a bundled reference, and `research` with a subagent. Runtime
checks also remain for Context7 library lookup in both clients, a
Superpowers skill in Antigravity, and a public Terraform provider lookup
through Docker in Kiro.

Interactive-session verification also remains pending for Phase 1 project
discovery across all four clients: `AGENTS.md` discovery in a clean clone vs.
a checkout with a local `CLAUDE.md`, starting at the root vs. a subdirectory,
glob-scoped rule activation on matching vs. non-matching files (Claude Code
loaded `.claude/rules/docs-parity.md` when reading `README.md` during
development; Codex, Kiro, and Antigravity sessions remain pending), and
nested `guidelines/AGENTS.md` behavior in Kiro and Claude Code.

## Suggested, not installed

- **Uncle Bob quality gates** (companions to `ub-mode`) — install yourself if
  you want the hard gates instead of project equivalents:
  - [`crapper`](https://github.com/unclebob/crapper) — CRAP / complexity /
    coverage per function
  - [`dryer`](https://github.com/unclebob/dryer) — structural duplication
  - [`mutator`](https://github.com/unclebob/mutator) — mutation testing
  - [`uml-viewer`](https://github.com/unclebob/uml-viewer) — live UML /
    coverage / CRAP / mutation view

  `ub-mode` treats these as optional: same intent, soft fallback when missing.

- **[`humanizer`](https://github.com/blader/humanizer)** (MIT) — rewrites
  AI-sounding text (not-X-but-Y contrasts, one-line closers, forced triads,
  dashes everywhere, words like "crucial"/"delve"/"robust", everything bolded
  in a list) so it reads like a person wrote it, without changing what it
  says. Based on Wikipedia's "Signs of AI writing."

  Claude Code:
  ```
  /plugin marketplace add blader/humanizer
  /plugin install humanizer@humanizer
  ```
  Codex (verified):
  ```
  codex plugin marketplace add blader/humanizer
  codex plugin add humanizer@humanizer
  ```
  Antigravity and Kiro can use the repository's `SKILL.md` as a standalone
  skill. Place it in `humanizer/` under one of the corresponding project
  or user skill directories above.
