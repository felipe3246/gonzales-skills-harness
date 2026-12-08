# Gonzales Skills Harness

Skills, guidelines, subagents, and hooks curated by Felipe Gonzales for Claude Code, Codex, Kiro, and Antigravity, with a shared installer.

[Install](#install) · [Supported tools](#supported-tools) ·
[Contributing](#contributing) · [References](docs/references.md) ·
[License](#license)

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
- `hooks/` — deterministic hooks (git policy, canonical sources, diagram
  validation, PreCompact snapshot, scratch cleanup) and
  `hooks/install_hooks.py`. The installer merges managed entries into each
  client's own hook file, and `setup.sh` calls it for each selected client. This repository
  registers its project hooks in `.claude/settings.json`, `.codex/hooks.json`,
  `.kiro/hooks/` and `.agents/hooks.json`. Observed with a mock API in Claude
  Code and Codex for the Git guard, and in Claude Code for the Stop reminder.
  Installed in Kiro and Antigravity, with session checks Pending.
  [Per-client verification](docs/verification.md#hooks)
- `setup.sh` installs, per client, user-scope copies of the skills, a marked
  block of guidelines, the four subagents and the profile hooks. It can also
  install each client's selected catalog packages.
- `docs/steering-modes.md` — output styles, the per-run unattended append
  (`guidelines/unattended-append.md`) and the model/effort dials per client.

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

Subagent discovery and activation were Observed with a mock API in Claude Code and Codex. Profile subagents are Installed in Kiro and Antigravity (installer tests), with session checks Pending. [Subagents](docs/subagents.md) · [Verification status](docs/verification.md#subagents)

## Guidelines

[Guidelines](docs/guidelines.md)

## Supported tools

Use `drawio` for a `.drawio` file you can keep editing in diagrams.net or a
diagram with AWS icons. Use `diagram-design` for HTML with inline SVG or a
standalone SVG export. Select a skill in the table for its description and
instructions.

| Skill | Claude Code | Codex | Kiro | Antigravity | Runtime requirements |
|---|---|---|---|---|---|
| [grill-me](skills/grill-me/SKILL.md) | Manual | Manual | Slash or description | Shares `/grill-me` with a built-in command | Project skill calls `grilling` |
| [grill-with-docs](skills/grill-with-docs/SKILL.md) | Manual | Manual | Slash or description | Slash invocation documented for skills | Uses `grilling` and `domain-modeling` |
| [grilling](skills/grilling/SKILL.md) | Agent Skill | Agent Skill | Agent Skill | Agent Skill | User interaction |
| [domain-modeling](skills/domain-modeling/SKILL.md) | Agent Skill | Agent Skill | Agent Skill | Agent Skill | Workspace file access |
| [handoff](skills/handoff/SKILL.md) | Manual | Manual | Slash or description | Slash invocation documented for skills | Workspace file access |
| [teach](skills/teach/SKILL.md) | Manual | Manual | Slash or description | Slash invocation documented for skills | Maintains learning files in the working directory |
| [reflect](skills/reflect/SKILL.md) | `/reflect` | `$reflect` in `codex exec` | Chat activation pending | Chat activation pending for standalone and plugin skills | Reads project guidance and recent sessions; writes only the changes the user approves |
| [codebase-design](skills/codebase-design/SKILL.md) | Agent Skill | Agent Skill | Agent Skill | Agent Skill | `DESIGN-IT-TWICE.md` needs at least three parallel subagents |
| [research](skills/research/SKILL.md) | Delegation | Delegation available. Skill run unverified | Delegation | Delegation | Uses a research subagent and access to primary sources |
| [diagram-design](skills/diagram-design/SKILL.md) | Agent Skill | Agent Skill | Agent Skill | Agent Skill | Bundled checks use Python. PNG export uses Playwright and Chromium |
| [drawio](skills/drawio/SKILL.md) | Agent Skill | Agent Skill | Agent Skill | Agent Skill | Produces native `.drawio` files. PNG/SVG/PDF export and Mermaid conversion need the draw.io Desktop CLI. The bundled validator needs Python 3 and can use `xmllint` |
| [skill-creator](skills/skill-creator/SKILL.md) | Agent Skill | Agent Skill | Agent Skill | Agent Skill | Parallel evals need subagents. Packaging needs Python with PyYAML and the `present_files` tool. Description optimization requires `claude -p` |
| [frontend-design](skills/frontend-design/SKILL.md) | Agent Skill | Agent Skill | Agent Skill | Agent Skill | Design guidance included in basic setup |
| [verification-planning](skills/verification-planning/SKILL.md) | Agent Skill | Agent Skill | Agent Skill | Agent Skill | Uses `ub-mode` for implementation and delegates research when evidence is missing |
| [ub-mode](skills/ub-mode/SKILL.md) | Agent Skill | Agent Skill | Agent Skill | Agent Skill | Uses project checks or the optional quality-gate tools below |

If your project used the earlier `domain-modeling` or `grill-with-docs`
glossary convention, run `git mv CONTEXT.md GLOSSARY.md` in each directory
where the skills created a `CONTEXT.md`. If you also used a context map,
rename `CONTEXT-MAP.md` to `GLOSSARY-MAP.md` and update its links to the
renamed glossaries.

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

[Skill sources and licenses](docs/references.md#bundled-materials)

Felipe Gonzales originally imported material from Fabio Akita's `my-skills`
for personal use. Permission to redistribute Akita's material in
`verification-planning` and `reflect` remains unconfirmed.
[Source and reuse guidance](docs/references.md#fabio-akitas-my-skills)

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
| `playwright` | Automates browsers and reads screenshots, network activity, and console output | `/plugin install playwright@claude-plugins-official` | `codex plugin add playwright@claude-plugins-official` | Configure Microsoft's Playwright MCP. [Microsoft](https://github.com/microsoft/playwright-mcp#getting-started) | Configure the same server from the [Kiro MCP directory](https://kiro.dev/mcp/#mcp-playwright) |
| `ralph-loop` | Repeats a task in the same session until completion or cancellation | `/plugin install ralph-loop@claude-plugins-official` | `codex plugin add ralph-loop@claude-plugins-official` | Adapt the `Stop` hook, local state, transcript access, and cancellation | Adapt the `Agent Stop` hook, state, transcript access, continuation, and cancellation. [Kiro hooks](https://kiro.dev/docs/hooks/types/#agent-stop) |
| `superdesign` | Builds and compares designs for pages, slides, and posters on a canvas | `/plugin install superdesign@claude-plugins-official` | `codex plugin marketplace add superdesigndev/superdesign-skill`<br>`codex plugin add superdesign@superdesign` | Add the vendor's skill and CLI, then run `superdesign login` | Add the vendor's skill and CLI, then run `superdesign login`. [Superdesign](https://github.com/superdesigndev/superdesign-skill) |
| `superpowers` | Provides workflows for brainstorming, planning, TDD, debugging, and code review | `/plugin install superpowers@claude-plugins-official` | `codex plugin add superpowers@openai-api-curated` | `agy plugin install superpowers@antigravity-plugins-partners` | Import the vendor's skills and adapt startup behavior from Claude's `SessionStart` hook. [Skills and hooks](https://github.com/obra/superpowers) |
| `terraform` | Accesses Terraform Registry providers, modules, policies, and HCP Terraform workspaces | `/plugin install terraform@claude-plugins-official` | `codex plugin add terraform@claude-plugins-official` | Configure [HashiCorp's Terraform MCP server](https://github.com/hashicorp/terraform-mcp-server) | `kiro-cli powers install terraform`. The server runs in Docker. |

The `code-review` plugin provides `/code-review`. Claude Code bundles
`/simplify`. The Playwright MCP needs Node.js 20+ for `npx`.
[Code review plugin](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/code-review) · [Claude Code skills](https://code.claude.com/docs/en/skills) · [Playwright MCP](https://github.com/microsoft/playwright-mcp)

In `superdesign@superdesign`, the first name identifies the plugin and the
second identifies its marketplace.
[Catalog sources, manifests, and licenses](docs/references.md#optional-installer-catalog)

When using Superpowers with this harness, apply its TDD technique during
`ub-mode`'s *First Make it Work* phase and its systematic debugging technique
when fixing root causes. [Coding guidelines](guidelines/AGENTS.md)

Antigravity's partner marketplace requires an active CLI sign-in. In the
App or IDE, use the Antigravity marketplace. Kiro CLI added `powers install`
in 2.25.0. Kiro documents Power loading in the V3 chat engine. Start that
engine with `kiro-cli chat --v3`. Documented. Activation Pending.
[Verification status](docs/verification.md#plugins)

Kiro IDE 1.4.26+ shows Powers installed from the CLI in its *Powers* panel,
where you can also install them directly.
[Antigravity marketplace](https://antigravity.google/docs/marketplace/) · [Kiro CLI 2.25.0](https://kiro.dev/changelog/cli/2-25/) · [Kiro Powers installation](https://kiro.dev/docs/powers/installation/)

Configure standalone MCP servers in `~/.gemini/config/mcp_config.json`
(Antigravity) or `~/.kiro/settings/mcp.json` (Kiro). Check existing server
entries before enabling the same integration through a catalog package.
Kiro CLI 3.7.0+ also discovers skills served by compatible MCP servers,
using names such as `mcp/docs::pdf-forms`.
[Antigravity MCP](https://antigravity.google/docs/mcp/) · [Kiro MCP](https://kiro.dev/docs/mcp/) · [Kiro CLI 3.7.0](https://kiro.dev/changelog/cli/3-7/)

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

- **`ub-mode` companion tools** add optional checks and views. The skill
  uses project checks when these tools are unavailable.

  - [`crapper`](https://github.com/unclebob/crapper) — CRAP / complexity /
    coverage per function
  - [`dryer`](https://github.com/unclebob/dryer) — structural duplication
  - [`mutator`](https://github.com/unclebob/mutator) — mutation testing
  - [`uml-viewer`](https://github.com/unclebob/uml-viewer) — live UML /
    coverage / CRAP / mutation view

- **`humanizer`** revises AI-sounding prose while keeping its meaning.
  [Skill and installation](https://github.com/blader/humanizer)

  In Claude Code

  ```
  /plugin marketplace add blader/humanizer
  /plugin install humanizer@humanizer
  ```

  In Codex. Installed, with a repeat Pending. [Verification status](docs/verification.md#plugins)

  ```
  codex plugin marketplace add blader/humanizer
  codex plugin add humanizer@humanizer
  ```

  Antigravity and Kiro can use the repository's `SKILL.md` as a standalone
  skill. Place it in `humanizer/` under one of the corresponding project
  or user skill directories above.

[Manual tool sources and licenses](docs/references.md#manual-options)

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
