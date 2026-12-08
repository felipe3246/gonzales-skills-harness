# Gonzales Skills Harness

Skills, coding guidelines, subagents and hooks curated by Felipe Gonzales for
four AI coding clients: Claude Code, Codex, Kiro and Google Antigravity. Most
of the skills come from other authors, unchanged or adapted, and keep their
original terms: [References](docs/references.md).

Setting this up by hand means finding each skill, copying it into the folder
your client reads, and writing the subagent and hook files in that client's
format. Here one installer, `setup.sh`, writes them into your profile: the
folders these clients read in your home directory, such as `~/.claude`. They
go into your profile, not into a project, so you install once instead of
once per repository, and `--dry-run` shows what would change first. With
more than one client, the same source produces the right files for each.

Claude Code and Codex were observed loading the installed guidelines and one
skill, listing the four subagents and starting one of them, and running a
hook, in non-interactive sessions where a scripted mock API answered in
place of a real model. So nothing here measures whether a model follows the
instructions. For Kiro and Antigravity the tests check the installed files
only; no signed-in session has been run yet.
[Support status](#support-status)

[Install](#install) · [What you get](#what-you-get) · [Skills](#skills) ·
[Subagents](#subagents) · [Hooks](#hooks) · [Update](#update) ·
[Uninstall](#uninstall) · [Support status](#support-status) ·
[Contributing](#contributing) ·
[License](#license)

## What you get

| Part | What it is | Details |
|---|---|---|
| Skills | 15 sets of instructions, each for one kind of task. A client loads a skill when you call it by name, or when the model decides your request matches its description | [Skills](docs/skills.md) |
| Guidelines | One short file of five coding principles (think before coding, simplicity first, surgical changes, goal-driven execution, clean up temporary work), installed where each client reads its always-on instructions | [Guidelines](docs/guidelines.md) |
| Subagents | Four helper agents. The main agent hands one task to a subagent, which works in its own context and returns only its report | [Subagents](docs/subagents.md) |
| Hooks | Scripts a client runs by itself at fixed events, so they do not depend on the model remembering an instruction. Three are installed for every client and a fourth for Claude Code only | [Hooks](docs/hooks.md) |
| Plugins | Third-party packages, not part of this repository. Not installed unless you ask: pass `--with-plugins`, or answer `y` when setup asks in a terminal. Setup then has each client's own CLI install them (8 each for Claude Code and Codex, 2 each for Kiro and Antigravity) | [Plugins](docs/plugins.md) |

`ub-mode` is this collection's default way of changing code: first make it
work, then make it right, then practice (the habits around the change: a
short log of decisions, cleaning up, committing only when asked). It is a
skill you can call, and the guidelines carry a short version of it, so that
short version is installed with the always-on instructions whether or not
you call the skill.

`rules/` is not installed. It holds rules for work on this repository.

## Skills

A skill starts in one of two ways:

- **By name.** You type it: `/reflect` in Claude Code, `$reflect` in Codex.
  Kiro and Antigravity document `/name`.
- **By request.** The model loads the skill when it decides your request
  matches the skill's description.

Five skills are set to start by name only: `grill-me`, `grill-with-docs`,
`handoff`, `teach` and `reflect`. Claude Code and Codex read that setting,
and it was observed working for `reflect` in both. Kiro documents both
`/name` and matching by description for skills, so there these five may also
start by request. Antigravity documents the setting only for skills inside a
plugin; its effect on these installed skills is pending.
[How a skill starts in each client](docs/skills.md#how-a-skill-starts) ·
[Support status](#support-status)

| Skill | What it does | Starts |
|---|---|---|
| [ub-mode](skills/ub-mode/SKILL.md) | The default coding discipline. Every non-trivial code change follows first make it work, then make it right, then practice | By name or request |
| [verification-planning](skills/verification-planning/SKILL.md) | Plans how a non-trivial code change will be proven, before it is implemented | By name or request |
| [research](skills/research/SKILL.md) | Investigates a question against primary sources and saves the findings as a Markdown file in the repository | By name or request |
| [codebase-design](skills/codebase-design/SKILL.md) | A shared vocabulary for designing a module's interface and making code easier to test | By name or request |
| [domain-modeling](skills/domain-modeling/SKILL.md) | Builds and sharpens a project's vocabulary: a `GLOSSARY.md` and records of architecture decisions | By name or request |
| [grilling](skills/grilling/SKILL.md) | Interviews you relentlessly about a plan, decision or idea to stress-test it | By name or request |
| [grill-me](skills/grill-me/SKILL.md) | A by-name entry point to `grilling`: it starts the same interview | By name |
| [grill-with-docs](skills/grill-with-docs/SKILL.md) | A by-name entry point to `grilling` that also records decisions and glossary terms as you go, using `domain-modeling` | By name |
| [handoff](skills/handoff/SKILL.md) | Compacts the current conversation into a handoff document for another agent to pick up | By name |
| [teach](skills/teach/SKILL.md) | Teaches you a new skill or concept over several sessions, as short HTML lessons. It keeps the lessons, notes and your progress as files in the folder where you start it | By name |
| [reflect](skills/reflect/SKILL.md) | Reviews recent work for repeated friction and proposes the smallest change to your instructions, path-scoped rules, skills, subagents or hooks, or no change. It waits for your approval before writing | By name |
| [diagram-design](skills/diagram-design/SKILL.md) | Draws diagrams as self-contained HTML with inline SVG, with PNG or SVG export on request | By name or request |
| [drawio](skills/drawio/SKILL.md) | Generates editable `.drawio` files for draw.io, with optional PNG, SVG or PDF export | By name or request |
| [frontend-design](skills/frontend-design/SKILL.md) | Guides distinctive, intentional visual design when you build a new UI or reshape an existing one | By name or request |
| [skill-creator](skills/skill-creator/SKILL.md) | Creates, improves and measures skills | By name or request |

Use `drawio` for a `.drawio` file you keep editing in draw.io or a diagram
with AWS icons. Use `diagram-design` for HTML with inline SVG. Some skills
need other programs for part of what they do, for example the draw.io
desktop app for `drawio` exports.
[What each skill needs](docs/skills.md#what-each-skill-needs)

## Subagents

| Subagent | What it does | Can | Used by |
|---|---|---|---|
| `researcher` | Investigates one question against primary sources and returns one cited report | Read, web | The `research` skill |
| `coding-worker` | Implements, fixes or refactors one scoped change, tests first, and reports the diff and the evidence | Read, write, shell | Any delegated coding task |
| `verifier` | Runs the planned checks in a clean context and reports what it found. Its instructions forbid editing the code under test | Read, shell | The `verification-planning` skill |
| `interface-designer` | Proposes one alternative interface for a module, without writing code | Read | The `codebase-design` skill |

The Can column was observed being enforced in Claude Code, where shell
access can still write files. Kiro and Antigravity document it, and no
session has confirmed it yet. Codex does not enforce it: there a subagent
has every tool of the session that called it.
[Subagents](docs/subagents.md) · [Support status](#support-status)

## Hooks

| Hook | Runs | What it does | Installed for |
|---|---|---|---|
| Git guard | Before a shell command | Denies a `git commit` or `gh pr create` command whose message credits an AI. For a push to the default branch, or one whose destination or default branch it cannot work out locally, Claude Code and Antigravity ask you to confirm and Codex and Kiro deny it | All four |
| Diagram validator | After a file is written | Checks `.drawio` files and `diagram-design` HTML with the validators bundled in those two skills. It runs after the file is written, so it cannot stop the write. The report is returned to the agent in Claude Code and Codex, shown as a warning in Kiro, and in Antigravity only printed to stderr | All four |
| Scratch reminder | When the agent stops | Reminds the agent once about temporary files listed in the session's scratch registry that still exist. Silent in a default session: setup creates no registry | All four |
| PreCompact snapshot | Before Claude Code compacts a conversation | Saves a small record (branch, commit, `git status`) in a private temporary folder. Nothing reads it back; it is a record you can open yourself | Claude Code |

In Codex a hook runs only after you review and trust it in `/hooks`, and
again whenever its definition changes. So far a hook has been seen running
inside a client only in Claude Code (Git guard, scratch reminder) and in
Codex (Git guard).
[How to turn hooks off](docs/hooks.md#turn-hooks-off) ·
[Register temporary files](docs/hooks.md#register-temporary-files) ·
[Support status](#support-status)

## Install

**Requirements.**

- Bash 3.2 or later (macOS `/bin/bash` works).
- `python3` 3.9 or newer for subagents and hooks. Skills and guidelines
  still install without it. `--no-agents --no-hooks` needs no Python.
- The installed hooks call `python3` every time the client runs them.

[All requirements](docs/installer.md)

```bash
git clone https://github.com/felipe3246/gonzales-skills-harness.git
cd gonzales-skills-harness
./setup.sh --claude --dry-run
./setup.sh --claude
```

The dry run previews the changes to your profile.

Select other clients with `--codex`, `--kiro`, `--antigravity` or `--all`,
skip parts with `--no-agents` or `--no-hooks`, and include plugins with
`--with-plugins`. With no client option, setup opens a menu.

Unless you pass a plugin option such as `--no-plugins`, a real run in a
terminal asks once in Portuguese whether to install plugins for your
selected clients, treating only `y` or `Y` as yes and Enter or any other
answer as no.

In Codex a hook runs only after you review and trust it in `/hooks`, and again whenever its definition changes.

### What a run changes in your profile

- **Skills.** Setup replaces a changed managed copy in full and moves another
  folder with the same name to a `.bak-<timestamp>` path.
- **Guidelines.** Setup writes one marked block and preserves the rest of the file.
- **Subagents.** Setup generates four files per client. A file of yours at a
  generated path or declaring one of the four names makes setup refuse to
  write any subagents for that client until you move the file.
- **Hooks.** Setup copies the scripts to `~/.local/share/gonzales-harness/hooks/`,
  then merges the entries into the client's hook configuration, keeping
  third-party entries.

| Part | Claude Code | Codex | Kiro | Antigravity |
|---|---|---|---|---|
| Skills | `~/.claude/skills/` | `~/.agents/skills/` | `~/.kiro/skills/` | `~/.gemini/config/skills/` |
| Guidelines | `~/.claude/rules/project-guidelines.md` | `~/.codex/AGENTS.md` | `~/.kiro/steering/project-guidelines.md` | `~/.gemini/AGENTS.md` |
| Subagents (`--no-agents`) | `~/.claude/agents/<name>.md` | `~/.codex/agents/<name>.toml` | `~/.kiro/agents/<name>.json` | `~/.gemini/config/agents/<name>.md` |
| Hooks (`--no-hooks`) | `~/.claude/settings.json` | `~/.codex/hooks.json` | `~/.kiro/hooks/gonzales-harness-profile.json` | `~/.gemini/config/hooks.json` |

There is no single uninstall command: one command removes the hooks, and
skills, guidelines and subagents are removed by hand. [Uninstall](#uninstall)

## Update

Run `git pull` in the clone, then run `./setup.sh` again with the same
options to apply changes from `skills/`, `guidelines/`, `agents/` and `hooks/`.

- Setup replaces changed managed skill copies in full, including files you
  added inside them. Make your edits in the clone's `skills/<name>/`.
- Everything outside the guidelines markers stays, along with `.bak-*` folders.
- A skill removed or renamed in `skills/` stays in your profile until you
  delete its folder. For selected clients, setup removes managed subagent
  copies whose sources left `agents/`.

In Codex, a hook whose definition changed asks for a new review in `/hooks`.

## Uninstall

Use the [profile paths under Install](#what-a-run-changes-in-your-profile).

1. **Hooks.** In the clone's top folder, run `python3 hooks/install_hooks.py --client all --uninstall`,
   or replace `all` with `claude`, `codex`, `kiro` or `antigravity`. The installer
   lives in the clone, so clone the repository again if you deleted your copy.
   The command removes managed entries and removes the scripts when the last client
   is uninstalled. It keeps third-party entries and may leave the configuration file
   as `{}`. Leave the scripts folder in place while hook entries are still registered.
2. **Skills.** In each client's skills folder, delete the skill folders that
   contain the `.installed-from` marker file.
3. **Guidelines.** Delete from `<!-- project-guidelines:start -->` through
   `<!-- project-guidelines:end -->` in each guidelines file. Delete the
   Claude Code or Kiro file only if nothing else is left, as is usual there.
   In `~/.codex/AGENTS.md` and `~/.gemini/AGENTS.md`, delete only the block.
4. **Subagents.** In each client's agents folder, delete the files that carry
   `Generated from agents/<name>.md by scripts/sync_project_configs.py.
   Edit the source and re-run the script.`, where `<name>` is the file's own
   name. Find it just after the opening `---` in Markdown, on the first line
   in TOML, or at the start of `prompt` in JSON.
5. **Plugins.** Remove them through each client's CLI.

`--no-agents` and `--no-hooks` skip those parts for that run and remove nothing.
Keep `.bak-*` folders. They contain your earlier content.

## What's in here

- `AGENTS.md` — concise repository map for coding agents (Claude Code v2.1.277+,
  Codex, Kiro, Antigravity).
- `skills/` — the canonical copy of every skill, one directory per skill,
  each with a `SKILL.md`. Edit skills only here.
- `rules/` — canonical file-scoped rules for this repository, projected into
  `.claude/rules/`, `.agents/rules/`, and `.kiro/steering/` by
  `scripts/sync_project_configs.py`. Edit rules only here.
- `guidelines/AGENTS.md` — canonical coding guidelines and the `ub-mode`
  contract, installed into each tool's global instruction file. Edit
  guidelines only here. [Guidelines](docs/guidelines.md)
- `agents/` — four canonical subagents (`researcher`, `coding-worker`,
  `verifier`, `interface-designer`), projected into `.claude/agents/`,
  `.agents/agents/`, `.codex/agents/` and `.kiro/agents/` by the same
  script. `setup.sh` installs the same files in each client's user scope
  with `scripts/install_agents.py`. [Subagents](docs/subagents.md)
- `.claude/skills/`, `.agents/skills/`, `.kiro/skills/` point each client
  to the same project skills.
- `hooks/` — source hook scripts and installer. [Hooks](docs/hooks.md)
  Observed with a mock API in Claude
  Code and Codex for the Git guard, and in Claude Code for the Stop reminder.
  Installed in Kiro and Antigravity, with session checks Pending.
  [Per-client verification](docs/verification.md#hooks)
- `docs/steering-modes.md` — output styles, the per-run unattended append
  (`guidelines/unattended-append.md`) and the model/effort dials per client.

## Support status

| Client | Observed | Still pending |
|---|---|---|
| Claude Code | Guidelines, `reflect`, the four subagents listed and `researcher` started, the Git guard and the scratch reminder | A real model following them, including a skill starting by request. Interactive sessions. The other hooks in a session |
| Codex | Guidelines, `reflect`, the four subagents listed and `researcher` started, and the Git guard after it was trusted in `/hooks` | A real model following them, including a skill starting by request. The other hooks in a session |
| Kiro | Nothing in a session. Tests check the files setup writes | Everything that needs a signed-in session |
| Antigravity | Nothing in a session. Tests check the files setup writes | Everything that needs a signed-in session |

Observed means the client loaded or ran it in a session. Unless a row says
otherwise, that session was backed by a mock API. It does not measure
whether a real model follows the instructions. The Kiro subagent and hook
files are written for the Kiro CLI V3 engine; the older engine skips three
of the four subagents. [Verification status](docs/verification.md)

### Running the tests

Run `python3 -m unittest discover -s tests` for the full suite.
Run the suite with `/usr/bin/python3` on macOS to cover Python 3.9.

## Suggested, not installed

[Optional checks and manual installs](docs/plugins.md#suggested-not-installed)

## Contributing

Report problems or propose changes in
[GitHub Issues](https://github.com/felipe3246/gonzales-skills-harness/issues).
When relevant, include the client and version and describe what you expected
and what happened.

Submit ready changes through
[Pull requests](https://github.com/felipe3246/gonzales-skills-harness/pulls).
Opening an issue first is optional. Edit the
[canonical source](AGENTS.md#edit-only-the-canonical-sources). For a skill,
edit `skills/<name>/`. After changing `agents/` or `rules/`, run
`python3 scripts/sync_project_configs.py` and include the affected projections
in your PR.

Describe the change in your PR. List the applicable
[project checks](AGENTS.md#verify-before-you-claim-done) you ran or, for a
docs-only PR, the links or commands you checked.

License your original code and curation under the project's
[MIT License](LICENSE). For adapted work, retain required notices. Credit
the original authors, link to the upstream source, and record the applicable
license and terms in [References and credits](docs/references.md).

## License

The [MIT License](LICENSE) covers Felipe Gonzales’s original code and
curation, including the selection, organization, and original documentation
of this collection. Third-party materials retain their original terms,
including content used in adaptations. Recommended plugins and MCP servers
are subject to their providers’ licenses and applicable terms of use,
including when this harness helps install or configure them. See
[References and credits](docs/references.md) for sources and notices.

[Skill sources and licenses](docs/references.md#bundled-materials)

Felipe Gonzales originally imported material from Fabio Akita's `my-skills`
for personal use. Permission to redistribute Akita's material in
`verification-planning` and `reflect` remains unconfirmed.
[Source and reuse guidance](docs/references.md#fabio-akitas-my-skills)
