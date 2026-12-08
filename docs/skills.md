# Skills

This page explains how skills start in each client, where clients find them,
and what each skill needs.

Activation of `reflect` by name was Observed with a mock API in Claude Code and Codex. Skills are Installed in Kiro and Antigravity (installer tests), with session checks Pending. [Verification status](verification.md#skills-and-guidelines)

## How a skill starts

| Skill | Claude Code | Codex | Kiro | Antigravity |
|---|---|---|---|---|
| [grill-me](../skills/grill-me/SKILL.md) | By name | By name | Documented. By name or by request. [Activation Pending](verification.md#pending-checks) | Documented. Shares `/grill-me` with a built-in command. [Activation Pending](verification.md#pending-checks) |
| [grill-with-docs](../skills/grill-with-docs/SKILL.md) | By name | By name | Documented. By name or by request. [Activation Pending](verification.md#pending-checks) | Documented: starts by name with `/name`. [Activation Pending](verification.md#pending-checks) |
| [grilling](../skills/grilling/SKILL.md) | By name or by request | By name or by request | By name or by request | By name or by request |
| [domain-modeling](../skills/domain-modeling/SKILL.md) | By name or by request | By name or by request | By name or by request | By name or by request |
| [handoff](../skills/handoff/SKILL.md) | By name | By name | Documented. By name or by request. [Activation Pending](verification.md#pending-checks) | Documented: starts by name with `/name`. [Activation Pending](verification.md#pending-checks) |
| [teach](../skills/teach/SKILL.md) | By name | By name | Documented. By name or by request. [Activation Pending](verification.md#pending-checks) | Documented: starts by name with `/name`. [Activation Pending](verification.md#pending-checks) |
| [reflect](../skills/reflect/SKILL.md) | By name with `/reflect`. [Observed with a mock API](verification.md#skills-and-guidelines) | By name with `$reflect`. [Observed with a mock API](verification.md#skills-and-guidelines) | Documented. By name or by request. [Chat activation Pending](verification.md#pending-checks) | Chat activation Pending for standalone and plugin skills. [Pending checks](verification.md#pending-checks) |
| [codebase-design](../skills/codebase-design/SKILL.md) | By name or by request | By name or by request | By name or by request | By name or by request |
| [research](../skills/research/SKILL.md) | By name or by request | By name or by request. Starting the `researcher` subagent was Observed with a mock API. A run of the skill is Pending. [Subagent checks](verification.md#subagents) · [Pending checks](verification.md#pending-checks) | By name or by request | By name or by request |
| [diagram-design](../skills/diagram-design/SKILL.md) | By name or by request | By name or by request | By name or by request | By name or by request |
| [drawio](../skills/drawio/SKILL.md) | By name or by request | By name or by request | By name or by request | By name or by request |
| [skill-creator](../skills/skill-creator/SKILL.md) | By name or by request | By name or by request | By name or by request | By name or by request |
| [frontend-design](../skills/frontend-design/SKILL.md) | By name or by request | By name or by request | By name or by request | By name or by request |
| [verification-planning](../skills/verification-planning/SKILL.md) | By name or by request | By name or by request | By name or by request | By name or by request |
| [ub-mode](../skills/ub-mode/SKILL.md) | By name or by request | By name or by request | By name or by request | By name or by request |

Claude Code uses `disable-model-invocation: true` for skills set to start by
name only. For those same skills, Codex uses
`policy.allow_implicit_invocation: false` in each skill's `agents/openai.yaml`.
Kiro documents both `/name` and matching by description. Its
`inclusion: manual` setting belongs to steering files.
[Kiro skills](https://kiro.dev/docs/skills/) · [Kiro manual steering](https://kiro.dev/docs/steering/#manual-inclusion)

Antigravity's `disable-model-invocation` setting is Documented for plugin
skills. Its effect on standalone skills is Pending.
[Antigravity plugins](https://antigravity.google/docs/build-plugins/) · [Pending checks](verification.md#pending-checks)

## What each skill needs

| Skill | Runtime requirements |
|---|---|
| [grill-me](../skills/grill-me/SKILL.md) | Project skill calls `grilling` |
| [grill-with-docs](../skills/grill-with-docs/SKILL.md) | Uses `grilling` and `domain-modeling` |
| [grilling](../skills/grilling/SKILL.md) | User interaction |
| [domain-modeling](../skills/domain-modeling/SKILL.md) | Project file access |
| [handoff](../skills/handoff/SKILL.md) | Write access to the temporary directory of your operating system |
| [teach](../skills/teach/SKILL.md) | Maintains learning files in the working directory |
| [reflect](../skills/reflect/SKILL.md) | Reads project guidance and recent sessions; writes only the changes the user approves |
| [codebase-design](../skills/codebase-design/SKILL.md) | `DESIGN-IT-TWICE.md` needs at least three parallel subagents |
| [research](../skills/research/SKILL.md) | Uses a research subagent and access to primary sources |
| [diagram-design](../skills/diagram-design/SKILL.md) | Bundled checks use Python. PNG export uses Playwright and Chromium |
| [drawio](../skills/drawio/SKILL.md) | Produces native `.drawio` files. PNG/SVG/PDF export and Mermaid conversion need the draw.io Desktop CLI. The bundled validator needs Python 3 and can use `xmllint` |
| [skill-creator](../skills/skill-creator/SKILL.md) | Parallel evals need subagents. Packaging needs Python with PyYAML and the `present_files` tool. Description optimization requires `claude -p` |
| [frontend-design](../skills/frontend-design/SKILL.md) | Design guidance included in basic setup |
| [verification-planning](../skills/verification-planning/SKILL.md) | Uses `ub-mode` for implementation and delegates research when evidence is missing |
| [ub-mode](../skills/ub-mode/SKILL.md) | Uses project checks or the [optional quality-gate programs](plugins.md#suggested-not-installed) |

## The grill skills

`grilling` runs the interview. The project's `grill-me` calls `grilling`.
`grill-with-docs` calls both `grilling` and `domain-modeling` to record
decisions and glossary terms as you go.

Antigravity has a built-in `/grill-me` command with the same name as the
project skill. For `/grill-me`, check the active source in *Customizations*
or `/skills` and confirm that the project version hands off to `grilling`.
[Built-in `/grill-me`](https://antigravity.google/docs/commands/grill-me/)

## Where clients look for skills

All four clients use the Agent Skills format.
Each skill has a directory with a `SKILL.md` that declares its `name` and
`description`. Three symlink trees handle project discovery, and `setup.sh`
makes copies in the profile. [Agent Skills specification](https://agentskills.io/specification)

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
installer makes independent copies in the profile.

In Antigravity, check *Customizations* or `/skills` to see which copy is
active. In the CLI, a skill of the same name under
`~/.gemini/antigravity-cli/skills/` or `~/.gemini/skills/` can take priority
over `~/.gemini/config/skills/`. In Kiro, check *Agent Skills*.
[Antigravity discovery and precedence](https://antigravity.google/docs/customization-discovery/) · [Kiro skills](https://kiro.dev/docs/skills/)

The project links and `setup.sh` cover every skill in `skills/`.
There is no exclusion list.

## Migrate to `GLOSSARY.md`

If your project used the earlier `domain-modeling` or `grill-with-docs`
glossary convention, run `git mv CONTEXT.md GLOSSARY.md` in each directory
where the skills created a `CONTEXT.md`. If you also used a context map,
rename `CONTEXT-MAP.md` to `GLOSSARY-MAP.md` and update its links to the
renamed glossaries.
