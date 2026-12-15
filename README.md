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

The test suite checks installation, upgrades and repeat runs in disposable
profiles for all four clients. [Run the checks](CONTRIBUTING.md#run-the-checks)

[Install](#install) · [What you get](#what-you-get) · [Skills](#skills) ·
[Subagents](#subagents) · [Hooks](#hooks) · [Update](#update) ·
[Uninstall](#uninstall) · [Documentation](#documentation) ·
[Contributing](#contributing) · [License](#license)

## What you get

This catalog describes the revision you are viewing, which can differ from the latest release. [Install](#install)

| Part | What it is | Details |
|---|---|---|
| Skills | 15 sets of instructions, each for one kind of task. A client loads a skill when you call it by name, or when the model decides your request matches its description | [Skills](docs/skills.md) |
| Guidelines | One short file of five coding principles (think before coding, simplicity first, surgical changes, goal-driven execution, clean up temporary work), installed where each client reads its always-on instructions | [Guidelines](docs/guidelines.md) |
| Subagents | Six helper agents on this revision (research, coding, task and adversarial review, verification, interface design). Four ship in `v1.1.1`. Each works in its own context and returns its report | [Subagents](docs/subagents.md) |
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
plugin.
[How a skill starts in each client](docs/skills.md#how-a-skill-starts) ·
[Verification](docs/verification.md)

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
| [diagram-design](skills/diagram-design/SKILL.md) | Draws HTML diagrams with inline SVG, with PNG or SVG export on request | By name or request |
| [drawio](skills/drawio/SKILL.md) | Generates editable `.drawio` files for draw.io, with optional PNG, SVG or PDF export | By name or request |
| [frontend-design](skills/frontend-design/SKILL.md) | Guides distinctive, intentional visual design when you build a new UI or reshape an existing one | By name or request |
| [skill-creator](skills/skill-creator/SKILL.md) | Creates, improves and measures skills | By name or request |

Use `drawio` for a `.drawio` file you keep editing in draw.io or a diagram
with AWS icons. Use `diagram-design` for HTML with inline SVG. Some skills
need other programs for part of what they do, for example draw.io Desktop
for `drawio` exports.
[What each skill needs](docs/skills.md#what-each-skill-needs)

Before installing, check which skills run programs, use the network or
write files. [What each skill runs, fetches, sends and writes](docs/skills.md#what-each-skill-runs-fetches-sends-and-writes)

## Subagents

| Subagent | What it does | Can | Used by |
|---|---|---|---|
| `researcher` | Investigates one question against primary sources and returns one cited report | Read, web | The `research` skill |
| `coding-worker` | Implements, fixes or refactors one bounded task, tests first, and reports readiness, diff and evidence | Read, write, shell | Any delegated coding task (`TEAMS.md`) |
| `change-reviewer` | Reviews one task or an integrated branch against acceptance criteria, project rules and test evidence (unreleased, added after `v1.1.1`) | Read | Delegated task and branch review (`TEAMS.md`) |
| `adversarial-reviewer` | Reviews a complete PR or worktree at integrated stage or plan completion for reachable cross-task failures (unreleased, added after `v1.1.1`) | Read | Integrated stage or plan review (`TEAMS.md`) |
| `verifier` | Runs planned checks or settles runtime claims in a clean context without editing the code under test | Read, shell | `verification-planning` and review triage (`TEAMS.md`) |
| `interface-designer` | Proposes one alternative interface for a module, without writing code | Read | The `codebase-design` skill |

Codex agents inherit their parent's tools. Use a read-only parent sandbox
for a review that must prevent writes. [Subagent permissions](docs/subagents.md#what-each-client-receives)

## Hooks

| Hook | Runs | What it does | Installed for |
|---|---|---|---|
| Git guard | Before a shell command | Denies a `git commit` or `gh pr create` command whose message credits an AI. For a push to the default branch, one whose destination or default branch it cannot work out locally, or a recognized command that skips the repository's Git hooks, such as `--no-verify` or a `core.hooksPath` change (unreleased, added after `v1.1.1`), Claude Code and Antigravity ask you to confirm and Codex and Kiro deny it. The guard denies when it cannot decide (unreleased, added after `v1.1.1`). | All four |
| Diagram validator | After a file is written | Checks `.drawio` files and `diagram-design` HTML with the validators bundled in those two skills. It runs after the file is written, so it cannot stop the write. The report is returned to the agent in Claude Code and Codex, shown as a warning in Kiro, and in Antigravity only printed to stderr | All four |
| Scratch reminder | When the agent stops | Reminds the agent once about registered files that still exist. Setup creates no registry, so the reminder is silent in a default session | All four |
| PreCompact snapshot | Before Claude Code compacts a conversation | Saves a small record (branch, commit, `git status`) you can open from a private temporary folder. Also prunes older snapshot files and snapshots of folders proven gone | Claude Code |

At each finished turn, the scratch reminder in all four clients removes
the hooks' own leftover files: expired registries and snapshot files, and
warning markers whose registry is gone. It never deletes a registered file.
Claude Code also prunes after each PreCompact snapshot. The hooks use a
14-day limit, and the system may clear its temporary folder sooner.
The hook tests exercise pruning in temporary profiles.
[Cleanup rules](hooks/README.md#scratch-registry-stop) · [Verification](docs/verification.md#hooks)

In Codex a hook runs only after you review and trust it in `/hooks`, and
again whenever its definition changes. So far a hook has been seen running
inside a client only in Claude Code (Git guard, scratch reminder) and in
Codex (Git guard).
[How to turn hooks off](docs/hooks.md#turn-hooks-off) ·
[Register temporary files](docs/hooks.md#register-temporary-files) ·
[Verification](docs/verification.md)

## Install

**Requirements.**

- macOS 26 or later, or Linux, with Bash 3.2 or later (macOS `/bin/bash` works). The macOS version is new (unreleased, added after `v1.1.1`).
- `python3` 3.9 or newer for subagents and hooks. Skills and guidelines
  still install without it. `--no-agents --no-hooks` needs no Python.
- If `python3` is missing from the client's `PATH`, the Git guard denies every shell command and the write guard denies every write-tool call in this repository, stopping unattended runs (unreleased, added after `v1.1.1`).

[All requirements](docs/installer.md#requirements)

Install from the latest supported release.
[Release notes](https://github.com/felipe3246/gonzales-skills-harness/releases) · [Support policy](SECURITY.md#supported-release)

```bash
git clone https://github.com/felipe3246/gonzales-skills-harness.git &&
cd gonzales-skills-harness &&
git checkout --detach "refs/tags/$(git tag --list 'v*' --sort=-version:refname |
  grep -m 1 -E '^v[0-9]+\.[0-9]+\.[0-9]+$')"
```

Git leaves the clone in detached HEAD state at the release commit. Tag `v1.1.1`
(`df35402`) ships four subagent roles per client. `change-reviewer` and
`adversarial-reviewer` arrived on `main` after `v1.1.1` and are unreleased. [`v1.1.1` subagent guide](https://github.com/felipe3246/gonzales-skills-harness/blob/v1.1.1/docs/subagents.md)

```bash
./setup.sh --claude --dry-run
./setup.sh --claude
```

The dry run previews the changes to your profile. Setup prints its messages
in Portuguese. Select other clients with `--codex`, `--kiro`, `--antigravity`
or `--all`, skip parts with `--no-agents` or `--no-hooks`, and include plugins
with `--with-plugins`. With no client option, setup opens a menu.

Unless you pass a plugin option such as `--no-plugins`, a real run in a
terminal asks once in Portuguese whether to install plugins for your
selected clients, treating only `y` or `Y` as yes and Enter or any other
answer as no.

In Codex a hook runs only after you review and trust it in `/hooks`, and
again whenever its definition changes.

### What a run changes in your profile

- **Skills.** Setup replaces a changed managed copy in full and moves another
  folder with the same name to a `.bak-<timestamp>` path.
- **Guidelines.** Setup writes one marked block and preserves the rest of the file.
- **Subagents.** Setup generates one file per role in `agents/` per client (four
  in `v1.1.1`, six on this revision). A file of yours at a generated path or
  declaring a managed role name makes setup refuse that client's subagents until
  you move the file.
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

If you changed files in the clone, follow
[Keep edits across releases](docs/installer.md#keep-edits-across-releases).
For a clone with no edits, fetch tags and check out the latest release.

```bash
git fetch --tags origin &&
git checkout --detach "refs/tags/$(git tag --list 'v*' --sort=-version:refname |
  grep -m 1 -E '^v[0-9]+\.[0-9]+\.[0-9]+$')"
```

A clone made before the first release follows `main` and moves to the
latest release with these same commands. Then run `./setup.sh` again with
the same options to apply changes from `skills/`, `guidelines/`, `agents/`
and `hooks/`.

- Setup replaces changed managed skill copies in full, including files you
  added inside them. Keep edits to `skills/<name>/` on your own branch.
- Everything outside the guidelines markers stays, along with `.bak-*` folders.
- A skill removed or renamed in `skills/` stays in your profile until you
  delete its folder. For selected clients, setup removes managed subagent
  copies whose sources left `agents/`.

In Codex, a hook whose definition changed asks for a new review in `/hooks`.

## Uninstall

Use the [profile paths under Install](#what-a-run-changes-in-your-profile).

1. **Hooks.** Stop sessions sharing the temporary folder before cleanup.
   In the clone's top folder, run `python3 hooks/install_hooks.py --client all --uninstall`,
   or replace `all` with `claude`, `codex`, `kiro` or `antigravity`. The installer
   lives in the clone, so clone the repository again if you deleted your copy.
   The command removes managed entries and removes the shared scripts under
   `~/.local/share/gonzales-harness/hooks/` when the last client is uninstalled.
   It keeps third-party entries and may leave the configuration file as `{}`.
   Leave the scripts folder in place while hook entries are still registered.
   If you installed with `--scripts-dir`, uninstall with the same `--scripts-dir`.
   With the account home and default scripts directory, a successful final
   uninstall can also remove eligible hook files of any age from
   `${TMPDIR:-/tmp}/gonzales-harness-<uid>/` and the folder itself when empty.
   Leave unrelated files in place. Follow the cleanup procedure for partial
   or custom uninstalls.
   [Uninstall cleanup procedure](hooks/README.md#installer) ·
   [Cleanup tests](docs/verification.md#hooks)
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

## Documentation

For a first setup, start with [Install](#install).

| To ... | Read ... |
|---|---|
| See how skills start, what they need and what they run, fetch, send and write | [Skills](docs/skills.md) |
| Read the coding principles and see how setup installs them | [Guidelines](docs/guidelines.md) |
| Choose a subagent, run reviews and see how each client loads it | [Subagents](docs/subagents.md) |
| Use T3 Code (optional) to share MCP servers across clients and delegate work | [Using T3 Code](docs/t3-code.md) · [Team charter](TEAMS.md) |
| See what each hook does and how to turn it off | [Hooks](docs/hooks.md) |
| Look up hook settings, decision formats and exit codes | [Hooks reference](hooks/README.md) |
| Install catalog plugins or find optional checks and manual installs | [Plugins](docs/plugins.md) · [Suggested, not installed](docs/plugins.md#suggested-not-installed) |
| Look up installer options and how setup handles existing files | [Installer](docs/installer.md) |
| Reproduce the checks and read the results | [Verification](docs/verification.md) |
| Use Claude Code output styles, append `guidelines/unattended-append.md` for one run, or set model and effort per client | [Steering modes](docs/steering-modes.md) |
| Find upstream sources, licenses and notices | [References and credits](docs/references.md) |
| Report a problem, send a pull request, add a skill, review an upstream update, look up the vocabulary, run the checks or publish a release | [Contributing guide](CONTRIBUTING.md) · [Review an upstream update](CONTRIBUTING.md#review-an-upstream-update) · [Publish a release](CONTRIBUTING.md#publish-a-release) |

## Contributing

Report problems or propose changes in [GitHub Issues](https://github.com/felipe3246/gonzales-skills-harness/issues).
For security reports, follow the [security policy](SECURITY.md).
Submit ready changes through [Pull requests](https://github.com/felipe3246/gonzales-skills-harness/pulls).
For the process and checks, see the [contributing guide](CONTRIBUTING.md).
Every pull request runs the checks on GitHub Actions. [Hosted workflow runs](docs/verification.md#hosted-workflow-runs)

## License

The [MIT License](LICENSE) covers Felipe Gonzales’s original code and
curation, including the selection, organization, and original documentation
of this collection. Third-party materials retain their original terms,
including content used in adaptations. Recommended plugins and MCP servers
are subject to their providers’ licenses and applicable terms of use,
including when this harness helps install or configure them. See
[References and credits](docs/references.md) for sources and notices. [Skill sources and licenses](docs/references.md#bundled-materials)

Felipe Gonzales originally imported material from Fabio Akita's `my-skills`
for personal use. Permission to redistribute Akita's material in
`verification-planning` and `reflect` remains unconfirmed.
[Source and reuse guidance](docs/references.md#fabio-akitas-my-skills)
