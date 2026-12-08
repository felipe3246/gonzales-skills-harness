# Plugins

Find the eight optional plugins, the installation commands for each client,
and suggestions for manual setup.

In Claude Code and Codex, an install from the real catalogs is Pending; the tests run setup against fake vendor CLIs. The two Kiro Powers, `context7` and `terraform`, are Installed (Kiro CLI), with activation Pending. A signed-in catalog install in Antigravity is Pending. [Verification status](verification.md#plugins) · [Pending checks](verification.md#pending-checks)

## Install the catalog plugins

Pass `--no-plugins` to skip the catalog. Either option, `--with-plugins` or
`--no-plugins`, skips the plugin question. [Install](../README.md#install) · [Installer options](installer.md#options)

`--with-plugins` installs the catalog packages below. Claude Code registers
`anthropics/claude-plugins-official` with `--scope user` and uses
`claude plugin install ... --scope user -y`. Codex registers the Anthropic
marketplace and the separate Superdesign marketplace when needed by its
selection. For manual setup, register the repository with
`/plugin marketplace add anthropics/claude-plugins-official` in Claude Code or
`codex plugin marketplace add anthropics/claude-plugins-official` in Codex.

Setup requests all eight plugins for both Claude Code and Codex. It requests
`context7` and `superpowers` for Antigravity, and `context7` and `terraform`
for Kiro. The other Antigravity and Kiro cells describe manual setup or
point to the bundled skill.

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
[Catalog sources, manifests, and licenses](references.md#optional-installer-catalog)

When using Superpowers with this harness, apply its TDD technique during
`ub-mode`'s *First Make it Work* phase and its systematic debugging technique
when fixing root causes. [Coding guidelines](../guidelines/AGENTS.md)

Antigravity's partner marketplace requires an active CLI sign-in. In the
App or IDE, use the Antigravity marketplace. Kiro CLI added `powers install`
in 2.25.0. Kiro documents Power loading in the V3 chat engine. Start that
engine with `kiro-cli chat --v3`. Documented; activation is Pending ([Verification status](verification.md#plugins)).
Kiro IDE 1.4.26+ shows Powers installed from the CLI in its *Powers* panel,
where you can also install them directly.
[Antigravity marketplace](https://antigravity.google/docs/marketplace/) · [Kiro CLI 2.25.0](https://kiro.dev/changelog/cli/2-25/) · [Kiro Powers installation](https://kiro.dev/docs/powers/installation/)

Configure standalone MCP servers in `~/.gemini/config/mcp_config.json`
(Antigravity) or `~/.kiro/settings/mcp.json` (Kiro). Check existing server
entries before enabling the same integration through a catalog package.
Kiro CLI 3.7.0+ also discovers skills served by compatible MCP servers,
using names such as `mcp/docs::pdf-forms`.
[Antigravity MCP](https://antigravity.google/docs/mcp/) · [Kiro MCP](https://kiro.dev/docs/mcp/) · [Kiro CLI 3.7.0](https://kiro.dev/changelog/cli/3-7/)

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

  In Codex. Installed: the Codex CLI registered the marketplace and listed the plugin outside a session. Running the install and repeating the check are Pending. [Verification status](verification.md#plugins)

  ```
  codex plugin marketplace add blader/humanizer
  codex plugin add humanizer@humanizer
  ```

  Antigravity and Kiro can use the repository's `SKILL.md` as a standalone
  skill. Place it in `humanizer/` under the corresponding [project skill
  directory](skills.md#where-clients-look-for-skills) or [profile skill directory](../README.md#what-a-run-changes-in-your-profile).

[Manual tool sources and licenses](references.md#manual-options)
