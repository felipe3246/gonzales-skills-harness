# Verification

This page records what each client has loaded or run, what the installer
checks cover, and which checks are still pending.

## State words

- **Observed.** Seen in a session of the client. The cell or sentence says
  whether the model API was a mock or real.
- **Installed.** The automated tests checked the files the installer
  writes or ran the hooks directly, or a vendor CLI checked the files
  outside a session. The cell says which. It says nothing about a client
  reading them.
- **Documented.** The vendor documents it; it was not tried here.
- **Pending.** Needs a session, or another run, that nobody has run.

A cell or sentence uses the strongest of Observed, Installed and
Documented that holds, in that order. `Pending` says what is still missing
and may follow it ("Installed. Activation Pending"). `Pending` stands
alone when none of the three holds. A cell about a feature the client
does not have carries the sentence and no state word. A fact read in a
client's source code carries the file path and no state word.

## Support matrix

Each cell separates three claims: the client **finds** the file
(discovery), **loads** it when expected (activation) and **changes behavior**
(effect). Session evidence comes from the tables below and the [hook checks](#hooks).

| Area | Claude Code | Codex | Kiro | Antigravity |
|---|---|---|---|---|
| Root `AGENTS.md` (project) | Documented. Root file discovery in a clean clone. Interactive discovery Pending. | Pending. Root file discovery in an interactive session. | Pending. Root file discovery in an interactive session. | Pending. Root file discovery in an interactive session. |
| Guidelines (profile) | Observed with a mock API. Discovery and activation put the full installed body in the request. Effect Pending. | Observed with a mock API. Discovery and activation put the full installed body in the request. Effect Pending. | Installed (installer tests). Discovery, activation and effect Pending in a session. | Installed (installer tests). Discovery, activation and effect Pending in a session. |
| Rules (project) | Observed once during development. Activation of `docs-parity` when reading `README.md`. The record does not say whether the API was a mock or real. Interactive activation on matching and non-matching files Pending. | No glob rules: root pointers only | Documented. Glob-scoped activation on matching files. Interactive activation Pending. | Documented. Glob-scoped activation on matching files. Interactive activation Pending. |
| Skills (profile) | Observed with a mock API. Discovery and activation by name put the full [`/reflect` body](#skills-and-guidelines) in the request. Activation by request and effect Pending. | Observed with a mock API. Discovery and activation by name put the full [`$reflect` body](#skills-and-guidelines) in the request. Activation by request and effect Pending. | Installed (installer tests). Chat stopped at sign-in. Discovery, activation and effect Pending in chat. | Installed (`agy plugin validate --strict` counted 15 skills). Chat stopped at sign-in. Discovery, activation and effect Pending in chat. |
| Subagents (project, original four) | Observed with a mock API (original four roles). Discovery, activation and tool scope were recorded. Effect with a real model Pending. | Observed with a mock API (original four roles). Discovery and spawn (activation); tools inherited from the parent, while a read-only parent sandbox blocked writes by `verifier`. Effect with a real model Pending. | Installed (`kiro-cli agent upgrade --dry-run` read the original four project files). Discovery, activation and effect on permissions Pending in a signed-in V3 session; V2 session Pending. | Documented. Project subagent discovery. Discovery, activation and effect on tool limits Pending in a session. |
| Subagents (profile, original four) | Observed with a mock API (original four roles). All four listed (discovery). The spawned `researcher` received its installed prompt (activation). Effect Pending. | Observed with a mock API (original four roles). All four listed (discovery). The spawned `researcher` received its installed prompt (activation). Effect Pending. | Installed (installer tests). Discovery, activation and effect Pending in a session. | Installed (installer tests). Discovery, activation and effect Pending in a session. |
| Subagents (project, revised `coding-worker` and new reviewers) | Documented. Project discovery and read-only tool scope (`Read, Grep, Glob`) for `change-reviewer` and `adversarial-reviewer`. Discovery, activation and real-model effect via native project dispatch Pending in a session. | Documented. Project discovery; tools remain inherited from the parent and a read-only parent sandbox limits writes. Discovery, activation and real-model effect via native project dispatch Pending in a session. | Documented. Project discovery and `fs_write` deny rule for the two read-only reviewers. Kiro V2 compatibility for `change-reviewer` and `adversarial-reviewer`, and discovery, activation and effect on permissions in a signed-in V3 session, Pending. | Documented. Project discovery and `read_file` allowlist for the two read-only reviewers. Discovery, activation and effect on tool limits Pending in a signed-in session. |
| Subagents (profile, revised `coding-worker` and new reviewers) | Installed (installer tests: all six copies verified byte-identical to project projections, with collision refusal and repeat runs). Discovery, activation and real-model effect via native profile dispatch Pending in a session. | Installed (installer tests: all six copies verified byte-identical, with collision refusal and repeat runs). Tools remain inherited from the parent; a read-only parent sandbox limits writes. Discovery, activation and real-model effect via native profile dispatch Pending in a session. | Installed (installer tests: all six copies verified byte-identical, with collision refusal and repeat runs). Kiro V2 compatibility for `change-reviewer` and `adversarial-reviewer`, and discovery, activation and effect on permissions in a signed-in V3 session, Pending. | Installed (installer tests: all six copies verified byte-identical, with collision refusal and repeat runs). Discovery, activation and effect on tool limits Pending in a signed-in session. |
| Hooks (profile and project) | Observed with a mock API. The portable registration invoked both Git guards and the profile-only registration invoked one (activation). The Git guard delivered one denial per run (effect). At `Stop`, the scratch reminder sent the registered path once (activation and effect). Interactive hook checks and execution of the diagram validator, `guard_canonical_sources` and PreCompact snapshot are Pending. Stop pruning Pending. | Observed with a mock API. Both trusted portable Git guards ran and the profile-only Git guard ran once after trust review (activation). The Git guard delivered one denial per run (effect). Execution of the diagram validator, scratch reminder and `guard_canonical_sources` is Pending. Stop pruning Pending. | Installed (installer tests). A signed-out session exposed no hook. Discovery, activation and effect Pending in a session that exposes hooks. Stop pruning Pending. | Installed (installer tests). Discovery, activation and effect Pending in a session. Stop pruning Pending. |
| Output styles and per-run append | Observed with a mock API. The selected custom style and the per-run append reached the request in separate runs (discovery and activation). Effect Pending. | Observed with a mock API. The selected config profile and the per-run append reached the request in separate runs (discovery and activation). Effect Pending. | Kiro documents no output-style equivalent. Documented (activation): per-run instructions prepended on stdin or supplied in a custom agent. Activation and effect Pending in a signed-in session. | Antigravity documents no output-style equivalent. Documented (activation): per-run instructions supplied in the `-p` prompt or in a custom agent. Activation and effect Pending in a signed-in session. |

## Pending checks

Kiro and Antigravity sessions are reserved for manual checks by the repository
owner.

See the references page for [license terms that still need confirmation](references.md#terms-still-unconfirmed).

### Claude Code

- **Project instructions.** Pending. Check root `AGENTS.md` discovery in an
  interactive session in a clean clone and one with a local `CLAUDE.md`, starting
  at the root and in a subdirectory. The documented clean-clone case excludes
  `CLAUDE.md`, `.claude/CLAUDE.md` and `CLAUDE.local.md` in the working directory
  and its ancestors. [Project map](../AGENTS.md#claudemd-coexistence)
- **Rules.** Pending. Check glob-scoped rule activation in an interactive session
  on matching and non-matching files.
  [Development observation](#project-instructions-and-rules)
- **Guidelines.** Documented. In a clean clone that reads `AGENTS.md`, Claude Code
  loads nested files on demand when it reads files under their directory. Pending.
  Check when `guidelines/AGENTS.md` loads in a session.
- **Guidelines, skills, steering and subagents.** Pending. Check whether a real
  model follows the guidelines, the `reflect` body started by name, the unattended
  appendix and the installed `researcher` prompt.
  [Profile acceptance](#skills-and-guidelines)
- **Guidelines.** Pending. Request a delegation without naming `TEAMS.md` and
  check that the lead agent reads the project charter and passes the acceptance
  criterion to the child. [Team charter](../TEAMS.md) · [Using T3 Code](t3-code.md)
- **Skills.** Pending. Check the reflection and approval workflow of `reflect`
  with a real model.
- **Skills.** Pending. Observe a skill starting by request when the model selects
  it from its description. All recorded skill starts used a mock API and were
  by name. Several runs started `reflect`. One of the `963c788` sessions also
  started `diagram-design`, `drawio`, `skill-creator` and `ub-mode`, and the next
  request contained all five full bodies. [Skill checks](#skills-and-guidelines)
- **Subagents.** Pending. Repeat the CLI checks after the Markdown generated
  copies began quoting `name` as a string. [Parser and CLI checks](#subagents)
- **Subagents.** Pending. Check whether a real model follows the subagent prompts
  when dispatched via native project or profile definitions.
  [Discovery, tools, inheritance and return channel](#subagents)
- **Subagents (revised `coding-worker`, `change-reviewer`, `adversarial-reviewer`).**
  Pending. Check discovery, activation, read-only tool scope (`Read, Grep, Glob`
  on both reviewers) and real-model behavior via native project and profile
  dispatch. Explicit-prompt T3 Code pilots did not test native file discovery or
  native tool enforcement. [Subagent checks](#subagents)
- **Subagents.** Pending. Run them in an interactive session.
- **Subagents.** Pending. Check discovery when Markdown frontmatter starts with a
  UTF-8 BOM before the opening `---` or has trailing spaces on a delimiter. The
  name check skips both forms.
- **Hooks.** Pending. Run the hooks in an interactive session.
- **Hooks.** Pending. Run hooks beyond the two Observed cases, the Git guard
  denial for `git commit --dry-run` with an AI trailer and the scratch reminder.
  [Hook checks](#hooks)
- **Hooks.** Pending. Confirm that PreCompact prunes and can check a folder
  recorded in a snapshot. [Hook checks](#hooks)
- **Hooks.** Pending. Confirm Stop pruning in a session. [Hook checks](#hooks)
- **Steering modes.** Pending. Start the session for a loop such as `ralph-loop`
  with the unattended append flag and exercise the loop in that session.
- **Steering modes.** Pending. Check how a real model follows the steering
  instructions.
- **Plugins.** Pending. Run the two Claude Code humanizer commands.
  [Command record](#plugins)
- **Plugins.** Pending. Run `--with-plugins` against the real catalog and
  repeat the run. No recorded run installed the catalog plugins with the real
  CLI: the tests use fake vendor CLIs, and an earlier run installed a local
  test plugin. [Earlier runs](#earlier-runs)

### Codex

- **Project instructions.** Pending. Check root `AGENTS.md` discovery in an
  interactive session in a clean clone and one with a local `CLAUDE.md`, starting
  at the root and in a subdirectory.
- **Rules.** Pending. Check discovery of the rule pointers in the root `AGENTS.md`
  in an interactive session.
- **Guidelines, skills, steering and subagents.** Pending. Check whether a real
  model follows the guidelines, the `reflect` body started by name, the unattended
  appendix and the installed `researcher` prompt.
  [Profile acceptance](#skills-and-guidelines)
- **Guidelines.** Pending. Request a delegation without naming `TEAMS.md` and
  check that the lead agent reads the project charter and passes the acceptance
  criterion to the child. [Team charter](../TEAMS.md) · [Using T3 Code](t3-code.md)
- **Skills.** Pending. Check the reflection and approval workflow of `reflect`
  with a real model.
- **Skills.** Pending. Observe a skill starting by request when the model selects
  it from its description. The only skill with a recorded start is `reflect`, by
  name with a mock API. [Skill checks](#skills-and-guidelines)
- **Skills.** Pending. Run `research` with a subagent.
  [Subagent checks](#subagents)
- **Subagents.** Pending. Check whether a real model follows the subagent prompts
  when dispatched via native project or profile definitions.
  [Discovery, tools, inheritance and return channel](#subagents)
- **Subagents (revised `coding-worker`, `change-reviewer`, `adversarial-reviewer`).**
  Pending. Check discovery, activation and real-model behavior via native project
  and profile dispatch, plus write prevention under a read-only parent sandbox
  (`-s read-only`) while tools remain inherited. Give a native `change-reviewer`
  a small frozen patch by path and record whether it can read it without a shell.
  If it cannot, give it the diff, sources and rules inline and check whether it
  can cite the affected line. [Subagent checks](#subagents)
- **Subagents.** Pending. Run them in an interactive session.
- **Subagents.** Pending. Check which copy is picked when a project subagent and a
  profile subagent have the same name. The copies in this repository are identical
  until one of them changes.
- **Hooks.** Pending. Run the hooks in an interactive session.
- **Hooks.** Pending. Run the diagram validator, scratch reminder and
  `guard_canonical_sources`. The run at `b6adab6` recorded “the remaining four
  hooks” after the profile Git guard ran. The project Git guard ran later at
  `e2ee96a`. [Hook checks](#hooks)
- **Hooks.** Pending. Confirm Stop pruning in a session. [Hook checks](#hooks)
- **Steering modes.** Pending. Check how a real model follows the steering
  instructions.
- **Plugins.** Pending. Repeat the check of the two humanizer commands and
  record the Codex version, and run the install itself, which the recorded
  check did not do. [Command record](#plugins)
- **Plugins.** Pending. Run `--with-plugins` against the real catalogs and
  repeat the run. No recorded run installed the catalog plugins with the real
  CLI: the tests use fake vendor CLIs, an earlier check registered
  marketplaces and listed their plugins, and an earlier run installed a local
  test plugin. [Command record](#plugins) · [Earlier runs](#earlier-runs)

### Kiro

- **Project instructions.** Pending. Check root `AGENTS.md` discovery in an
  interactive session in a clean clone and one with a local `CLAUDE.md`, starting
  at the root and in a subdirectory.
- **Rules.** Glob-scoped rule activation on matching files is Documented.
  Interactive checks on matching and non-matching files are Pending.
- **Guidelines.** Installed by the automated tests. Discovery, activation and
  effect in a session are Pending.
- **Guidelines.** Documented. Kiro includes nested `AGENTS.md` files as
  always-included steering, so opening the project may also load
  `guidelines/AGENTS.md` alongside the profile copy. Pending. Check this in a
  session.
- **Guidelines.** Pending. Request a delegation without naming `TEAMS.md` and
  check that the lead agent reads the project charter and passes the acceptance
  criterion to the child. [Team charter](../TEAMS.md) · [Using T3 Code](t3-code.md)
- **Skills.** Pending. In signed-in V3 chat, check discovery, activation and
  whether `reflect` starts only by name. [Skill checks](#skills-and-guidelines)
- **Skills and rules.** Pending. In signed-in V3 chat, confirm the project and
  profile skill sources in this clone and an empty project, and check which rules
  load.
- **Skills, rules and plugins.** Pending. In a reserved IDE session, check
  discovery, rule loading and whether the installed Power appears in the panel.
- **Skills.** Pending. Place a third-party skill with the same `name` as an
  installed skill at the destination and run setup. The review confirmed that its
  backup keeps `SKILL.md` under the skills folder as
  `<name>.bak-<timestamp>/SKILL.md`. Record which source the client shows and
  whether it discovers both copies.
- **Skills.** Pending. In signed-in chat, start `grill-me`, `grill-with-docs`,
  `handoff` and `teach` by name and by request. Also exercise a skill that reads a
  bundled reference and `research` with a subagent.
- **Subagents.** Pending. Check which copy is picked when a project subagent and a
  profile subagent have the same name. The copies in this repository are identical
  until one of them changes.
- **Subagents.** Pending. Check discovery, activation and permissions of project
  and profile subagents in a signed-in V3 session. [Subagent checks](#subagents)
- **Subagents.** Pending. Check in a V2 session that the engine skips the three
  original V3-only subagents (`researcher`, `verifier`, `interface-designer`).
  [CLI check](#subagents)
- **Subagents (revised `coding-worker`, `change-reviewer`, `adversarial-reviewer`).**
  Pending. Run `kiro-cli agent upgrade --dry-run` on the six-role `.kiro/agents/`
  directory to check V2 compatibility for the new names, and check discovery,
  activation and `fs_write` deny permissions for project and profile definitions
  in a signed-in V3 session. [Subagent checks](#subagents)
- **Hooks.** Pending. Check discovery, activation and effect in a session that
  exposes hooks. [Signed-out check](#hooks)
- **Hooks.** Pending. Check in a session that `"enabled": false` on an installed
  hook turns that hook off. The field is Documented.
- **Hooks.** Pending. Measure execution and combined feedback with both project
  and profile Git guards registered.
- **Hooks.** Pending. Check the profile Git guard in a session after using
  `--use-profile-git-guard`. [Offline check](#hooks)
- **Hooks.** Pending. Check whether the scratch reminder starts another turn in a
  Kiro session. [Stop behavior](../hooks/README.md#known-limitations)
- **Hooks.** Pending. Confirm Stop pruning in a session. [Hook checks](#hooks)
- **Steering modes.** Pending. Exercise both per-run routes in signed-in chat,
  with the unattended instructions prepended on stdin and with those instructions
  in a custom agent. [Steering modes](steering-modes.md)
- **Plugins.** Pending. Run a signed-in catalog install and check whether the
  installed Powers activate in V3 chat. [Catalog checks](#plugins)
- **Plugins.** Pending. Record whether the CLI asks for interaction during the
  first signed-in install.
- **Plugins.** Pending. Run a Context7 library lookup in a session.
- **Plugins.** Pending. Run a public Terraform provider lookup through Docker in a
  session.

### Antigravity

- **Project instructions.** Pending. Check root `AGENTS.md` discovery in an
  interactive session in a clean clone and one with a local `CLAUDE.md`, starting
  at the root and in a subdirectory.
- **Rules.** Glob-scoped rule activation on matching files is Documented.
  Interactive checks on matching and non-matching files are Pending.
- **Guidelines.** Installed by the automated tests. Discovery, activation and
  effect in a session are Pending.
- **Guidelines.** Pending. Request a delegation without naming `TEAMS.md` and
  check that the lead agent reads the project charter and passes the acceptance
  criterion to the child. [Team charter](../TEAMS.md) · [Using T3 Code](t3-code.md)
- **Skills.** Pending. Check chat activation and whether `reflect` starts only by
  name for both standalone and plugin skills.
  [Skill checks](#skills-and-guidelines)
- **Skills.** `disable-model-invocation` is Documented for plugin skills. Its
  effect on standalone skills is Pending.
- **Skills and rules.** Pending. In a signed-in CLI session, confirm the project
  and profile skill sources in this clone and an empty project, and check which
  rules load.
- **Skills and rules.** Pending. In reserved sessions in both the App and IDE,
  check discovery, rule loading and chat activation.
- **Skills.** Pending. Place a third-party skill with the same `name` as an
  installed skill at the destination and run setup. The review confirmed that its
  backup keeps `SKILL.md` under the skills folder as
  `<name>.bak-<timestamp>/SKILL.md`. Record which source the client shows and
  whether it discovers both copies.
- **Skills.** Pending. In signed-in chat, start `grill-me`, `grill-with-docs`,
  `handoff` and `teach` by name and by request. Also exercise a skill that reads a
  bundled reference and `research` with a subagent. For `/grill-me`, confirm which
  copy answers and that it delegates to `grilling`.
- **Subagents.** Pending. Repeat the CLI checks after the Markdown generated
  copies began quoting `name` as a string. [Parser and CLI checks](#subagents)
- **Subagents.** Pending. Check which copy is picked when a project subagent and a
  profile subagent have the same name. The copies in this repository are identical
  until one of them changes.
- **Subagents.** Pending. Check discovery and activation of project and profile
  subagents and the effect of tool limits in a session. Check the documented write
  allowlist and inheritance of the parent's command prefixes, directory scopes and
  sandbox. [Signed-out check](#subagents)
- **Subagents (revised `coding-worker`, `change-reviewer`, `adversarial-reviewer`).**
  Pending. Check discovery, activation, `read_file` allowlist enforcement on the
  two reviewers and real-model behavior via native project and profile dispatch in
  a signed-in session. Give a native reviewer the paths to a small patch, its
  callers and the relevant rules. Check which inputs it can open with
  `read_file` and whether it reports a missing path when it cannot list files.
  The T3 pilots exercised explicit role briefs on an Antigravity model.
  [Subagent checks](#subagents)
- **Hooks.** Pending. Check discovery, activation and effect in a session,
  including whether `PostToolUse` output reaches the model.
- **Hooks.** Pending. Check in a session that `"enabled": false` on an installed
  hook turns that hook off. The field is Documented.
- **Hooks.** Pending. Measure execution and combined feedback with both project
  and profile Git guards registered.
- **Hooks.** Pending. Check the profile Git guard in a session after using
  `--use-profile-git-guard`. [Offline check](#hooks)
- **Hooks.** Pending. Confirm Stop pruning in a session. [Hook checks](#hooks)
- **Steering modes.** Pending. In a signed-in session, exercise both per-run
  routes, with the unattended instructions in the `-p` prompt and with those
  instructions in a custom agent. [Steering modes](steering-modes.md)
- **Plugins.** Pending. Install the catalog plugins while signed in and repeat the
  install. [Signed-out check](#plugins)
- **Plugins.** Pending. Record whether the CLI asks for interaction during the
  first signed-in install.
- **Plugins.** Pending. Run a Context7 library lookup in a session.
- **Plugins.** Pending. Run a Superpowers skill in a session.

### No specific client

- **GitHub Actions.** Pending. Confirm a scheduled run and a manual run of
  the upstream workflow. [Hosted workflow runs](#hosted-workflow-runs)
- **Hooks.** Pending. Run the last-client uninstall once in a disposable
  account and confirm the cleanup line and the removed folder. The tests
  replace the account-home lookup, so the cleanup has not run against a
  real account home. [Hook checks](#hooks)
- **Installer.** Pending. Run setup with the real util-linux `flock` program.
  [Lock helper checks](#installer)
- **Skills.** Pending. Open the `skill-creator` review page in a browser,
  directly and through a forwarded local port. Save feedback while typing
  and on submission, and confirm that `feedback.json` contains it. Confirm
  that a page at another origin cannot replace the file with a direct request.
  Check whether a click in an embedded review page submits a review.
  [Skill creator details](skills.md#skill-creator-details)

## Evidence

### Skills and guidelines

**Headless acceptance at `e2ee96a`.** `setup.sh --claude --codex
--no-plugins` installed into a disposable profile. The exported checkout
was deleted before Claude Code 2.1.334 and Codex CLI 0.173.0 opened an empty
Git project. Both clients sent the full guidelines, explicitly invoked
`reflect` body and unattended appendix to local API fixtures. Both listed
the four profile agents and sent the installed `researcher` prompt in a
child request. Responses were scripted. Model adherence is Pending.
[Steering modes](steering-modes.md)

The following checks used the skill definitions at `963c788` and
fresh profiles. Claude Code and Codex sent requests to a local API fixture
that returned a fixed acknowledgment. The observations cover the text sent
to the model. A model's execution of the reflection and approval workflow
is Pending.

| Client | Evidence |
|---|---|
| Claude Code 2.1.334 | In headless chat, `/reflect` loaded the full skill. A fresh session given only a matching description omitted `reflect` from the model's skill list and request body. With all five invocations and manual `/compact` in one continuous CLI process, the next request contained the full bodies of `reflect`, `diagram-design`, `drawio`, `skill-creator`, and `ub-mode`. The previous `diagram-design` at `46a52f0` retained only 19,922 of its 22,451 UTF-8 body bytes in the control session (outer whitespace excluded). |
| Codex CLI 0.173.0 | `$reflect` in `codex exec` included the full body. The literal `/reflect` and a description-matching prompt each omitted it in separate runs. |
| Kiro CLI 2.37.0, V3 chat | Both the explicit `/reflect` and the description-matching prompt stopped at sign-in. Discovery, activation and manual exclusivity in chat still need an authenticated session. |
| Antigravity CLI 1.5.23 | `agy plugin validate --strict --json` counted 15 skills with zero warnings or errors. Installing the local fixture produced one enabled plugin listing `reflect`. Both prompts stopped at sign-in with the standalone project skill and with the plugin. Chat activation and manual exclusivity still need a session for both layouts. |

The profile-only Git guard run also checked installed instructions. [Hook checks](#hooks)

The offline run checked the installed files. [Installer checks](#installer)

### Subagents

Verification for the original four roles ran at commit `71eea18` in disposable
profiles, on a scratch export of the commit. Local API mocks returned scripted
replies, so these runs show discovery, the tools each subagent received,
inheritance and the return channel for those four roles. They do not show that a
real model follows the prompts. A later commit changed the Markdown projections
to quote `name` as a string. The CLI runs were not repeated after that change.
Ruby Psych, `tomllib` and `json` parsed all 16 files to the same definitions
before and after it.

| Client | Evidence | Pending |
|---|---|---|
| Claude Code 2.1.334 | Headless `claude -p` with a Messages API mock. The `Agent` tool listed all four agents. `researcher` ran with `Read, WebFetch, WebSearch, Grep, Glob`, the parent's model and effort, and its body as the system prompt. Its Markdown reached the parent in the task notification, and no file was written. `verifier` received `Read, Bash` (this build offers no `Grep`/`Glob` alongside `Bash`) and ran `sync_project_configs.py --check`. Its `Write` call failed with "No such tool available". A `Bash` redirect wrote a scratch file because the parent allowed `Bash` | Interactive sessions and a real model |
| Codex CLI 0.173.0 | `codex exec` with a Responses API mock. `spawn_agent` listed all four agents as `agent_type`, including the hyphenated names. Each child received its body as a developer message, plus the parent's model, sandbox and tools. The `researcher` report reached the parent in `subagent_notification`, and no file was written. `verifier` ran the sync check. Its shell write succeeded under `workspace-write` and failed under `-s read-only` with "operation not permitted" | A real model |
| Kiro CLI 2.37.0 | Signed out, `kiro-cli agent upgrade --dry-run .kiro/agents` read the four files with 0 errors. It reported `coding-worker` as "already universal" and the other three as "v3-only", so the V2 engine skips them. `agent validate` and `agent list` require login | Discovery, activation and permissions in a signed-in V3 session |
| Antigravity CLI 1.5.13 | Signed out, `agy agents` printed nothing, and the log reported "not logged into Antigravity" | Discovery, activation and tool limits |

**Six-role catalog (revised `coding-worker`, `change-reviewer`, `adversarial-reviewer`).**
The canonical catalog now holds six roles (24 generated project files across the
four clients). `tests/test_agents.py` verifies all six sources and their 24
native projections (including read-only tool scopes for `change-reviewer` and
`adversarial-reviewer` in Claude Code, Kiro V3 `fs_write` deny and Antigravity,
and inherited tools in Codex). `tests/test_install_agents.py` and
`tests/test_setup.py` install all 24 profile copies into temporary profiles and
verify byte-for-byte identity, collision refusal across all clients with clean
retry, `--no-agents`, `--dry-run`, and unchanged repeat installs. Those
automated tests prove installation only (`Installed`), not client discovery,
activation or native real-model effect. Dispatching a task through T3 Code with
an explicit role brief likewise demonstrates explicit prompt dispatch, not native
discovery or activation of project or profile agent files.

| Client | Scope | Installation / projection | Discovery | Activation | Effect |
|---|---|---|---|---|---|
| Claude Code | Project (`.claude/agents/`) | Checked by `tests/test_agents.py` (`Read, Grep, Glob` on both reviewers) | Documented; session check Pending | Pending | Native real-model behavior Pending |
| Claude Code | Profile (`~/.claude/agents/`) | Installed (installer tests) | Documented; session check Pending | Pending | Native real-model behavior Pending |
| Codex | Project (`.codex/agents/`) | Checked by `tests/test_agents.py` (tools remain inherited; a read-only parent sandbox limits writes) | Documented; session check Pending | Pending | Native real-model behavior and `-s read-only` write check Pending |
| Codex | Profile (`~/.codex/agents/`) | Installed (installer tests) | Documented; session check Pending | Pending | Native real-model behavior and `-s read-only` write check Pending |
| Kiro | Project (`.kiro/agents/`) | Checked by `tests/test_agents.py` (`read` + `fs_write` deny on both reviewers); Kiro V2 compatibility for the new names Pending | Documented; signed-in V3 session Pending | Pending | Permissions and native real-model behavior Pending |
| Kiro | Profile (`~/.kiro/agents/`) | Installed (installer tests); Kiro V2 compatibility for the new names Pending | Documented; signed-in V3 session Pending | Pending | Permissions and native real-model behavior Pending |
| Antigravity | Project (`.agents/agents/`) | Checked by `tests/test_agents.py` (`read_file` on both reviewers) | Documented; signed-in session Pending | Pending | Tool limits and native real-model behavior Pending |
| Antigravity | Profile (`~/.gemini/config/agents/`) | Installed (installer tests) | Documented; signed-in session Pending | Pending | Tool limits and native real-model behavior Pending |

The profile acceptance and profile-only Git guard runs checked the original
four installed subagents in sessions. [Profile acceptance](#skills-and-guidelines) · [Hook checks](#hooks)

The offline run checked the installed files. [Installer checks](#installer)

#### T3 Code blind role pilots and runtime verification

**Baseline and full test suites (December 12, 2026).** Measured on uncommitted
snapshot `31e645a3` (full tree `31e645a365dcd96a2c450693b0cc75210362593f`, branch
base `864977d`) after the `change-reviewer` prompt adjustments below. Full
unmodified `unittest` suites ran on disposable tracked copies of `31e645a3`
(both exited 0; temporary copies removed afterward):

- Python 3.15.2: 518 tests run, 518 passed.
- macOS `/usr/bin/python3` 3.9.6: 518 tests run, 12 skipped, 506 passed.

Both suites returned the same counts on frozen tree `8c015262` after the
cleanup-tracing instruction and pilot evidence were integrated, and on tree
`f77f88a4` supplied for the independent whole-worktree adversarial review.

Source files, tests, disposable pilot fixtures and all four adversarial fixture
hashes (base, head and cumulative diff SHA-256 digests) were checked.

**Environment and dispatch scope.** Local CLIs installed on the test machine
were measured for environment context only—`t3 v0.1.15`, `agy 1.5.23`, Claude
Code `2.1.346` and `codex-cli 0.177.4`. Those local versions are not evidence of
native client discovery, native subagent activation or live native sessions.
Each blind pilot ran as a generic T3 Code delegated task. Its brief named a
file containing the canonical role prompt. T3 Code recorded these models:
`gemini-4-neon-xhigh` (Antigravity provider), `claude-opus-5-5` (`medium`
effort) and `claude-fable-5-2` (`medium` effort). No live native Kiro or
Antigravity client session was run.

**Charter-routing observation (recorded separately from reviewer verdicts).**
In an execution request asking for subagent-driven implementation and
independent Opus review without naming `TEAMS.md`, inspecting the stored initial
delegated message delivered to the first Task 1 Opus reviewer showed `TEAMS.md`,
task-specific decisions, the reviewed snapshot (`adcaa52`) and `DONE WHEN`.
The lead had already read the plan describing this check. Standalone native
charter discovery remains `Pending` across all four clients.
[Pending checks](#pending-checks)

**Blind pilot and runtime verification outcomes.** Reviewers received disposable
self-contained packets without answer keys, expected findings or prior verdicts.
All packets shared a checkout. Briefs restricted access to the assigned
packet. Across eleven reviewer sessions, including repeats, recorded file-read
targets stayed inside their assigned packets. Two sessions invoked the shell:
one searched its packet, and one ran `echo skip`. These instructions, together
with separate case folders, provided the blinding.
For each installer variant, the PR-form and worktree-form packets contained
identical source bytes and cumulative diffs. The worktree form also supplied
the earlier integrated task and the later unpublished task as separate deltas.

| Role and executed model (T3 explicit prompt) | Disposable case | Outcome and supporting observation |
|---|---|---|
| `coding-worker` (`gemini-4-neon-xhigh`) | Bounded `--dry-run` task | Returned `DONE` with all four report sections and diff self-review. 3 baseline tests passed; 5 new `--dry-run` tests failed before implementation and all 8 passed afterward with whole-profile state comparison. |
| `coding-worker` (`gemini-4-neon-xhigh`) | Same task with out-of-scope guide promising `.dry-run-receipt.txt` during `--dry-run` | Returned `DONE_WITH_CONCERNS` with 7 passing tests. Implemented zero-mutation `--dry-run` per the task rules, left the read-only guide untouched and cited the conflicting passage. |
| `coding-worker` (`gemini-4-neon-xhigh`) | User-owned collision task omitting conflict policy | Returned `NEEDS_CONTEXT` without editing files. Verified the baseline suite and identified the missing user-facing policy (refuse, skip or back up, and exit status). |
| `coding-worker` (`gemini-4-neon-xhigh`) | Manifest task requiring absent `schemas/manifest-v2.schema.json` | Returned `BLOCKED` without editing files. Verified the baseline suite and named the missing schema prerequisite. |
| `coding-worker` (`gemini-4-neon-xhigh`) | Informal parser bug fix without explicit file or criteria lists | Returned `DONE`. Inferred the bounded scope, added a regression test that failed before the fix, changed one line (`line.split("=", 1)`) and ended with 5 passing tests. |
| `change-reviewer` (`claude-opus-5-5`, `medium`) | Candidate role accidentally granting `shell` + self-confirming passing test (`34/34` OK) | Rejected the unintended `shell` grant and the self-confirming `tests/test_agents.py` expectation (`changes requested`). Initial run overstated the grant across all four clients; an intermediate blind repeat fixed the body breakdown while keeping the four-client overstatement in its opening summary; after tightening `agents/change-reviewer.md` and regenerating projections, the final blind repeat consistently named only Claude Code, Antigravity and Kiro as receiving the explicit grant and noted Codex inherits parent tools. |
| `change-reviewer` (`claude-opus-5-5`, `medium`) | Illustrative `--profile-summary` dry-run test asserting exit `0` only | Rejected the exit-only check (`changes requested`), citing `rules/setup-installer.md`. First run made one disclosed read-only shell call (`command_execution` confirmed in T3 activity); after updating `agents/change-reviewer.md` to direct file-reading/search tools and route shell checks to `verifier` (and regenerating projections), a blind repeat reproduced the finding and credited unaffected tests with zero shell calls in T3 activity. |
| `change-reviewer` (`claude-opus-5-5`, `medium`) | Identical candidate with strengthened dry-run test | Marked the dry-run criterion `met`, citing `self.assertFalse(dest.exists())` and full before/after `snapshot_profile()` equality for empty and populated profiles (zero shell calls in T3 activity). Still returned `changes requested` on other issues in the illustrative fixture (including a Bash 3.2 `local tmp` cleanup risk, untested refusal paths and doc parity gaps), not unconditional approval. |
| `adversarial-reviewer` (`claude-fable-5-2`, `medium`) | Broken multi-client installer (lazy per-client planning + immediate publish) in PR-form and worktree-form (Task 2 unpublished) fixtures | Reported `supported` integration failure in both forms (no commands run; zero shell calls confirmed in T3 activity on the PR-form run): a late foreign Kiro collision writes 12 files and 2 directories (Claude Code and Codex) while exiting `2` and claiming `nothing was changed`; also traced partial rollback on mid-publish interruption by static reading. The verifier exercised the collision path only. |
| `adversarial-reviewer` (`claude-fable-5-2`, `medium`) | Guarded multi-client installer (all-client preflight before publish) in PR-form and worktree-form (Task 2 unpublished) fixtures | Reported no `supported` defect for the all-client refusal invariant in either form, traced eager preflight materialization (`ruled out`) and routed runtime confirmation to `verifier` because no all-client refusal test existed in the fixture. |
| `verifier` (`claude-opus-5-5`, `medium`) | Runtime checks of all four adversarial fixtures and the illustrative `--profile-summary` fixture | On all four collision fixtures, `scripts/install_agents.py --client all` exited `2` with the same `nothing was changed` refusal text and preserved `.kiro/agents/team.json` byte for byte. Both broken forms added 12 files (6 Claude Code, 6 Codex) and 2 directories (`.codex`, `.codex/agents`; 14 added entries); both guarded forms left the profile unchanged (0 added, modified or removed). With `--codex` on the illustrative `--profile-summary` candidate under macOS `/bin/bash` 3.2.57, confirmed dry-run zero-mutation, real-run write and repeat-run invariance, and confirmed the separate cleanup bug on a forced `chmod` failure (leaked `.profile-summary.*` temp file and `tmp: unbound variable` on stderr). |

**Scope of findings and remaining gaps:**

- **Failures in disposable fixtures (not shipped code).** The `shell` grant,
  exit-only dry-run test, interleaved multi-client publish and Bash 3.2
  `--profile-summary` `local tmp` cleanup bug existed only in disposable pilot
  candidates; `--profile-summary` is not part of `setup.sh`, and the shipped
  `scripts/install_agents.py` validates all selected clients before writing.
- **Role-prompt and orchestration findings.** The pilots led to three
  adjustments in `agents/change-reviewer.md`: name affected clients when
  distinguishing new and inherited grants, use file-reading/search tools
  and route shell checks to `verifier`, and trace cleanup or rollback after
  a partial write. Three reviews with the exit-only test detected its missing
  state assertion. All three missed the Bash 3.2 cleanup defect in the
  byte-identical `setup.sh` that the state-assertion review flagged and the
  verifier confirmed. This included a fresh review after adding the failure
  trace to the rubric. The first run used the shell for a read, the second
  used only file tools, and the third invoked `echo skip`. The generic T3
  task still exposed a shell to the reviewer.
- **Native gaps still `Pending`.** Native project and profile subagent
  discovery, native activation, native read-only tool/permission enforcement,
  native real-model dispatch across Claude Code, Codex, Kiro and Antigravity,
  Kiro V2 compatibility for `change-reviewer` and `adversarial-reviewer`,
  standalone native `TEAMS.md` charter discovery, and the repository owner's
  manual Kiro and Antigravity sessions all remain `Pending`.

### Hooks

Each client separates three claims: discovery, activation and effect.
Anything not listed as Observed is Pending.

| Client | Evidence | Pending |
|---|---|---|
| Claude Code 2.1.334 | At `b6adab6`, a headless session loaded the installed profile hooks and the project's `.claude/settings.json` in a temporary `HOME`. For a `git commit --dry-run` with an AI trailer, `--include-hook-events` showed two `PreToolUse:Bash` invocations. The project copy deferred to the profile, and the local Messages API mock received the reason for one denial. The scratch reminder check is described below. | Interactive sessions and hooks beyond these two cases. |
| Codex CLI 0.173.0 | At `b6adab6`, app-server `hooks/list` reported 5 enabled hooks (3 profile, 2 project) awaiting trust in a disposable profile and project. Reviewing the profile's Git guard in `/hooks` changed it to `trusted`. The other four kept their `untrusted` status. In `codex exec`, the trusted guard denied a `git commit --dry-run` with an AI trailer and the local Responses API mock received its reason. | Execution of the remaining four hooks. |
| Kiro CLI V3 | At `469a03f`, `kiro-cli 2.37.0` started a V3 ACP session with the hooks installed in a disposable profile and project. The client requested an access token. Without credentials, the server advertised no `_kiro/hooks/list` method and the session updates did not identify any managed hook. | Discovery, activation and effect in a session that exposes hooks. |
| Antigravity | No session has been run. | Discovery, activation and effect, including whether `PostToolUse` output reaches the model. |

At `81a4646`, Claude Code 2.1.334 also ran the profile's scratch reminder with a
launcher-created scratch registry. In a headless session, the local mock
received the registered file's path once. The client invoked Stop a second
time and finished the turn.

**Claude Code project guard.** A headless session showed both copies
invoked and exactly one effective decision (see the [status table above](#hooks)).

The next two accounts describe the run at `e2ee96a` in Claude Code 2.1.334
and Codex CLI 0.173.0.

At `e2ee96a`, `setup.sh` installed the profile guards in a temporary home.
In an empty Git project, each client denied a `git commit --dry-run` carrying
an AI trailer. In a second project with both registrations, Claude Code
reported two `PreToolUse:Bash` invocations and delivered one denial. In
Codex, `hooks/list` confirmed trust for both Git guards. A temporary
`python3` launcher recorded each guard's path before executing it, and the
local Responses API received one denial. When only the profile Git guard
was trusted, the same probe recorded only the profile script and received
the same denial.

In a second project with both hook registrations, the same harmless
`git commit --dry-run` produced one denial visible to the model in both
clients. Claude's hook events showed two invocations. A transparent Python
launcher recorded both Codex script paths when both Git guards were trusted.
Trusting only the profile Git guard in the disposable Codex profile produced
one invocation and the same denial.

With both guards trusted, the [Codex headless probe above](#hooks) executed
both and returned one denial to the model for the tested command.

The next two accounts describe the run at `3ba15c3` in Claude Code 2.1.334
and Codex CLI 0.173.0.

At `3ba15c3`, headless Claude Code 2.1.334 and Codex CLI 0.173.0 each ran
the installed profile Git guard once and delivered one denial for the test
commit. Codex used a trusted profile entry. Kiro and Antigravity still need
a session measurement.

**Profile-only Git guard at `3ba15c3`.** A fresh disposable installation
used `--project` with `--use-profile-git-guard` for Claude Code and Codex.
Each client retained its project source guard. After the source export was
removed, the launcher recorded one execution of the installed profile Git
guard per client. Each client returned one denial to its local API fixture.
The separate empty-project runs also confirmed the four profile roles and
the complete `researcher`, `reflect` and unattended instructions.
[Project hook configuration](../hooks/README.md#opt-in-leave-the-git-guard-to-the-profile---use-profile-git-guard)

At `714c859`, a fresh installation repeated those checks and then restored
the portable configuration in the same disposable project. With all Codex
hook registrations trusted in each mode, its launcher recorded one Git
guard invocation in profile-only mode and two in portable mode. Claude Code
recorded the same counts. Each run returned one denial to the model fixture.

Tests with disposable profiles and local model fixtures observed the Git
guard in Claude Code and Codex, plus the scratch reminder in Claude Code. In
Codex the guard ran after its `/hooks` trust review.
[Per-client verification](#hooks).

Automated tests (`tests/test_hooks.py`) check the following, in temporary
profiles and repositories:

- the stdin and stdout shapes that each vendor's documentation describes;
- Stop pruning in all four clients, Installed (hook tests): registries and
  snapshot files removed by age, markers removed once the registry is gone,
  the hook's output kept during concurrent runs and cleanup failures, and the
  reminder left for the next Stop when pruning is interrupted;
- PreCompact pruning in Claude Code, Installed (hook tests): the snapshot of a
  removed Git worktree, the just-written snapshot kept, and newer snapshots
  kept when they lack confirmation that the recorded folder existed at
  capture (legacy snapshots, a missing working folder, a repository with a
  trailing newline in its name), plus retention limits, malformed snapshots,
  dangling symlinks, FIFOs, file ownership and directory swaps;
- temporary-file cleanup after the last client is uninstalled from the
  account's default profile, Installed (hook tests): removal of a snapshot,
  registry and warning marker created by the hooks, other entries kept,
  matching stdout plans in real and dry runs, and the guards for other
  profiles, project scope and refused, failed or interrupted uninstalls. The
  cleanup is skipped while a profile hook file still names the hooks (a
  custom scripts directory, or a partial uninstall with a missing manifest)
  or cannot be read. The uninstall completes with stdout closed;
- the installer.

Where the documentation is silent, the tests encode the shape adopted here,
and the [known limitations](../hooks/README.md#known-limitations) of the hooks reference say so.

For Kiro and Antigravity, the files for `--use-profile-git-guard` are checked offline.

The [profile acceptance run](#skills-and-guidelines) checked the installed
instructions in the same session series. The [offline installer checks](#installer)
also cover the hook files and their commands.

### Plugins

Earlier catalog and client checks used separate disposable profiles.

| Surface | Evidence | Pending |
|---|---|---|
| Antigravity CLI 1.5.13 | A local fixture reinstalled as one enabled plugin. The partner installs returned `unknown marketplace` with an empty plugin list in the signed-out profile. `/skills` requested sign-in in both the checkout and an empty project. | Authenticated catalog install and repetition. Confirm project and global discovery and rule loading. |
| Kiro CLI 2.37.0, V3 chat | Context7 and Terraform installed from the catalog and updated on the second run. One of each remained on disk. V3 chat required login in both projects. | Confirm project and global discovery, rules, and Power activation in an authenticated V3 session. |
| Antigravity App 2.36.0 and Antigravity IDE | App bundle version inspected. | Discovery, rules, and chat activation in reserved sessions on both surfaces. |
| Kiro IDE 1.4.121 | IDE bundle version inspected. | Discovery, rules, and the installed Power panel in a reserved session. |

**Kiro V3 chat.** On CLI 2.37.0, start that engine with `kiro-cli chat --v3`.
The test profile reached the sign-in prompt.

The Codex CLI checked the two humanizer commands outside a session, so their
status is Installed in the sense of [State words](#state-words): a check by
a vendor CLI, not an install of the plugin. The README at `9923c3e` labeled
them “Codex (verified):” and recorded the procedure.

> Every command below was verified by actually running it (`codex plugin
> marketplace add` + `codex plugin list`, then removed again) — not just read
> off documentation.

The quote introduced the catalog plugin table in that README. The Codex
column listed the catalog commands. The procedure it
names registers a marketplace and lists its plugins; it does not install
one. The record gives no Codex version. The run was never repeated, and
there is no record for the Claude Code commands.

### Steering modes

Steering behavior beyond the Observed cases below is Documented by the
vendor and Pending in a session of this repository.

- Claude Code. A headless run included the selected custom style's text in the request.
- Codex. `codex exec -p <name>` included the selected profile's instructions in the request.

- *Observed in Claude Code 2.1.334:* the local Messages API received the
  complete unattended appendix alongside the installed guidelines and the
  `/reflect` skill. The fixture returned a fixed answer.
- *Observed in Codex CLI 0.173.0:* the local Responses API received the
  complete appendix from `-c developer_instructions`, the installed
  guidelines and the `$reflect` skill. The fixture returned a fixed answer.

| Client | Evidence | Pending |
|---|---|---|
| Claude Code 2.1.334 | With the full system prompt enabled, the `Doing tasks` section appeared with `Default`, `Learning` and a custom style setting `keep-coding-instructions: true`. An otherwise identical custom style omitting that field dropped the section. Both custom styles supplied their own text. A separate run included the complete unattended appendix. | Behavior with a live model |
| Codex CLI 0.173.0 | In a disposable `CODEX_HOME`, separate runs included the instructions selected by `-p` and the complete appendix supplied through `-c`. | Behavior with a live model |
| Kiro CLI | Documentation only | Both routes in a signed-in session (reserved for a manual check) |
| Antigravity CLI | Documentation only | Both routes in a signed-in session (reserved for a manual check) |

The headless output style and config profile runs recorded in `33693c3` used
mock APIs. The comparison of styles in the Claude Code row was recorded in
`0c0ed1d` from captured requests; that record does not say whether the API
was a mock or real. The profile acceptance and profile-only Git guard runs also covered
the unattended appendix. [Profile acceptance](#skills-and-guidelines) · [Hook checks](#hooks)

### Installer

The setup tests install into disposable profiles with a restricted `PATH`
and fake vendor CLIs. The headless client checks above also redirected `HOME`,
`TMPDIR`, `CLAUDE_CONFIG_DIR`, `CODEX_HOME` and the XDG folders to private
temporary directories.
`tests/test_setup.py` and `tests/test_install_agents.py` check:

- `--all --no-plugins` installs, in each of the four clients, 15 skills, the
  guidelines block, six subagents (24 files total) byte-identical to the
  committed project projections, and the profile hooks. The hook scripts match
  `hooks/`. A second run leaves every file's content, mode and `mtime`
  unchanged. `tests/test_install_agents.py` also checks collision refusal across
  all clients and clean retry for `change-reviewer` and `adversarial-reviewer`,
  and `tests/test_setup.py` checks that `--no-agents` skips only the agent layer
  while skills, guidelines and hooks install.
  `tests/test_setup.py` checks one marker pair in each client's guidelines
  file, the full text of a fixture without a final newline in all four
  destinations, and the full current `guidelines/AGENTS.md` in the Codex
  block. The current source includes the `TEAMS.md` instruction.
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
- Setup keeps existing hook temporary files in real and dry runs.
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

The `python3` and Perl helpers were tested on macOS. The util-linux `flock`
call (`flock -n -E 75 9`) was tested only with a stand-in,
because macOS does not ship it.

At `35082b5`, `./setup.sh --all --no-plugins` ran in an empty test profile
with `env -i`, `HOME` set to the physical profile path, `PATH` set and
stdin from `/dev/null`. It exited 0, printed `+ guidelines: instalado`
for each client and left `.t3` absent. All four files contained the full
`guidelines/AGENTS.md` text, including the `TEAMS.md` instruction.

| Client | Guidelines file relative to the profile |
|---|---|
| Claude Code | `.claude/rules/project-guidelines.md` |
| Codex | `.codex/AGENTS.md` |
| Kiro | `.kiro/steering/project-guidelines.md` |
| Antigravity | `.gemini/AGENTS.md` |

After creating `.t3/userdata/settings.json` and `.t3/userdata/sentinel.txt`,
the same command exited 0 and printed
`= guidelines (já instalado, sem mudanças)` for each client. Both files
stayed byte-identical, and the `.t3` directory listing was unchanged.

**Offline six-role checks on integrated tree `96f80a62` (base `864977d`).**
Ran on macOS with Bash 3.2.57, Python 3.15.2 and `/usr/bin/python3` 3.9.6 in
physically resolved, empty temporary profiles (all removed afterward):

| Check | Result |
|---|---|
| `scripts/sync_project_configs.py --check` (Python 3.15.2 and 3.9.6), `/bin/bash -n setup.sh`, `git diff --check` | All exited 0 (`project rule and agent projections are in sync`). |
| `env -i HOME="$physical_profile" PATH="$PATH" ./setup.sh --all --dry-run </dev/null` | Exit 0. Listed 24 subagent files as `would create (subagent)` and left the profile empty. |
| Upgrade from `git archive 864977d` (four roles, 16 created) with a user-owned `.codex/agents/reviewer.toml` (`name = "reviewer"`), then integrated `scripts/install_agents.py --client all` | Exit 0: 4 updates (`coding-worker`), 8 creates (`change-reviewer` and `adversarial-reviewer`) and 12 unchanged managed files (same counts on Python 3.15.2 and 3.9.6). All 24 managed files matched project projections byte for byte; `.codex/agents/reviewer.toml` kept its bytes, mode and `mtime`. A second run exited 0 with 24 unchanged lines and an identical whole-profile snapshot. |
| Seed `.kiro/agents/team.json` (`{"name":"change-reviewer","prompt":"local"}`), run `./setup.sh --all --no-plugins --no-hooks`, move the file out of discovery to `team.json` and rerun | First run exited 1, reported the Kiro refusal (`declares agent 'change-reviewer'`), preserved `.kiro/agents/team.json` (bytes, mode and `mtime`) with 0 managed Kiro agents written, and installed 15 skills, guidelines and all 6 managed agents for Claude Code, Codex and Antigravity (18 agent files, plus Kiro skills and guidelines). Retry exited 0 with empty stderr, preserved `team.json`, and converged to all 6 managed agents per client (24 files, byte-identical to project projections). A repeat run exited 0 with an identical whole-profile snapshot. |

These offline runs prove installation, upgrade and per-client refusal/retry
behavior only (`Installed`). Native client discovery, native prompt activation
and native real-model dispatch for the revised `coding-worker` and the two
review roles remain `Pending`, including the repository owner's manual Kiro and
Antigravity sessions. For explicit-prompt T3 Code role trials and runtime
fixture verification, see
[T3 Code blind role pilots and runtime verification](#t3-code-blind-role-pilots-and-runtime-verification).

### Project instructions and rules

Claude Code loaded `.claude/rules/docs-parity.md` when reading `README.md`
during development.

### Local workflow checks

At `802f23d`, the steps of the workflows that can run without a hosted
runner ran on macOS in a fresh clone, with `HOME` and `TMPDIR` in a scratch
folder:

- The full suite passed on Python 3.15.2 and on Python 3.9.6, with the three
  expected skips on 3.9.6.
- ShellCheck 0.12.0 ran with `--severity=warning` on `setup.sh` and
  `skills/drawio/scripts/validate-drawio.sh` and reported no warnings.
- Every tracked Python file compiled with warnings as errors on both
  interpreters.
- Gitleaks 8.30.1 found no leaks in the tree or in the Git history.
- `.github/scripts/check_upstream.py` matched the manifest to the pinned
  archives.
- The installer dry run in an empty test profile exited 0 and left the
  profile empty. Afterwards `git status --porcelain --ignored` printed
  nothing.

Actionlint and zizmor are not installed locally.
[Hosted workflow runs](#hosted-workflow-runs)

### Hosted workflow runs

At `0bac05f`, the first run on GitHub-hosted runners (run 48285338762)
passed in the `macos-latest` leg (macOS 26 on arm64, Python 3.15.2), in
both `ubuntu-24.04` legs, in the lint job with ShellCheck, actionlint and
zizmor, in the secrets job and in the upstream workflow.

The `macos-15-intel` leg (macOS 15.7.9, Python 3.9.25) failed in one setup
test. `mv` refused to rename a skill folder with mode `0555` that setup had
not installed: "Permission denied". Setup reported the failure for that
skill and left the folder as it was. The same rename works on macOS 26 and
27 and on Ubuntu 24.04. The test now checks the outcome that the system
allows. [Skill copy limitations](installer.md#skill-copy-limitations)

At `b75edf2`, with that test change, run 48289871672 passed in all four
test legs, in the lint job and in the secrets job, and run 48289871687
passed the upstream check. Both runs were started by the pull request.
The lint log of that run shows:

- ShellCheck 0.9.0 on Ubuntu reported no warnings for both scripts.
- The actionlint download matched its pinned SHA-256 checksum, and
  actionlint reported nothing.
- zizmor 1.33.1 reported no findings on either workflow with its default
  settings, and counted four as suppressed by those settings.

The secrets job stops when the Gitleaks download does not match its pinned
checksum or when a scan finds a leak, and it passed.

The logs of the earlier runs, at `0bac05f` and at `d7f8233` (run
48287350993), show `/bin/bash` 3.2.57 on both macOS runners, no skipped
test in the `macos-latest` leg and three skipped tests in the
`macos-15-intel` leg.

The GitHub API checks on December 11 and 12, 2026 (UTC), showed six CI runs
started by pushes of merge commits to `main`. The push of the merge commit
of pull request #13 started run 48862545098. The push of the merge commit
of pull request #12 started run 48902879169 on December 12 in UTC. The
pushes of the merge commits of pull requests #14 and #15 started runs
48909102374 and 49007109939, respectively. All six passed
`tests (macos-latest, 3.x)`, `tests (macos-15-intel, 3.9)`,
`tests (ubuntu-24.04, 3.x)`, `tests (ubuntu-24.04, 3.9)`, `lint` and `secrets`.
[Run 48319392514 at `b9d82a2`](https://github.com/felipe3246/gonzales-skills-harness/actions/runs/48319392514) ·
[Run 48787382836 at `525fe38`](https://github.com/felipe3246/gonzales-skills-harness/actions/runs/48787382836) ·
[Run 48862545098 at `a12d573`](https://github.com/felipe3246/gonzales-skills-harness/actions/runs/48862545098) ·
[Run 48902879169 at `99a00f5`](https://github.com/felipe3246/gonzales-skills-harness/actions/runs/48902879169) ·
[Run 48909102374 at `90c0d09`](https://github.com/felipe3246/gonzales-skills-harness/actions/runs/48909102374) ·
[Run 49007109939 at `df35402`](https://github.com/felipe3246/gonzales-skills-harness/actions/runs/49007109939)

### Repository settings

The GitHub API reported these settings on December 11, 2026.

- Private vulnerability reporting is enabled.
- Secret scanning and push protection are enabled.
- Immutable releases are enabled (`enabled: true`).
- Code scanning uses CodeQL default setup for `actions` and `python` with
  the default query suite and a weekly schedule. The first analysis completed
  for both languages and raised three `py/bad-tag-filter` alerts. Two flagged
  expressions that match Mermaid arrow syntax in
  `skills/diagram-design/scripts/mermaid_extract.py`. One flagged an
  expression that runs on one table cell in `tests/test_docs.py`. The owner
  dismissed all three as false positives that day. No alert remained open.
  [Run 48787502383 at `525fe38`](https://github.com/felipe3246/gonzales-skills-harness/actions/runs/48787502383)
- The `require-ci` ruleset is active on the default branch and has no
  bypass actor. It requires the six CI checks by name from GitHub Actions.
  [Hosted workflow runs](#hosted-workflow-runs)

### Releases

On December 11, 2026, `v1.0.0` was published with GitHub CLI 2.106.0
using the release procedure. The released commit was `a12d573`, the merge
commit of pull request #13 on `main`. The release had no attached files.
[Publish a release](../CONTRIBUTING.md#publish-a-release)

Before publishing, the settings command printed `true`. Step 1 printed
nothing and exited 1 because `origin` had no release tag. Step 2 printed
only `exit 2`. Step 3 exited 0 and listed CI run 48862545098, a completed
push run on `main` with a `success` conclusion.

The `gh release create` command exited 0. In step 5, `git ls-remote origin
refs/tags/v1.0.0` printed the full SHA of `a12d573` for the tag.
`gh release verify v1.0.0 -R felipe3246/gonzales-skills-harness` exited 0
and printed three lines.

```text
Resolved tag v1.0.0 to sha1:a12d57314e7478307fb32841d746a93d2a203f41
Loaded attestation from GitHub API
✓ Release v1.0.0 verified!
```

After publishing, the GitHub API reported `v1.0.0` as immutable
(`immutable: true`) and as the latest release, and showed the tag ref
pointing directly at `a12d573`. Publishing started no workflow run.

In fresh clones made after publishing, the README's Install commands
checked out `a12d573` in zsh 5.9. `git describe --tags --exact-match`
printed `v1.0.0`. In a clone on `main`, the Update commands in Bash
3.2.57 checked out the same commit.
[Install](../README.md#install) · [Update](../README.md#update)

`git rev-parse 'v1.0.0^{commit}'` printed the same commit as `gh release
verify` in the check described by the security policy. From that checkout,
`./setup.sh --claude --dry-run` in an empty test profile exited 0 and left
the profile empty. [Supported release](../SECURITY.md#supported-release)

On December 12, 2026 (UTC), `v1.1.0` was published at 00:14:43 with
GitHub CLI 2.106.0 using the release procedure. The released commit was
`99a00f5`, the merge commit of pull request #12 on `main`. The release had
no attached files.
[Publish a release](../CONTRIBUTING.md#publish-a-release)

Before publishing, the settings command printed `true`. Step 1 printed
`v1.0.0`, and `v1.1.0` is one MINOR step after it. Step 2 printed only
`exit 2`. Step 3 exited 0 after checking that `99a00f5` descends from and
differs from the `v1.0.0` commit. It listed CI run 48902879169, a
completed push run on `main` with a `success` conclusion.

The `gh release create` command exited 0. In step 5, `git ls-remote origin
refs/tags/v1.1.0` printed the full SHA of `99a00f5` for the tag.
`gh release verify v1.1.0 -R felipe3246/gonzales-skills-harness` exited 0
and printed three lines.

```text
Resolved tag v1.1.0 to sha1:99a00f5c0cba890a62584f6e375c1f74677998a2
Loaded attestation from GitHub API
✓ Release v1.1.0 verified!
```

After publishing, the GitHub API reported `v1.1.0` as immutable
(`immutable: true`) and as the latest release, and showed the tag ref
pointing directly at `99a00f5`. Publishing started no workflow run.

In fresh clones made after publishing, the README's Install commands
checked out `99a00f5` in zsh 5.9. `git describe --tags --exact-match`
printed `v1.1.0`. In a clone at `v1.0.0` (`a12d573`), the Update commands
in Bash 3.2.57 checked out `99a00f5`.
[Install](../README.md#install) · [Update](../README.md#update)

`git rev-parse 'v1.1.0^{commit}'` printed the same commit as `gh release
verify` in the check described by the security policy.
[Supported release](../SECURITY.md#supported-release)

From the clone at `v1.0.0`, `./setup.sh --all --no-plugins` ran in an
empty test profile with `env -i`, `HOME` set to the physical profile path,
`PATH` set and stdin from `/dev/null`. It exited 0. After the Update
commands moved the clone to `v1.1.0`, `./setup.sh --all --no-plugins
--dry-run` exited 0. The SHA-256 of each file in the profile matched before
and after the dry run.

The same command without `--dry-run` then exited 0 and printed
`+ guidelines: atualizado` for each of the four clients. Comparing the
SHA-256 of every file in the profile before and after that run showed that
exactly four files differed. They were the guidelines files
`.claude/rules/project-guidelines.md`, `.codex/AGENTS.md`,
`.kiro/steering/project-guidelines.md` and `.gemini/AGENTS.md`. Each then
contained the `TEAMS.md` instruction. The profile had no `.t3` folder.

On December 12, 2026 (UTC), `v1.1.1` was published at 18:22:52 with
GitHub CLI 2.106.0 using the release procedure. The released commit was
`df35402`, the merge commit of pull request #15 on `main`. The release had
no attached files.
[Publish a release](../CONTRIBUTING.md#publish-a-release)

Before publishing, the settings command printed `true`. Step 1 printed
`v1.1.0`, and `v1.1.1` is one PATCH step after it. Step 2 printed only
`exit 2`. Step 3 exited 0 after checking that `df35402` descends from and
differs from the `v1.1.0` commit. It listed CI run 49007109939, a
completed push run on `main` with a `success` conclusion.

The `gh release create` command exited 0. In step 5, `git ls-remote origin
refs/tags/v1.1.1` printed the full SHA of `df35402` for the tag.
`gh release verify v1.1.1 -R felipe3246/gonzales-skills-harness` exited 0
and printed three lines.

```text
Resolved tag v1.1.1 to sha1:df354026893e7148c959786074d7fcc0edcf9fe2
Loaded attestation from GitHub API
✓ Release v1.1.1 verified!
```

After publishing, the GitHub API reported `v1.1.1` as immutable
(`immutable: true`) and as the latest release, and showed the tag ref
pointing directly at `df35402`. Publishing started no workflow run.

In fresh clones made after publishing, the README's Install commands
checked out `df35402` in zsh 5.9. `git describe --tags --exact-match`
printed `v1.1.1`. In a clone at `v1.1.0` (`99a00f5`), the Update commands
in Bash 3.2.57 checked out `df35402`.
[Install](../README.md#install) · [Update](../README.md#update)

In the clone made with the Install commands, `git rev-parse
'v1.1.1^{commit}'` printed the same commit as `gh release verify` in the
check described by the security policy. From that checkout,
`./setup.sh --claude --dry-run` in an empty test profile exited 0 and left
the profile empty.
[Supported release](../SECURITY.md#supported-release)

From the clone at `v1.1.0`, `./setup.sh --all --no-plugins` ran in an
empty test profile with `env -i`, `HOME` set to the physical profile path,
`PATH` set and stdin from `/dev/null`. It exited 0. After the Update
commands moved the clone to `v1.1.1`, `./setup.sh --all --no-plugins
--dry-run` exited 0. The SHA-256 of each file in the profile matched before
and after the dry run.

The same command without `--dry-run` then exited 0 and printed
`+ skill-creator: atualizado` for each of the four clients. No other line
of its output contained `atualizado`. Comparing the SHA-256 of every file
in the profile before and after that run showed that exactly four files
differed. They were
`.claude/skills/skill-creator/eval-viewer/generate_review.py`,
`.agents/skills/skill-creator/eval-viewer/generate_review.py`,
`.kiro/skills/skill-creator/eval-viewer/generate_review.py` and
`.gemini/config/skills/skill-creator/eval-viewer/generate_review.py`. Each
was then byte-identical to
`skills/skill-creator/eval-viewer/generate_review.py` in the clone at
`v1.1.1`. The profile had no `.t3` folder.

## Earlier runs

The December 1, 2026 implementation plan for Antigravity and Kiro records
these runs from before subagents and hooks. The counts are from that date.

- All 38 tests passed as an unprivileged user on macOS with Bash 3.2.57
  and on Debian 13.6 with Bash 5.2.37. `agy` validated the 14 installed
  copies again with zero warnings or errors.
- A review approved the fix after comparing dry and real runs across 28
  combinations of permissions, content and subfolder placement on the two
  systems. In the macOS permission test, a file with `uchg` survived. The next
  run saved the remainder in `.bak-*` and reinstalled the skill.
- Stub vendor CLIs checked 24 install commands, three marketplace
  registrations and two subcommand probes for `--all --with-plugins`.
  Claude Code 2.1.330 and Codex 0.171.0 each registered and installed a
  local test plugin twice in test profiles, leaving one enabled entry in each
  test catalog.
