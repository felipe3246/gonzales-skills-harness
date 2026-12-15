# Plugins

Find the eight optional plugins, the installation commands for each client,
and suggestions for manual setup.

## Install the catalog plugins

Pass `--no-plugins` to skip the catalog. Either option, `--with-plugins` or
`--no-plugins`, skips the plugin question. [Install](../README.md#install) · [Installer options](installer.md#options)

`--with-plugins` installs the catalog plugins below. Claude Code registers
`anthropics/claude-plugins-official` with `--scope user` and uses
`claude plugin install ... --scope user -y`. Codex registers the Anthropic
marketplace and the separate Superdesign marketplace. For manual setup,
register the repository with
`/plugin marketplace add anthropics/claude-plugins-official` in Claude Code or
`codex plugin marketplace add anthropics/claude-plugins-official` in Codex.

Setup requests all eight plugins for both Claude Code and Codex. It requests
`context7` and `superpowers` for Antigravity, and `context7` and `terraform`
for Kiro. The other Antigravity and Kiro cells describe manual setup or
point to the bundled skill.

| Plugin | What it does | Claude Code | Codex | Antigravity | Kiro |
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
in 2.25.0.
Kiro IDE 1.4.26+ shows Powers installed from the CLI in its *Powers* panel,
where you can also install them directly.
[Antigravity marketplace](https://antigravity.google/docs/marketplace/) · [Kiro CLI 2.25.0](https://kiro.dev/changelog/cli/2-25/) · [Kiro Powers installation](https://kiro.dev/docs/powers/installation/)

Configure standalone MCP servers in `~/.gemini/config/mcp_config.json`
(Antigravity) or `~/.kiro/settings/mcp.json` (Kiro). Check existing server
entries before enabling the same integration through a catalog plugin.
Kiro CLI 3.7.0+ also discovers skills served by compatible MCP servers,
using names such as `mcp/docs::pdf-forms`.
[Antigravity MCP](https://antigravity.google/docs/mcp/) · [Kiro MCP](https://kiro.dev/docs/mcp/) · [Kiro CLI 3.7.0](https://kiro.dev/changelog/cli/3-7/)

## Suggested, not installed

- **`ub-mode` companion programs** add optional checks and views. For each
  gate, the skill uses the project's own tool first, then a companion gate
  tool, with `jscpd` also available for duplication. If no tool works, the
  skill reviews without a measurement. [Install the gate tools](#install-the-gate-tools)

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

  In Codex. Checked with the Codex CLI outside a session: the marketplace was registered and the plugin listed. [Verification status](verification.md#plugins)

  ```
  codex plugin marketplace add blader/humanizer
  codex plugin add humanizer@humanizer
  ```

  Antigravity and Kiro can use the repository's `SKILL.md` as a standalone
  skill. Place it in `humanizer/` under the corresponding [project skill
  directory](skills.md#where-clients-look-for-skills) or [profile skill directory](../README.md#what-a-run-changes-in-your-profile).

### Install the gate tools

Clone the three tools into the same parent folder so `mutator` has the
`crapper` checkout next to it. `pip install dryer` and `pip install mutator`
fetch unrelated packages.

```sh
git clone https://github.com/unclebob/crapper
git clone https://github.com/unclebob/dryer
git clone https://github.com/unclebob/mutator
```

Each launcher creates a `.venv` inside its checkout and installs
dependencies from PyPI only when the checkout has no executable
`.venv/bin/python`. In both recorded runs, an unconstrained first launch
installed `tree-sitter-language-pack` 2.2.0. Every Python analysis with
that version exited 1 with `ImportError: cannot import name 'download'`.
Version 2.0.0 removed the `download` and `get_parser` functions the checkouts
import.
[Tree-sitter Language Pack 2.0.0 release notes](https://github.com/xberg-io/tree-sitter-language-pack/releases/tag/v2.0.0)

Use the 1.29.0 constraint below on the first launch of each tool. The
constraint was checked at [the recorded revisions](verification.md#plugins)
on macOS arm64 with Python 3.15.2. Set `gate_dir` to the absolute path of
the parent folder, as in the first line of the block. Use a path without
spaces because pip splits the `PIP_CONSTRAINT` value on whitespace. Check
your revisions with `git -C "$gate_dir/crapper" rev-parse HEAD` and repeat
with `dryer` and `mutator` in place of `crapper`. At another revision,
platform or Python version, the steps are unverified and the constraint
may no longer apply.

Python runs that generate coverage, including default `crapper` and
`mutator`, execute the project's tests and `pip install` missing `coverage`.
If the project selects pytest, those runs also install `pytest` when it is
missing.
[Crapper coverage requirements](https://github.com/unclebob/crapper/blob/fdd0c01387e4211c74b23c2cdd11c06d90883838/README.md#what-each-language-counts)

The coverage runner looks for `.venv/bin/python`, then `venv/bin/python`, in
the nearest folder holding `pyproject.toml`, `setup.cfg`, `setup.py`,
`pytest.ini` or `tox.ini`, otherwise in the project root. Without either, it
uses the `python3` on `PATH`. Create the environment in that folder before
using the default runs.

The commands below use `crapper --no-coverage`, `dryer` and `mutator --scan`
to skip the tests and coverage-tool installs. Run this block yourself from
the project you want to check with `python3` 3.11 or later on `PATH`.
Replace `path/to/file.py` with a Python file from that project.

```sh
gate_dir=/absolute/path/to/gates
printf '%s\n' 'tree-sitter-language-pack==1.29.0' > "$gate_dir/gate-constraints.txt"
PIP_CONSTRAINT="$gate_dir/gate-constraints.txt" "$gate_dir/crapper/crapper" --no-coverage
PIP_CONSTRAINT="$gate_dir/gate-constraints.txt" "$gate_dir/dryer/dryer"
PIP_CONSTRAINT="$gate_dir/gate-constraints.txt" "$gate_dir/mutator/mutator" --scan path/to/file.py
```

The first constrained Python analysis downloads a parser bundle of about
28 MB, whichever tool runs first (`crapper` in the block above). On macOS,
the three checkouts share the cache at
`~/Library/Caches/tree-sitter-language-pack/v1.29.0/`. If the download times
out (`Download error: Failed to read download body: timeout: global`), run
the same command again. The first recorded run completed the
download on the next invocation, and the second had no timeout.

If a first launch failed for another reason, ran with a `python3` older than
3.11 or ran without the constraint, delete that checkout's `.venv` and repeat
the first launch.

To call a tool by name, put its checkout folder on `PATH` or put an
executable wrapper on `PATH` with a `#!/bin/sh` header and one command,
`exec "/absolute/path/to/dryer/dryer" "$@"`. A symbolic link fails because
the launcher uses its invocation path to find the checkout. If it created
a `.venv` beside the link, delete that environment. The setup notice
(unreleased, added after `v1.1.1`) checks for executable files on `PATH`.
A symbolic link and a launcher under an older `python3` can both satisfy
that check and fail when run. [Gate tool notice](installer.md#gate-tool-notice)

- In both recorded Python runs, `dryer` wrote `.metrics/dry.edn` without
  running tests.
- `crapper` wrote `.metrics/crap.edn`. Its default run executed the tests
  and wrote reports under `target/coverage/`, including
  `target/coverage/python/lcov.info`. Use `--no-coverage` for
  complexity alone or `--use-existing-coverage` to read the reports already
  on disk. Both options avoided running the tests.
  [Crapper coverage commands](https://github.com/unclebob/crapper/blob/fdd0c01387e4211c74b23c2cdd11c06d90883838/README.md#coverage-commands)
- Default `mutator` ran the tests, wrote `.metrics/mutate/` and used
  `target/mutation-workers/`. Use `--scan` to list mutation sites without
  running tests. `--no-coverage` and `--use-existing-coverage` avoided
  generating coverage and still ran mutation tests. Both recorded runs used
  these two options, and `crapper --use-existing-coverage`, only with
  `coverage` already installed.

Not confirmed in the recorded run: restoration from `target/mutator-backup/`
after an interrupted older run.
[Mutator workers](https://github.com/unclebob/mutator/blob/264dc965fa79b60942018143e7e323b517635a69/README.md#workers)

[jscpd installation](https://jscpd.dev/start/installation) ·
[Recorded gate tool runs](verification.md#plugins)

[Sources and licenses for manual options](references.md#manual-options)
