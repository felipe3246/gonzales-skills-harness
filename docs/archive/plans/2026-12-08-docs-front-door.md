> Archived record, not maintained. It describes the repository as it was on its date; links and line numbers may no longer match.

# Documentation Front Door Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make `README.md` a front door of about 270 lines (cap 300) and give
each part one page under `docs/`, with every observed or pending fact kept in
exactly one place.

**Architecture:** One opening commit by the controller with the spec and this
plan, then twelve sequential tasks, one commit each, on the branch
`docs/front-door` (created from `origin/main` at `4c0e0cb`). Evidence moves
first into `docs/verification.md`, so every later page can point to it. The
part pages are created before the top of the README is rewritten. The rules
change in two stages, so a rule never says something that is not true yet. A
standard-library test guards links, the size of the README, the skill catalog
and the protected headings.

**Tech Stack:** Markdown, Python 3.9+ standard library (`unittest`), Bash 3.2,
`scripts/sync_project_configs.py`.

**Spec:** `docs/superpowers/specs/2026-12-07-docs-front-door-design.md`
(written in Portuguese, binding). Its section names are cited here as they
appear there. Where this plan and the spec disagree, the spec wins, except for
the decisions listed inside each task, which settle places where the spec
contradicts itself or is silent.

**Baseline:** every line number in this plan refers to the tree at `4c0e0cb`,
before any edit of this branch. Read a baseline range with
`git show 4c0e0cb:README.md | sed -n 'A,Bp'`. Never trust a line number
against the working tree.

**Inputs:** the controller keeps verified working files in
`.superpowers/sdd/2026-12-08-docs-front-door/inputs/` (git-ignored). They hold
the line map with notes for each task, the pending inventory, the inventory of
hashes and versions, the archive links, the client documentation findings and
the proposed edits to rules and `AGENTS.md`. They are advisory: where a note
disagrees with the task text, the task text wins.

## Global Constraints

1. Public documentation is written in English. The spec and this plan are
   records; Task 12 archives them.
2. Edit sources only. The copies in `.claude/rules/`, `.agents/rules/` and
   `.kiro/steering/` are regenerated with
   `python3 scripts/sync_project_configs.py`. Never edit them by hand.
3. No documentation file inside `rules/`, `agents/` or `skills/`, and no
   nested `AGENTS.md`.
4. These do not change: `setup.sh`, `scripts/`, the code in `hooks/` (in
   `hooks/` only `README.md` changes), `agents/`, `guidelines/`, and every
   skill except one sentence in `skills/reflect/SKILL.md`.
5. Protected headings keep their exact text:
   - `docs/references.md`: `## Bundled materials`,
     `### Multica's Karpathy-inspired guidelines`,
     `### Anthropic frontend-design`, `### Robert C. Martin's ub-mode`,
     `### Fabio Akita's my-skills`, `### Optional installer catalog`,
     `### Manual options`.
   - `AGENTS.md`: `## Edit only the canonical sources`,
     `## Verify before you claim done`.
   - `hooks/README.md`: `## Installer`, `## Verification status`,
     ``#### Opt-in: leave the Git guard to the profile (`--use-profile-git-guard`)``.
6. `README.md` ends at 300 lines or fewer (target about 270). It holds no
   commit hash, no client version number, no run log, no lock or signal detail
   (`umask`, `descriptor 9`, `installed.json`, `SIGTERM`) and no parser rule.
   `Bash 3.2` and `python3` 3.9 are requirements and stay.
7. One home per fact (spec, "Um lugar para cada fato"). The other pages
   explain and point; they do not repeat commands or definitions.

   | Fact | Only home |
   |---|---|
   | Number of skills and the catalog | `README.md` (`## What you get`, `## Skills`) |
   | Table with the paths of all parts | `README.md`, destinations table in `## Install` |
   | Update and uninstall | `README.md` |
   | Status summary per client | `README.md`, `## Support status` |
   | Evidence, tested versions, commits, pending checks | `docs/verification.md` |
   | Meaning of the four state words | `docs/verification.md` |
   | Every installer option | `docs/installer.md` |
   | Hook decision formats, exit codes, registry checks | `hooks/README.md` |
   | How to register temporary files | `docs/hooks.md` |
   | Model and effort fields per subagent | `docs/steering-modes.md` |
   | Source and license per skill | `docs/references.md` |
   | Vocabulary | `CONTRIBUTING.md` |
   | How the documentation is organized | `rules/docs-parity.md` |

8. A sentence that reports something run, tested or observed in this
   repository lives only in `docs/verification.md`. The exception is the
   summary in the README: `## Support status` and the status sentences of the
   other README sections, with no hash, version or log, each with a link.
9. A version that says since when a documented behavior holds stays on the
   part's page, next to the behavior, and never in the README (examples: Kiro
   CLI 3.7.1+, "2.37 or later"). "Kiro CLI V3" is the name of an engine
   generation, not a version number, and may appear in the README.
10. State words, in English, with these meanings:
    - **Observed.** Seen in a session of the client. The cell or sentence says
      whether the model API was a mock or real.
    - **Installed.** The automated tests checked the files the installer
      writes, or a vendor CLI checked them outside a session; the cell says
      which.
    - **Documented.** The vendor documents it; it was not tried here.
    - **Pending.** Needs a session, or another run, that nobody has run.

    A cell or sentence uses the strongest of Observed, Installed and
    Documented that holds, in that order. `Pending` says what is still missing
    and may follow it ("Installed. Activation Pending"). `Pending` stands
    alone when none of the three holds. A cell about a feature the client
    does not have carries the sentence and no state word. A fact read in a
    client's source code carries the file path and no state word.
11. Vocabulary (spec, "Vocabulário"): client, profile, project, clone, part,
    starts by name / by request, guidelines (their content is "principles",
    never "rules"), rule, plugin, source / generated copy, managed / not
    managed, mock API, test profile. Text you write or rewrite uses these
    words from the first task. Text that only moves keeps its words until
    Task 11, so that the move can be checked.
12. Never run `setup.sh`, `hooks/install_hooks.py` or
    `scripts/install_agents.py` against the real profile, not even with
    `--dry-run`. A task that must run them uses a test profile on a physical
    path, and runs every command through this wrapper:

    ```bash
    tmp=$(mktemp -d) && home=$(cd "$tmp" && pwd -P)
    run() { env -i HOME="$home" PATH="$PATH" "$@" </dev/null; }
    # ... run ./setup.sh --all --no-plugins ...
    rm -rf "$tmp"
    ```

    On macOS `/var` and `/tmp` are symbolic links, and the installers refuse a
    link above `HOME`; `pwd -P` gives the physical path.

    Shell variables, functions and the working directory do not survive
    between tool calls. Write the whole sequence as one script in your
    scratch directory and run it with `/bin/bash`, or print the paths once
    and use the literal paths in every later command. Never run an installer
    command, a `cd` or an `rm` with `$home` or `$tmp` in a call where they
    are not set, and never type `~` or `$HOME` in such a command: the
    calling shell expands them to the real profile.
13. One commit per task, on `docs/front-door`. No push. No AI attribution
    trailer in the message (`Co-Authored-By` or any other). The message says
    why, what changed and how it was proven. The repository owner approved
    this order of execution, with one commit per step, on 2026-12-08.
14. Before every commit these three pass:
    `python3 -m unittest discover -s tests`,
    `python3 scripts/sync_project_configs.py --check`, `/bin/bash -n setup.sh`.
15. Temporary files go under one `mktemp -d` directory, deleted before you
    report. In `.superpowers/` write only your report file.
16. Every line number in this plan refers to the tree at `4c0e0cb`, before
    any edit of this branch. Read a baseline range with
    `git show 4c0e0cb:<file> | sed -n 'A,Bp'`. Never trust a line number
    against the working tree.
17. Before Task 1 the controller commits the spec and this plan alone, so
    every task starts from a clean `git status --short`.

## Review Focus

Failure modes the spec implies and no task's commands would otherwise catch.
Each line names the task that owns its check.

1. A rewritten block loses a condition or says more than its source (an
   overclaim). Every task's report lists each baseline block it touched and
   where each sentence went (Task 11 repeats this for the whole map).
2. A link whose `#fragment` matches no heading. The link test ignores
   fragments on purpose, so Task 11 runs a one-off anchor check over every
   covered file.
3. A user follows `## Uninstall` to the letter and is left with managed files,
   or deletes a file that is not managed. Task 2 runs the section in a test
   profile.
4. A table row with the wrong number of cells (an unescaped `|`) renders as
   broken text on GitHub. Task 11 runs a one-off table-shape check.
5. A state word stronger than its evidence, for example Observed where only
   tests or vendor documentation exist. Task 11 matches every status sentence
   outside `docs/verification.md` to a row or sentence of that page.

## File Structure

| File | Responsibility | Task |
|---|---|---|
| `README.md` | Front door: what it is, why, the parts, the catalog, install, update, uninstall, support status | 1, 2, 3, 4, 5, 6, 7, 11 |
| `CONTRIBUTING.md` (new) | How to contribute, how to add a skill, vocabulary, checks | 7, 9, 10 |
| `docs/verification.md` (new) | Only home of evidence, tested versions, commits and the complete pending list | 1, 8, 11 |
| `docs/installer.md` (new) | Every option; what happens to existing files; write guarantees | 2, 3, 4 |
| `docs/subagents.md` (new) | The four subagents; format, precedence, name collisions | 3, 8 |
| `docs/guidelines.md` (new) | What the guidelines say, where they live, how setup edits the file | 3 |
| `docs/plugins.md` (new) | The eight plugins, commands, what is only suggested | 4, 6 |
| `docs/hooks.md` (new) | What each hook does, what you see, how to turn it off | 5 |
| `docs/skills.md` (new) | How a skill starts in each client; what each skill needs | 6 |
| `hooks/README.md` | Technical reference for hooks, without evidence | 1, 2, 5, 11 |
| `docs/steering-modes.md` | Same subject, clearer headings, without evidence | 1, 8 |
| `docs/references.md` | Everything it has today, plus source and license per skill | 4, 8 |
| `docs/archive/` (new) | Old Portuguese records, this plan and the spec | 9, 12 |
| `tests/test_docs.py` (new) | Links, README size, catalog, protected headings | 1, 10 |
| `rules/*.md`, `AGENTS.md`, `skills/reflect/SKILL.md` | What agents read about the documentation | 1, 10 |

## Shared Definitions

**Headings other tasks link to.** Use the exact text; the anchor follows from
it.

| File | Heading | Created in |
|---|---|---|
| `README.md` | `## What you get`, `## Skills`, `## Subagents`, `## Hooks` | 6 |
| `README.md` | `## Install`, `### What a run changes in your profile`, `## Update`, `## Uninstall` | 2 |
| `README.md` | `## Support status` | 1 |
| `README.md` | `## Documentation` | 7 |
| `docs/verification.md` | `## State words`, `## Support matrix`, `## Pending checks`, `## Evidence`, `## Earlier runs` | 1 |
| `docs/verification.md` | under `## Evidence`: `### Skills and guidelines`, `### Subagents`, `### Hooks`, `### Plugins`, `### Steering modes`, `### Installer`, `### Project instructions and rules` | 1 |
| `docs/installer.md` | `## Requirements`, `## Options`, `## What happens to existing files` | 2 |
| `docs/skills.md` | `## How a skill starts`, `## What each skill needs` | 6 |
| `docs/hooks.md` | `## Turn hooks off`, `## Register temporary files` | 5 |
| `docs/plugins.md` | `## Suggested, not installed` | 4 |
| `docs/steering-modes.md` | `## Model and effort` | 8 |
| `docs/references.md` | `## Terms still unconfirmed` | 8 |
| `hooks/README.md` | `# Hooks reference` (title), `## Known limitations` (exists today) | 5 |

**Every page** of the spec's "Páginas" table opens with one sentence saying
what the page answers; a page that already opens that way keeps its
sentence. Each part page (skills, guidelines, subagents, hooks, plugins)
carries one state line with a link to `docs/verification.md`.

**Link forms.** From `README.md`: `docs/x.md`. Between pages in `docs/`:
`x.md`. From `docs/` to the README or the hooks reference:
`../README.md#install`, `../hooks/README.md#installer`. From
`hooks/README.md`: `../docs/x.md`. A link to a heading that a later task
creates is written without the fragment until that task adds it.

**State and link on a part page.** One short sentence with the state word and
a link to the matching section, with no hash, version or run detail. Example
(one line in the page):

```markdown
Observed with a mock API in Claude Code and Codex; Installed, session Pending, in Kiro and Antigravity. [Verification status](verification.md#hooks)
```

**Codex trust sentence.** Checked against the Codex documentation on
2026-12-08 (`inputs/client-docs.md`): trust is recorded for the hook
definition. Use these sentences and no other wording:
- README `## Install` and `## Hooks`, `docs/hooks.md`: "In Codex a hook runs
  only after you review and trust it in `/hooks`, and again whenever its
  definition changes."
- README `## Update`: "In Codex, a hook whose definition changed asks for a
  new review in `/hooks`."

**Pure moves and rewrites.** The line map marks each baseline block as
`move`, `rewrite`, `summarize`, `stay` or `drop`. A `move` keeps its sentences
word for word in the new file (only link targets change) until Task 11. A
`rewrite` or `summarize` keeps every fact. A `drop` is allowed only when the
same fact survives in its only home, which the report names.

**Report ledger.** Every task report ends with one line per baseline block
the task touched: `<file> <range> -> <file and heading>` plus `moved`,
`rewritten (N sentences accounted for)` or `dropped (survives in ...)`.

## Line Map

Compact map of every baseline block and the task that moves it. The notes for
each block are in `inputs/task-N-line-map.md`. The blocks of
`hooks/README.md` and `docs/steering-modes.md` listed here are the ones that
leave those files or are rewritten; everything else in them stays.

| File | Lines | Subject | Kind | Task | Destination |
|---|---|---|---|---|---|
| `README.md` | 1 | Title `# Gonzales Skills Harness` | stay | 6 | README.md title |
| `README.md` | 3 | One-sentence description of the repository | rewrite | 6 | README.md title paragraphs |
| `README.md` | 5-7 | Navigation line with five links | rewrite | 6 | README.md navigation line |
| `README.md` | 9 | Heading `## Quick start` | rewrite | 2 | README.md ## Install; README.md ## Update; README.md ## Uninstall |
| `README.md` | 11-15 | Code block: clone, cd, `./setup.sh --all --dry-run` | rewrite | 2 | README.md ## Install; docs/installer.md |
| `README.md` | 17-18 | What the dry run does; pointer to the commands below | rewrite | 2 | README.md ## Install; docs/installer.md |
| `README.md` | 20-28 | Code block with seven install command variants | summarize | 2 | README.md ## Install; docs/installer.md |
| `README.md` | 30 | Label `**Requirements.**` | stay | 2 | README.md ## Install; docs/installer.md |
| `README.md` | 31 | Requirement: Bash 3.2 or later | stay | 2 | README.md ## Install; docs/installer.md |
| `README.md` | 32-35 | Requirement: Python 3.9 for the subagent and hook parts | summarize | 2 | README.md ## Install; docs/installer.md |
| `README.md` | 36-39 | Requirement: one lock helper on PATH for a real run | move | 2 | docs/installer.md |
| `README.md` | 40 | Requirement: installed hooks call `python3` at run time | stay | 2 | README.md ## Install; docs/installer.md |
| `README.md` | 42-44 | When setup offers plugins; `--with-plugins` | rewrite | 2 | README.md ## Install; docs/installer.md |
| `README.md` | 46-50 | Publishing order and independent failure of each step | move | 2 | docs/installer.md |
| `README.md` | 52-57 | Destination table per part and client, with a management column | rewrite | 2 | README.md ## Install |
| `README.md` | 59-72 | Shared write guarantees of the subagent and hook installers | move | 2 | docs/installer.md |
| `README.md` | 73-75 | A retired source agent's profile copy is removed | summarize | 2 | README.md ## Update; docs/subagents.md |
| `README.md` | 76-77 | Skip options leave installed parts; hook uninstall command | rewrite | 2 | README.md ## Uninstall; docs/installer.md; hooks/README.md ## Installer; docs/hooks.md ## Turn hooks off |
| `README.md` | 78 | Link "Hook installer and rollback" to hooks/README.md#installer | move | 2 | docs/installer.md |
| `README.md` | 80-81 | Warning when CLAUDE_CONFIG_DIR or CODEX_HOME points elsewhere | move | 2 | docs/installer.md |
| `README.md` | 82-84 | Claude Code `attribution` setting and `--empty-claude-attribution` | rewrite | 2 | hooks/README.md ## Installer; docs/hooks.md |
| `README.md` | 86-98 | Profile lock: one real run per profile, descriptor 9, signals | move | 2 | docs/installer.md |
| `README.md` | 99-101 | Which lock helpers were tested, and how | move | 1 | docs/verification.md; docs/installer.md |
| `README.md` | 102-103 | Child processes do not inherit the lock; network file systems | move | 2 | docs/installer.md |
| `README.md` | 105-106 | Codex: review and trust hooks in `/hooks` | rewrite | 2 | README.md ## Install; README.md ## Update; docs/hooks.md; README.md ## Hooks |
| `README.md` | 108-114 | Skills are profile copies; parts survive moving the clone | rewrite | 2 | README.md ## Install; README.md ## Update; docs/installer.md |
| `README.md` | 116-121 | `.installed-from`, refresh on re-run, `.bak-<timestamp>`, edit in the source | summarize | 2 | README.md ## Install; README.md ## Update; README.md ## Uninstall; docs/installer.md |
| `README.md` | 123-127 | `--no-plugins`, `--with-plugins` and plugin install failures | move | 2 | docs/installer.md; docs/plugins.md |
| `README.md` | 129-133 | What `--dry-run` checks, prints and does not touch | move | 2 | docs/installer.md |
| `README.md` | 135-138 | Hooks planned in one `--per-client` call; shared scripts first | move | 2 | docs/installer.md; hooks/README.md ## Installer |
| `README.md` | 139-143 | Per-client hook results in the final summary; dry-run lines | move | 2 | docs/installer.md; hooks/README.md ## Installer |
| `README.md` | 145-151 | When a differing shared hook script is replaced, refused or adopted | rewrite | 2 | hooks/README.md ## Installer |
| `README.md` | 153 | Heading "## What's in here" | rewrite | 7 | README.md ## What you get |
| `README.md` | 155-156 | Bullet: AGENTS.md is the repository map for coding agents | rewrite | 7 | CONTRIBUTING.md |
| `README.md` | 157-158 | Bullet: skills/ holds the source of every skill | rewrite | 7 | CONTRIBUTING.md; README.md ## What you get |
| `README.md` | 159-161 | Bullet: rules/ and its generated copies | rewrite | 6, 7 | README.md ## What you get; CONTRIBUTING.md |
| `README.md` | 162-164 | Bullet: guidelines/AGENTS.md and the ub-mode contract | rewrite | 6, 7 | README.md ## What you get; CONTRIBUTING.md |
| `README.md` | 165-169 | Bullet: agents/, the four subagents and their generated copies | rewrite | 6, 7 | README.md ## What you get; README.md ## Subagents; CONTRIBUTING.md; docs/subagents.md |
| `README.md` | 170-171 | Bullet: three project skill link folders | rewrite | 7 | CONTRIBUTING.md; docs/skills.md |
| `README.md` | 172-176 | Bullet: hooks/, what the hooks are and where they register | rewrite | 5, 7 | docs/hooks.md; README.md ## What you get; README.md ## Hooks; CONTRIBUTING.md |
| `README.md` | 177-181 | Bullet tail: hooks observed in Claude Code and Codex; Kiro, Antigravity pending | move | 1 | docs/verification.md; README.md ## Support status; README.md ## Hooks |
| `README.md` | 182-184 | Bullet: what setup.sh installs per client | rewrite | 6 | README.md intro; README.md ## Install; README.md ## What you get |
| `README.md` | 185-186 | Bullet: pointer to docs/steering-modes.md | rewrite | 7 | README.md ## Documentation |
| `README.md` | 188 | Heading "## How it works" | rewrite | 6 | docs/skills.md |
| `README.md` | 190-193 | Agent Skills format; symlink trees and profile copies | move | 6 | docs/skills.md |
| `README.md` | 195 | List item: skills/<name>/ is the source | move | 6 | docs/skills.md; CONTRIBUTING.md |
| `README.md` | 196-199 | List items: Claude Code and Codex/Antigravity project links | move | 6 | docs/skills.md |
| `README.md` | 200-203 | List item: Kiro project link and extra discovery folders | move | 6 | docs/skills.md |
| `README.md` | 205-208 | Git tracks the links as symlinks; Windows requirement | move | 6 | docs/skills.md |
| `README.md` | 210-214 | How to see which skill copy is active in Antigravity and Kiro | move | 6 | docs/skills.md |
| `README.md` | 216-217 | Links and setup cover all 15 skills, no exclusion list | rewrite | 6 | docs/skills.md; README.md ## What you get |
| `README.md` | 219 | Heading "## Subagents" | summarize | 3 | README.md ## Subagents; docs/subagents.md |
| `README.md` | 221-227 | One source per agent, sync script, collision check before writing | move | 3 | docs/subagents.md |
| `README.md` | 229-240 | Collision rules: files scanned for names per client | move | 3 | docs/subagents.md |
| `README.md` | 241-257 | Collision rules: TOML and YAML name forms the reader understands | move | 3 | docs/subagents.md |
| `README.md` | 258-262 | Collision rules: reserved built-in names per client | move | 3 | docs/subagents.md |
| `README.md` | 263-267 | Collision rules: what the name check does not cover | move | 3 | docs/subagents.md; docs/verification.md |
| `README.md` | 269-274 | Table of the four subagents: job, capabilities, ub-mode | move | 3 | docs/subagents.md; README.md ## Subagents |
| `README.md` | 276-278 | Model and effort left to each client; six optional overrides | summarize | 3 | docs/subagents.md; docs/steering-modes.md |
| `README.md` | 280-284 | Per-client table: generated file, tools, model, write limits (three rows) | rewrite | 3 | docs/subagents.md; docs/steering-modes.md; docs/verification.md |
| `README.md` | 285 | Per-client table: Antigravity row | rewrite | 3 | docs/subagents.md; docs/verification.md; docs/steering-modes.md |
| `README.md` | 287-290 | Links to the four vendors' subagent documentation | move | 3 | docs/subagents.md |
| `README.md` | 292-299 | Profile install of subagents: managed files, removal, refusal | move | 3 | docs/subagents.md |
| `README.md` | 301-308 | Project copy versus profile copy, per client | move | 3 | docs/subagents.md |
| `README.md` | 310-312 | Which copy wins in Codex, Kiro, Antigravity not observed | move | 3 | docs/subagents.md; docs/verification.md |
| `README.md` | 314-316 | Claude Code: coding-worker and verifier embed the ub-mode contract | move | 3 | docs/subagents.md |
| `README.md` | 318-324 | Subagent verification at 71eea18: what the mock runs show | move | 1 | docs/verification.md |
| `README.md` | 326-331 | Subagent evidence table: four clients, observed and pending | move | 1 | docs/verification.md; README.md ## Support status |
| `README.md` | 333 | Section heading `## Guidelines` | move | 3 | docs/guidelines.md |
| `README.md` | 335-338 | What `guidelines/AGENTS.md` contains; source of the short `ub-mode` contract | move | 3 | docs/guidelines.md - what the guidelines say |
| `README.md` | 340-347 | Project precedence, unattended runs, skills cannot override, cleanup; two source links | move | 3 | docs/guidelines.md - what the guidelines say; docs/guidelines.md - why that file in each client |
| `README.md` | 349-351 | Marker pair around the block; first line records the source path | move | 3 | docs/guidelines.md - how the installer edits the file |
| `README.md` | 353-358 | Table: guidelines destination file per client and why there | move | 3 | docs/guidelines.md - why that file in each client |
| `README.md` | 360-365 | Create, append or replace the block; byte preservation; malformed markers | rewrite | 3 | docs/guidelines.md - how the installer edits the file |
| `README.md` | 367-370 | Publish by rename; symbolic links followed; hard links refused | move | 3 | docs/guidelines.md - how the file is published |
| `README.md` | 372-374 | Size of the guidelines file and the test that bounds it | move | 3 | docs/guidelines.md - size limit |
| `README.md` | 376-377 | Root `AGENTS.md` is a project map; Kiro may load nested `guidelines/AGENTS.md` | move | 1, 3 | docs/guidelines.md; docs/verification.md |
| `README.md` | 379 | Section heading `## Supported tools` | rewrite | 6 | README.md ## Skills; docs/skills.md |
| `README.md` | 381-384 | `drawio` versus `diagram-design`; pointer to the table | rewrite | 6 | README.md ## Skills |
| `README.md` | 386-387 | Skills table header: four client columns and runtime requirements | summarize | 6 | docs/skills.md ## How a skill starts; docs/skills.md ## What each skill needs; README.md ## Skills |
| `README.md` | 388-390 | Rows `grill-me`, `grill-with-docs`, `grilling` | summarize | 6 | docs/skills.md ## How a skill starts; docs/skills.md ## What each skill needs; docs/skills.md - the three grill skills, with the built-in `/grill-me` notice; README.md ## Skills |
| `README.md` | 391-393 | Rows `domain-modeling`, `handoff`, `teach` | summarize | 6 | docs/skills.md ## How a skill starts; docs/skills.md ## What each skill needs; README.md ## Skills |
| `README.md` | 394 | Row `reflect`: observed invocations and pending chat activation | summarize | 1, 6 | docs/skills.md ## How a skill starts; docs/skills.md ## What each skill needs; README.md ## Skills; docs/verification.md |
| `README.md` | 395 | Row `codebase-design` | summarize | 6 | docs/skills.md ## How a skill starts; docs/skills.md ## What each skill needs; README.md ## Skills |
| `README.md` | 396 | Row `research`: delegation, Codex skill run unverified | summarize | 1, 6 | docs/skills.md ## How a skill starts; docs/skills.md ## What each skill needs; README.md ## Skills; docs/verification.md |
| `README.md` | 397-401 | Rows `diagram-design`, `drawio`, `skill-creator`, `frontend-design`, `verification-planning` | summarize | 6 | docs/skills.md ## How a skill starts; docs/skills.md ## What each skill needs; README.md ## Skills |
| `README.md` | 402 | Row `ub-mode`: "optional quality-gate tools below" | summarize | 4, 6 | docs/skills.md ## How a skill starts; docs/skills.md ## What each skill needs; README.md ## Skills |
| `README.md` | 404-408 | Migration from `CONTEXT.md` to `GLOSSARY.md` | move | 6 | docs/skills.md |
| `README.md` | 410-414 | Settings that make five skills start by name only | summarize | 6 | docs/skills.md ## How a skill starts; README.md ## Skills |
| `README.md` | 416-420 | Antigravity `disable-model-invocation` pending; check for built-in `/grill-me` | summarize | 1, 6 | docs/skills.md ## How a skill starts; docs/skills.md - the three grill skills; README.md ## Skills; docs/verification.md |
| `README.md` | 422 | Link line "Skill sources and licenses" | move | 7 | README.md ## License |
| `README.md` | 424-427 | Notice on Fabio Akita's material and redistribution permission | move | 7 | README.md ## License |
| `README.md` | 429 | Section heading `## Plugins I pair with this` | move | 4 | docs/plugins.md |
| `README.md` | 431-437 | What `--with-plugins` does per client; manual marketplace registration | move | 4 | docs/plugins.md - commands per client, `--with-plugins` and `--no-plugins` |
| `README.md` | 439-448 | Table of the eight plugins with per-client commands | move | 4 | docs/plugins.md - the eight plugins and which clients the installer asks for each |
| `README.md` | 450-452 | `/code-review`, bundled `/simplify`, Playwright MCP needs Node.js | move | 4 | docs/plugins.md |
| `README.md` | 454-456 | Meaning of `superdesign@superdesign`; link to catalog sources and licenses | move | 4 | docs/plugins.md |
| `README.md` | 458-460 | Using Superpowers inside the `ub-mode` phases | move | 4 | docs/plugins.md |
| `README.md` | 462-468 | Antigravity sign-in, Kiro Powers versions, V3 engine, sign-in observation | move | 1, 4 | docs/plugins.md; docs/verification.md |
| `README.md` | 470-475 | Standalone MCP server config paths; Kiro skills served by MCP | move | 4 | docs/plugins.md |
| `README.md` | 477 | Section heading `## Verification` | rewrite | 1 | README.md ## Support status; docs/verification.md |
| `README.md` | 479 | Subheading `### Support matrix by layer` | rewrite | 1 | docs/verification.md |
| `README.md` | 481-487 | Matrix intro: three claims, meaning of Installed, evidence pointer, reserved sessions | summarize | 1 | docs/verification.md; README.md ## Support status |
| `README.md` | 489-498 | Support matrix table, eight rows by four clients | summarize | 1 | docs/verification.md; README.md ## Support status |
| `README.md` | 500-507 | Headless acceptance at `e2ee96a`: guidelines, `reflect`, subagents in two clients | move | 1 | docs/verification.md |
| `README.md` | 509-514 | Same run: second project with both hook registrations, one denial | move | 1 | docs/verification.md |
| `README.md` | 516-523 | Profile-only Git guard run at `3ba15c3` | move | 1 | docs/verification.md |
| `README.md` | 525-529 | Repeat at `714c859`: profile-only and portable modes, invocation counts | move | 1 | docs/verification.md |
| `README.md` | 531 | Subheading `### Installer (automated, offline)` | rewrite | 1 | docs/verification.md |
| `README.md` | 533-538 | How to run the suite; how tests and headless checks isolate the profile | move | 1, 2, 3, 4, 7 | CONTRIBUTING.md; docs/verification.md |
| `README.md` | 539 | Lead-in naming the two test files | move | 1 | docs/verification.md |
| `README.md` | 541-544 | Test: `--all --no-plugins` installs every part; second run changes nothing | move | 1 | docs/verification.md |
| `README.md` | 545-547 | Test: `--dry-run` changes nothing and calls no vendor CLI | move | 1 | docs/verification.md |
| `README.md` | 548-550 | Test: `--no-agents --no-hooks` without `python3`; missing or old `python3` reported | move | 1 | docs/verification.md |
| `README.md` | 551-553 | Test: third-party hook entries survive; corrupt `~/.codex/hooks.json` fails one step | move | 1 | docs/verification.md |
| `README.md` | 554-555 | Test: hard-linked hook file and symlinked `~/.gemini/config` refused | move | 1 | docs/verification.md |
| `README.md` | 556-559 | Test: interrupted run leaves no temporary file; handled signals roll back | move | 1 | docs/verification.md |
| `README.md` | 560-563 | Test: profile lock makes a second run exit; parallel runs serialized | move | 1 | docs/verification.md |
| `README.md` | 564-568 | Test: unmanaged `lib/hook_io.py` blocks hooks only; dry run matches real run | move | 1 | docs/verification.md |
| `README.md` | 569 | Test: guidelines file edited during setup is not overwritten | move | 1 | docs/verification.md |
| `README.md` | 570-574 | Test: registered hook commands run from the profile after the repository copy is deleted | move | 1 | docs/verification.md |
| `README.md` | 575-577 | Test: project Git guard defers to profile in Claude Code; both decide in Codex | move | 1 | docs/verification.md |
| `README.md` | 579-580 | Caveat: file and command-level checks do not show session loading | move | 1 | docs/verification.md |
| `README.md` | 582-585 | Offline acceptance at `323bed8`: export and isolated environment | move | 1 | docs/verification.md |
| `README.md` | 587-592 | Offline acceptance result table, four steps | move | 1 | docs/verification.md |
| `README.md` | 594-596 | Caveat: runs show installation; session loading is tracked by the matrix | move | 1 | docs/verification.md |
| `README.md` | 598-602 | Skill-activation checks at `963c788`: scope and limits | move | 1 | docs/verification.md |
| `README.md` | 604-609 | Per-client skill-activation evidence table, four clients | move | 1 | docs/verification.md |
| `README.md` | 611 | Lead-in: earlier catalog and client checks | move | 1 | docs/verification.md |
| `README.md` | 613-618 | Catalog and client-surface evidence table with a Pending column | move | 1 | docs/verification.md |
| `README.md` | 620-625 | Pending: signed-in chat checks for skills and plugin runtime | summarize | 1 | docs/verification.md; README.md ## Support status |
| `README.md` | 627-633 | Pending: interactive project discovery, glob rules, nested `AGENTS.md` | summarize | 1 | docs/verification.md; README.md ## Support status |
| `README.md` | 635 | Heading: Suggested, not installed | move | 4, 7 | docs/plugins.md ## Suggested, not installed; README.md ## Documentation |
| `README.md` | 637-638 | ub-mode companion tools: optional checks, skill falls back to project checks | move | 4 | docs/plugins.md ## Suggested, not installed |
| `README.md` | 640-645 | Nested list: crapper, dryer, mutator, uml-viewer with upstream links | move | 4 | docs/plugins.md ## Suggested, not installed |
| `README.md` | 647-648 | humanizer bullet: what it does, upstream link | move | 4 | docs/plugins.md ## Suggested, not installed |
| `README.md` | 650-655 | Claude Code label and humanizer plugin commands | move | 4 | docs/plugins.md ## Suggested, not installed |
| `README.md` | 657 | Label "In Codex (verified)" | rewrite | 1, 4 | docs/verification.md; docs/plugins.md ## Suggested, not installed |
| `README.md` | 659-662 | Codex humanizer plugin commands (code block) | move | 4 | docs/plugins.md ## Suggested, not installed |
| `README.md` | 664-666 | Antigravity and Kiro: use humanizer's SKILL.md as a standalone skill | rewrite | 4 | docs/plugins.md ## Suggested, not installed |
| `README.md` | 668 | Link line: manual tool sources and licenses | move | 4 | docs/plugins.md ## Suggested, not installed |
| `README.md` | 670 | Heading: Contributing | stay | 7 | README.md ## Contributing |
| `README.md` | 672-673 | Report problems or propose changes in GitHub Issues (sentence 1) | summarize | 7 | CONTRIBUTING.md; README.md ## Contributing |
| `README.md` | 674-675 | What to include in an issue (sentence 2) | move | 7 | CONTRIBUTING.md |
| `README.md` | 677-678 | Submit ready changes through pull requests (sentence 1) | summarize | 7 | CONTRIBUTING.md; README.md ## Contributing |
| `README.md` | 679-683 | Issue first is optional; edit the canonical source; run the sync script | move | 7 | CONTRIBUTING.md |
| `README.md` | 685-687 | Describe the PR and list the project checks you ran | move | 7 | CONTRIBUTING.md |
| `README.md` | 689-692 | License your contribution under MIT; credit and record adapted work | move | 7 | CONTRIBUTING.md |
| `README.md` | 694 | Heading: License | stay | 7 | README.md ## License |
| `README.md` | 696-702 | License paragraph: MIT scope, third-party terms, link to references | stay | 7 | README.md ## License |
| `hooks/README.md` | 1 | Page title with the phase label | rewrite | 5 | hooks/README.md |
| `hooks/README.md` | 21-22 | Three claims per client and the catch-all pending rule | move | 1 | docs/verification.md |
| `hooks/README.md` | 24-25 | Evidence table header | move | 1 | docs/verification.md |
| `hooks/README.md` | 26 | Evidence row: Claude Code headless session, Git guard | move | 1 | docs/verification.md |
| `hooks/README.md` | 27 | Evidence row: Codex hooks/list, trust review, codex exec | move | 1 | docs/verification.md |
| `hooks/README.md` | 28 | Evidence row: Kiro V3 ACP session without credentials | move | 1 | docs/verification.md |
| `hooks/README.md` | 29 | Evidence row: Antigravity, nothing run | move | 1 | docs/verification.md |
| `hooks/README.md` | 31-34 | Evidence: Claude Code Stop hook with a launcher-created registry | move | 1 | docs/verification.md |
| `hooks/README.md` | 36-44 | Evidence: profile guards and double registration at e2ee96a | move | 1 | docs/verification.md |
| `hooks/README.md` | 46-50 | What the automated hook tests check | move | 1 | docs/verification.md |
| `hooks/README.md` | 52-53 | Tests encode the adopted shape where vendor docs are silent | move | 1 | docs/verification.md |
| `hooks/README.md` | 200-203 | Claude Code: the project copy defers to the profile | summarize | 1 | hooks/README.md; docs/verification.md |
| `hooks/README.md` | 220 | Kiro and Antigravity: no observed activation | summarize | 1 | hooks/README.md; docs/verification.md |
| `hooks/README.md` | 222-225 | Codex probe ran both guards; Kiro and Antigravity still need a session | summarize | 1 | hooks/README.md; docs/verification.md |
| `hooks/README.md` | 236-241 | Local re-provisioning removes the duplicate guard, with its evidence | summarize | 1 | hooks/README.md; docs/verification.md |
| `hooks/README.md` | 273-274 | Kiro and Antigravity accept the flag; session behavior not measured | summarize | 1 | hooks/README.md; docs/verification.md |
| `hooks/README.md` | 352-354 | Scratch registry how-to: lead-in | move | 5 | docs/hooks.md `## Register temporary files` |
| `hooks/README.md` | 356-360 | Scratch registry how-to: launcher snippet | move | 5 | docs/hooks.md `## Register temporary files` |
| `hooks/README.md` | 362-367 | Scratch registry how-to: convention, one registry per launch, cleanup | move | 5 | docs/hooks.md `## Register temporary files` |
| `hooks/README.md` | 403-406 | Kiro Stop: documented behavior; effect in a session pending | summarize | 1 | hooks/README.md; docs/verification.md |
| `docs/steering-modes.md` | 16-18 | What the page records and where the evidence is | rewrite | 1 | docs/steering-modes.md |
| `docs/steering-modes.md` | 54-55 | Notes cells of the output-style table (third cell of each row) | summarize | 1 | docs/verification.md |
| `docs/steering-modes.md` | 83-85 | Loop started with the unattended append flag: not exercised (last sentence) | summarize | 1 | docs/verification.md |
| `docs/steering-modes.md` | 86-88 | Bullet "Observed in Claude Code" for the append flag | move | 1 | docs/verification.md |
| `docs/steering-modes.md` | 104-106 | Bullet "Observed in Codex CLI" for the instructions override | move | 1 | docs/verification.md |
| `docs/steering-modes.md` | 123-124 | Kiro headless route reserved for a manual check (clause after the dash) | summarize | 1 | docs/verification.md |
| `docs/steering-modes.md` | 135-136 | Antigravity headless route reserved for a manual check (clause after the dash) | summarize | 1 | docs/verification.md |
| `docs/steering-modes.md` | 160 | Heading `## Verification status` | stay | 1 | docs/steering-modes.md |
| `docs/steering-modes.md` | 162-167 | Verification table: client, observed, pending | move | 1 | docs/verification.md |

Baseline occurrences found by the pending-inventory search (spec, Anexo C)
that are **not** pending checks, and stay out of the pending list:

| File | Lines | Why it is not a pending check |
|---|---|---|
| `README.md` | 263-264 | Ordinary use: it lists the sources the name-collision check of scripts/sync_project_configs.py does not scan (a limit of the script, not a run that is missing). Stays with the collision rules (docs/subagents.md). |
| `README.md` | 326 | Table column header, not a statement; the pending cells of the table are listed row by row. |
| `README.md` | 417-419 | Instruction to the reader on how to tell which `/grill-me` is active (Antigravity ships a built-in command of that name); it reports no run. The design moves it to docs/skills.md as the built-in `/grill-me` warning. The repository's own open check on `grill-me` in a signed-in chat is README 620-622 (item kiro-agy-signed-in-chat-skill-checks). |
| `README.md` | 426 | License doubt, not a verification pending (the sentence starts on line 425: "Permission to redistribute Akita's material in ..."). Stays in the README license notice (README 424-427, text unchanged) and in docs/references.md under "Terms still unconfirmed". |
| `README.md` | 579-580 | Scope statement for the automated tests: it says what that evidence does not cover, not that a run is missing. What is missing per client is tracked in the support matrix (README 489-498). |
| `README.md` | 594-596 | Scope statement for the offline acceptance run; it defers to the support matrix (README 489-498), whose pending cells are listed one by one. |
| `README.md` | 613 | Table column header, not a statement; the pending cells of the table are listed row by row. |
| `README.md` | 657 | The current tree carries only the label "(verified)" and no pending wording. The design turns it into an evidence entry sourced from the README of commit 9923c3e; the notes list the three caveats that entry must carry. |
| `hooks/README.md` | 24 | Table column header, not a statement; the pending cells of the table are listed row by row. |
| `docs/steering-modes.md` | 162 | Table column header, not a statement; the pending cells of the table are listed row by row. |
| `docs/references.md` | 113 | License doubt, not a verification pending. Stays where it is in docs/references.md and is listed there under "Terms still unconfirmed"; docs/verification.md only points to that list. Full sentence (112-113): redistribution terms for the sourced Apache Hop, Pentaho, Dagster and Stata SVGs. |
| `docs/references.md` | 126 | License doubt, not a verification pending. Stays where it is in docs/references.md and is listed there under "Terms still unconfirmed"; docs/verification.md only points to that list. |
| `docs/references.md` | 295 | License doubt, not a verification pending. Stays where it is in docs/references.md and is listed there under "Terms still unconfirmed"; docs/verification.md only points to that list. Full sentence (294-295): "The hosted service terms remain unconfirmed." (Superdesign). |
| `docs/references.md` | 296 | License doubt, not a verification pending. Stays where it is in docs/references.md and is listed there under "Terms still unconfirmed"; docs/verification.md only points to that list. Full sentence (295-296): the applicable HashiCorp service terms. |
| `docs/revisao-antigravity-kiro.md` | 54 | General advice inside "Empacotamento próprio", about a package this repository would only build if it were distributed as a plugin ("Se houver necessidade de distribuir uma integração própria"). No such package exists, so no run is missing. The design keeps the decision not to package the repository as a plugin only in the archive. |

---

### Task 1: Evidence page, first rule stage, link test

**Files:**
- Create: `docs/verification.md`, `tests/test_docs.py`
- Modify: `README.md` (baseline 99-101, 177-181, 318-331, 462-468, 477-633,
  657)
- Modify: `hooks/README.md` (baseline 21-53, 200-203, 220-225, 236-241,
  273-274, 403-406, 410-411)
- Modify: `docs/steering-modes.md` (baseline 16-18, 54-55, 83-88, 104-106,
  123-124, 135-136, 160-167)
- Modify: `rules/docs-parity.md` (11-15), `rules/guidelines-budget.md` (19),
  `skills/reflect/SKILL.md` (82)
- Regenerate: `.claude/rules/`, `.agents/rules/`, `.kiro/steering/` copies of
  `docs-parity.md` and `guidelines-budget.md` (6 files)

**Inputs:** `inputs/task-1-line-map.md`, `inputs/pending-inventory.md`,
`inputs/evidence-inventory.md`, `inputs/side-edits.md` (sections on
`docs/steering-modes.md` and on the rule edits of step 1),
`inputs/extras-hooks-readme.md`, `inputs/extras-readme-477-633.md`,
`inputs/archive.md` (section "Facts to lift"). Spec sections: "Detalhe por página" for `docs/verification.md`,
`hooks/README.md` and `docs/steering-modes.md`; "Vocabulário"; "Regras e
arquivos que mudam o que os agentes leem"; "Teste"; Anexo A (`## Support
status`); Anexo C.

**Interfaces:**
- Produces: the headings of `docs/verification.md` listed in Shared
  Definitions; `## Support status` in the README; and in `tests/test_docs.py`:
  - `ROOT = Path(__file__).resolve().parents[1]`
  - `doc_files() -> list[Path]`: `README.md`, `CONTRIBUTING.md`, every
    `docs/*.md` (not recursive, so `docs/archive/` is out) and
    `hooks/README.md`, keeping only the files that exist.
  - `relative_links(text: str) -> list[tuple[int, str]]`: line number and
    target of each inline Markdown link outside fenced code blocks and inline
    code spans, skipping targets with a URL scheme (`https:`, `mailto:`) and
    anchor-only targets (`#x`). A colon elsewhere in a target is not a scheme:
    `/abs/setup.sh:31` is returned.

**Decisions:**
- `docs/verification.md` opens with one sentence saying what the page
  answers, then the sections in this order: `## State words` (Global
  Constraint 10, word for word, plus one sentence at the end of the Installed
  item: "It says nothing about a client reading them."), `## Support
  matrix`, `## Pending checks`,
  `## Evidence` with its seven subsections, `## Earlier runs`.
- Support matrix: the table of README 489-498 and its intro (481-487). This
  is rewritten text, written in its final form now: state words, no "Phase"
  labels, checked cell by cell (32 cells) in the report. Each cell keeps a
  short phrase next to the state word saying which of discovery, activation
  and effect it refers to. The first column gets a neutral header (not every
  row is a part). Claims per cell:
  - In the Claude Code and Codex cells, "reached the request", "listed" and
    "the spawned `researcher` received its installed prompt" mean discovery
    and activation, Observed with a mock API. Effect is Pending in those
    cells, because no real model was run (README 506 and 601-602).
  - In the hooks row, the denial the Git guard delivered is the effect,
    Observed with a mock API, for that hook only.
  - Claude Code, rules row: keep "once during development". The record does
    not say whether the API was a mock or real, so the cell says exactly
    that and claims neither.
  - Codex, rules row: "No glob rules: root pointers only" keeps the phrase
    and gets no state word.
  - Checks made by a vendor CLI outside a session (`agy plugin validate
    --strict`, `kiro-cli agent upgrade --dry-run`) are Installed, the cell
    names the command, and what a session must still show is Pending.
  - The caveat of README 483-484 is the sentence added to the Installed item
    of `## State words`.
  - The seven cells that say only `Pending` today (README 491, all four
    clients; 493, Kiro and Antigravity; 495, Antigravity) are decided by
    Global Constraint 10, not copied. Write `Documented. <claim> Pending`
    where a sentence of the tree says the vendor documents the behavior, and
    name that sentence in the report: rules in Kiro and Antigravity
    (activation; `AGENTS.md` 66-68), root `AGENTS.md` in Claude Code
    (discovery; `AGENTS.md` 81-83), project subagents in Antigravity
    (discovery; README 308). The other three (root `AGENTS.md` in Codex, Kiro
    and Antigravity) stay `Pending` followed by the claim. Do not add
    `Documented` from memory of a vendor page.
- `## Pending checks` is complete and grouped by client. Inside this section
  the only headings are client names and one group titled
  `### No specific client`. Never use a part name (`Hooks`, `Subagents`,
  `Plugins`, `Installer`, `Steering modes`, `Skills and guidelines`) as a
  heading here; mark parts with bold labels. GitHub gives an anchor to the
  first heading with a given text, and `#hooks`, `#subagents`, `#plugins`,
  `#installer` and `#steering-modes` must resolve to the subsections of
  `## Evidence`. Take the items from `inputs/pending-inventory.md` and apply
  these rulings:
  - The three blanket statements (`hooks-not-listed-is-pending`,
    `steering-not-observed-is-documented`, `kiro-agy-sessions-reserved`)
    become lead sentences, not list items: the first above the hooks
    evidence, the second above the steering evidence, the third above the
    Kiro and Antigravity items.
  - `codex-hooks-remaining-four`: the list names the three hooks with no
    recorded execution in Codex (the diagram validator, the scratch reminder
    and the canonical-sources guard) and says that the run at `b6adab6`
    recorded "the remaining four hooks" and that the project Git guard ran
    later, at `e2ee96a`. The moved evidence table keeps its original cell.
  - Add one item for Claude Code and Codex: a skill starting by request (the
    model choosing it from its description) has not been observed. Starting
    by name was observed for `reflect` in both clients; in Claude Code one
    more run also invoked `diagram-design`, `drawio`, `skill-creator` and
    `ub-mode` and found the five full bodies in the next request (README
    606). No other skill has a recorded start in either client; the sessions
    used a mock API. It backs the sentence "including a skill starting by
    request" in `## Support status`.
  - README 620-625 names no client. By its context (the table of Kiro and
    Antigravity surfaces above it) the item stays under Kiro and Antigravity.
  - README 627-633 says the interactive checks of project discovery are
    pending in all four clients: the Codex entry exists in the list even
    though the Codex row of `## Support status` (approved text) does not
    name it.
  - Add one item for the humanizer commands (README 657): repeat the two
    Codex commands on a recorded Codex version, and run the two Claude Code
    commands, which have no record.
  - Add to the Antigravity signed-in chat item: for `/grill-me`, confirm
    which copy answers and that it delegates to `grilling`.
  - README 263 "Not checked." is a limit of the name check, not a pending
    check. The sentence about a BOM or trailing spaces in Claude Code is
    pending.
  - Doubts about license terms are not pending checks. They stay in
    `docs/references.md`.
- Evidence, by section:
  - `### Skills and guidelines`: README 500-507 and 598-609.
  - `### Subagents`: README 318-331.
  - `### Hooks`: `hooks/README.md` 21-53, the evidence sentences of README
    177-181 and 509-529, and the observed sentences of `hooks/README.md`
    200-203, 220-225, 236-241, 273-274 and 403-406. The runs at `e2ee96a`
    and `3ba15c3` are told in both files today with different details. Keep
    both accounts whole, as pure moves, next to each other, and add one
    lead-in sentence per run naming the commit and the two client versions
    and saying that both accounts describe it. Do not merge them.
  - `### Plugins`: README 611-618, the observation in README 464-466, and an
    entry for the label "(verified)" of README 657, as the spec describes it
    (source: the README of commit `9923c3e`, lines 173-175 and 206; no Codex
    version was recorded, the run was not repeated, and there is no record
    for the Claude Code commands). The two commands were checked with the
    Codex CLI outside a session, so the state word is Installed, naming the
    CLI. README 620-625 holds no evidence: it becomes pending items only.
  - `### Steering modes`: the table and sentences that leave
    `docs/steering-modes.md`.
  - `### Installer`: README 539-596 and the two evidence sentences inside
    README 99-101. The `python3` and Perl lock helpers get no state word; the
    real `flock` program is one pending item.
  - `### Project instructions and rules`: only the observed clause of README
    630-632 (Claude Code loaded `.claude/rules/docs-parity.md` when it read
    `README.md` during development). The rest of 627-633 becomes pending
    items only.
  - A run that covers several parts (README 500-507, 516-523, 582-596) stays
    whole in one subsection; the other subsections link to it.
- `## Earlier runs`: a short dated list marked as earlier than subagents and
  hooks, from `inputs/archive.md`: the 38 tests on macOS and Debian 13.6, the
  permission test (a file with `uchg` survived and the next run kept the rest
  in `.bak-*`), and the run with Claude Code 2.1.330 and Codex 0.171.0. Give
  the counts as of that date. Name the source in words and date, without a
  link, because no current page may link to `docs/archive/`.
- Link targets inside the page: the two sentences that pointed to
  `hooks/README.md#verification-status` (README 181 and 485-486) point to
  `#hooks` on this page; "the limitations below" (`hooks/README.md` 53)
  becomes the phrase
  `the [known limitations](../hooks/README.md#known-limitations) of the hooks reference`
  (the one phrase of moved evidence whose words change, because "below"
  would point outside the page; name it in the report); the link of README
  523 keeps its anchor behind `../hooks/README.md`; the link of README
  507 becomes `steering-modes.md`.
- In moved evidence change nothing but link targets. The column header
  `Observed`, the "Phase" labels and the status words "verified",
  "measured" and "unmeasured" inside moved evidence wait for Task 11. The
  other words of moved evidence ("disposable", "fixture", "checkout") never
  change.
- README: `## Verification` (477) becomes `## Support status`, in place, with
  the text of Anexo A (spec lines 891-904, copied from the file, not
  retyped). Two sentences of README 533-538 say how to run the tests
  ("Run `python3 -m unittest discover -s tests` for the full suite." and
  "Run the suite with `/usr/bin/python3` on macOS to cover Python 3.9.").
  They stay in the README, right below the new section under a temporary
  `### Running the tests`, until Task 7 moves them to `CONTRIBUTING.md`. The
  other two sentences of 533-538 describe the runs and go to `### Installer`.
  `## Support status` is permanent: no later task removes it.
- README text that leaves in this task is replaced by one state sentence and
  a link to `docs/verification.md` (README 99-101: the stub says that a run
  with the real `flock` program is Pending). README 263-267, 285, 310-312,
  376-377, 394-396 and 416-419 are not edited here: their pending items enter
  the list now and the text moves in Tasks 3 and 6.
- README 464-466: move only the observation ("On CLI 2.37.0 ... The test
  profile reached the sign-in prompt."). The instruction stays without the
  version number, with a state word and a link.
- README 657: the label "In Codex (verified)" becomes "In Codex" with the
  state word Installed, `Pending` for the repeat, and a link to
  `docs/verification.md#plugins`, on one line. Add 657 to the Modify list.
- `hooks/README.md`: line 19 stays; lines 21-53 become one status line and a
  link to `../docs/verification.md#hooks`. Split 200-203, 220-225, 236-241,
  273-274 and 403-406 by sentence: only the observed or pending sentences
  leave, each replaced by a state word and the link. "see the status table
  above" (202) and "the Codex headless probe above" (222) point to that link
  now. Lines 410-411 keep the limitation and gain `Pending` and the link.
  The hash `de880b3` (line 92) stays.
- `docs/steering-modes.md`: use the "left in place" texts of
  `inputs/side-edits.md`. A bullet that would lose its subject starts with a
  short noun phrase ("This flag:", "This override:"). The heading
  `## Verification status` (160) stays above the state lines and the link.
  Lines 16-18 point to `verification.md#steering-modes`.
- Rule edits, first stage (texts in `inputs/side-edits.md`):
  `rules/docs-parity.md` 11-15 say the three claims are separated "in
  `docs/verification.md`" and that what needs an authenticated session "stays
  listed as Pending in `docs/verification.md`";
  `rules/guidelines-budget.md:19` and `skills/reflect/SKILL.md:82` say
  `docs/verification.md` in place of `README.md`. Nothing else in those files
  changes.

- [ ] **Step 1: Write the failing test for the link extractor**

Create `tests/test_docs.py` with the module docstring, `ROOT`, and:

```python
class LinkExtractionTests(unittest.TestCase):
    def test_finds_relative_links_and_skips_code_urls_and_anchors(self):
        text = (
            "[a](docs/a.md#x) `[b](nope.md)` [c](https://e.org) [d](#top)\n"
            "```\n"
            "[e](nope2.md)\n"
            "```\n"
            "[f](../f.md) [g](mailto:x@e.org) [h](/abs/setup.sh:31)\n"
        )
        self.assertEqual(
            relative_links(text),
            [(1, "docs/a.md#x"), (5, "../f.md"), (5, "/abs/setup.sh:31")],
        )
```

- [ ] **Step 2: Run it and watch it fail**

Run: `python3 -m unittest tests.test_docs -v`
Expected: ERROR with `NameError: name 'relative_links' is not defined`.

- [ ] **Step 3: Implement `relative_links(text: str) -> list[tuple[int, str]]` and `doc_files() -> list[Path]`**

Regular expressions over the text, line by line, tracking fenced blocks; no
Markdown library.

- [ ] **Step 4: Add the repository test**

```python
class DocsLinkTests(unittest.TestCase):
    def test_relative_links_resolve(self):
        broken = []
        for path in doc_files():
            for line, target in relative_links(path.read_text(encoding="utf-8")):
                if not (path.parent / target.split("#", 1)[0]).exists():
                    broken.append(f"{path.relative_to(ROOT)}:{line} -> {target}")
        self.assertEqual(broken, [])
```

Run: `python3 -m unittest tests.test_docs -v`
Expected: 2 tests, OK, on the untouched tree. If a link is already broken,
fix that link in this task and say so in the report. Run it also with
`/usr/bin/python3 -m unittest tests.test_docs -v` (Python 3.9 on macOS):
same result. The file must run on Python 3.9.

- [ ] **Step 5: Prove the repository test can fail**

Append `[x](docs/nope.md)` as a last line of `README.md`, run the test,
expect FAIL naming `README.md:<n> -> docs/nope.md`, then remove the line.
`git status --short` shows only `?? tests/test_docs.py`.

- [ ] **Step 6: Write `docs/verification.md`**

Follow the decisions above and the line map. Build the pending list before
moving anything.

- [ ] **Step 7: Replace the evidence in `README.md`, `hooks/README.md` and `docs/steering-modes.md` with state word and link**

- [ ] **Step 8: Apply the three first-stage rule edits and regenerate**

Run: `python3 scripts/sync_project_configs.py`
Expected: six files rewritten under `.claude/rules/`, `.agents/rules/` and
`.kiro/steering/`.

- [ ] **Step 9: Account for every pending item and every removed passage**

For each item in the "Items" table of `inputs/pending-inventory.md`, put in
the report the line of `## Pending checks` (or the lead sentence, for the
three blanket statements) that carries it. For each baseline block this task
removed from `README.md`, `hooks/README.md` and `docs/steering-modes.md`,
quote the state word and the link left in its place. An item or a block with
no counterpart is a defect: fix it before the commit.

- [ ] **Step 10: Run the checks**

```bash
for h in 71eea18 e2ee96a 3ba15c3 714c859 323bed8 963c788 46a52f0 b6adab6 469a03f 81a4646; do
  grep -q "$h" docs/verification.md || echo "MISSING $h"; done
for v in 2.1.334 0.173.0 2.37.0 1.5.13 1.5.23 2.36.0 1.4.121; do
  grep -qF "$v" docs/verification.md || echo "MISSING $v"; done
grep -nE '71eea18|e2ee96a|3ba15c3|714c859|323bed8|963c788|46a52f0|b6adab6|469a03f|81a4646|9923c3e' \
  README.md hooks/README.md docs/steering-modes.md
grep -c 'de880b3' hooks/README.md
grep -n '^## Verification status$' hooks/README.md docs/steering-modes.md
grep -nE '2\.1\.334|0\.173\.0|2\.37\.0|1\.5\.13|1\.5\.23|2\.36\.0|1\.4\.121' \
  hooks/README.md docs/steering-modes.md
grep -nE '2\.37\.0|2\.1\.334|1\.5\.23|2\.36\.0|1\.4\.121' README.md
grep -n 'docs/verification.md' rules/docs-parity.md rules/guidelines-budget.md skills/reflect/SKILL.md
grep -rn "README" rules/guidelines-budget.md skills/reflect/SKILL.md | grep -n 'support matrix\|real-session'
python3 scripts/sync_project_configs.py --check
python3 -m unittest discover -s tests
/bin/bash -n setup.sh
```

Expected: the two loops print nothing; the third command prints nothing; the
count is `1`; one heading line per file; the two version searches print
nothing (README 231 and 285 keep `0.173.0` and `1.5.13` until Task 3, which
is why they are not in the README search); `docs/verification.md` is named
in the three files; the `README` search prints nothing; the last three
commands pass.

- [ ] **Step 11: Commit**

```bash
git add docs/verification.md tests/test_docs.py README.md hooks/README.md \
  docs/steering-modes.md rules/docs-parity.md rules/guidelines-budget.md \
  skills/reflect/SKILL.md .claude/rules .agents/rules .kiro/steering
git commit -m "Give evidence and pending checks one page"
```

The body says why, what moved and the checks that passed.

### Task 2: Installer page and the README sections Install, Update, Uninstall

**Files:**
- Create: `docs/installer.md` (about 170 lines)
- Modify: `README.md` (baseline 5, 9-151)
- Modify: `hooks/README.md` (under `## Installer`: the bullets at baseline
  79, 147-153 and 156-158)

**Inputs:** `inputs/task-2-line-map.md`, `inputs/extras-readme-1-151.md`,
`inputs/extras-hooks-readme.md` (items "(b)"), `inputs/archive.md` (spec
lines 13-20 and plan line 382 under "Facts to lift"). Spec sections: "README"
with its subsections `## Install`, `## Update`, `## Uninstall`; "Detalhe por
página" for `docs/installer.md`.

**Interfaces:**
- Consumes: `docs/verification.md#earlier-runs`, `#installer`,
  `#pending-checks` (Task 1).
- Produces: README headings `## Install`, `### What a run changes in your
  profile`, `## Update`, `## Uninstall`; `docs/installer.md` with
  `## Requirements`, `## Options`, `## What happens to existing files`.

**Decisions:**
- `## Quick start` (README 9) becomes `## Install`, followed by `## Update`
  and `## Uninstall`, in the same place. Line 5 changes
  `[Quick start](#quick-start)` to `[Install](#install)`. Budgets: 54, 14 and
  26 lines.
- `## Install` holds, in this order:
  1. Requirements, three items: Bash 3.2 or newer (keep "(macOS `/bin/bash`
     works)"); `python3` 3.9 or newer for subagents and hooks, without it
     skills and guidelines still install, and `--no-agents --no-hooks` needs
     no Python; the installed hooks call `python3` every time the client runs
     them. The list ends with `[All requirements](docs/installer.md)`. The
     lock-program requirement leaves the README whole.
  2. Commands: `git clone https://github.com/felipe3246/gonzales-skills-harness.git`,
     `cd gonzales-skills-harness`, `./setup.sh --claude --dry-run`,
     `./setup.sh --claude`.
  3. One sentence with the other options, naming `--codex`, `--kiro`,
     `--antigravity`, `--all`, `--no-agents`, `--no-hooks` and
     `--with-plugins`. With no client option the installer opens a menu.
  4. One sentence on the plugin question: in a terminal, a real run asks
     once, in Portuguese, whether to install the plugins; only `y` or `Y`
     means yes; Enter or any other answer means no; `--no-plugins` skips the
     question. This holds for any client selection (`setup.sh:152-160`); the
     baseline README says only `--all`.
  5. The Codex trust sentence (Shared Definitions).
  6. `### What a run changes in your profile`: four items, one per part,
     saying what happens to what is already there. Skills: a managed copy is
     replaced whole, and another folder with the same name moves to
     `.bak-<timestamp>`. Guidelines: one marked block; the rest of the file
     stays. Subagents: four files per client; a file of yours at the same
     path, or one that declares one of the four names, makes the installer
     refuse the subagents of that client without writing anything, until you
     move it. Hooks: the scripts go to
     `~/.local/share/gonzales-harness/hooks/` and the entries are merged into
     the client's hook configuration, keeping third-party entries. Then the
     destinations table of README 52-57: keep the first column with its
     `(--no-agents)` and `(--no-hooks)` labels and the four client columns,
     including `~/.agents/skills/` for Codex; the "How it is managed" column
     becomes the four items. The block ends with: "There is no single
     uninstall command: one command removes the hooks, and skills, guidelines
     and subagents are removed by hand. [Uninstall](#uninstall)".
- `## Update` holds: `git pull` and run `./setup.sh` again with the same
  options; what is replaced (managed copies, whole, including files added
  inside them; edit in `skills/<name>/`, not in the profile); what stays
  (everything outside the markers, and the `.bak-*` folders); a skill removed
  or renamed in `skills/` stays in the profile until its folder is deleted by
  hand, and a subagent removed from `agents/` is deleted by the installer
  (README 73-75, with the full fact; Task 3 shortens it); the Codex sentence
  for `## Update`.
- `## Uninstall` holds, in this order: hooks (from inside a clone,
  `python3 hooks/install_hooks.py --client all --uninstall`, or one
  `--client`; whoever deleted the clone clones again, because the installer
  is not copied to the profile; the command removes the managed entries and,
  on the last client, the scripts; third-party entries stay; a configuration
  file may be left as `{}`); a warning not to delete the scripts folder by
  hand while entries are still registered; skills (in each client's skills
  folder, delete the folders that contain `.installed-from`); guidelines (in
  the four files, delete from `<!-- project-guidelines:start -->` to
  `<!-- project-guidelines:end -->`; delete the file only if nothing else is
  left, the usual case in Claude Code and Kiro; in `~/.codex/AGENTS.md` and
  `~/.gemini/AGENTS.md` delete only the block); subagents (in each client's
  agents folder, delete the files that carry the generated marker, and say
  how to recognize it); plugins (through each client's CLI); `--no-agents`
  and `--no-hooks` skip the part in that run and remove nothing; `.bak-*`
  folders are the user's earlier content and stay.
- `docs/installer.md` holds: `## Requirements` (complete, including the lock
  program: a real run with none of `python3`, Perl and `flock` stops before
  writing); `## Options` (a table with every option of `setup.sh:75-88`,
  including `--kiro`, and the menu shown when no client is passed,
  `setup.sh:99-119`); the plugin question (any selection in a terminal; no
  terminal or `--dry-run` means no question); recipes (the seven commands of
  README 20-28); order and failures, including the final summary (README
  46-50, 123-127, 135-143); `## What happens to existing files` (README
  108-121; the warning of README 80-81); write guarantees of the subagent and
  hook installers, said once (README 59-72, 86-98, 102-103), ending with the
  link `[Hook installer and rollback](../hooks/README.md#installer)`; the
  three limitations of the old plan's line 382, with a link to
  `verification.md#earlier-runs`; dry run (README 129-133); the installer
  prints in Portuguese; update and uninstall as one link to the README.
- The third limitation is conditional: the next run moves what is left to
  `.bak-*` and installs again only when the failed removal deleted
  `.installed-from`. If the immutable file is `.installed-from` itself, the
  next run fails the same way.
- Spec lines 17 and 18 of the 2026-12-01 record are out of date: today
  `--no-plugins` and `--with-plugins` both still install subagents and hooks.
  Check every option description against `setup.sh` and
  `tests/test_setup.py`, not against the old record.
- README 70-73 ("Only a file that carries the generated marker ...") is about
  subagents. It goes to the write guarantees of `docs/installer.md` now;
  Task 3 moves it to `docs/subagents.md`.
- README 105-106: use the Codex trust sentence in `## Install` and the
  `## Update` sentence. `hooks/README.md` 388-389 is aligned in Task 5.
- README 144-151 duplicates `hooks/README.md` 71-80 and is dropped from the
  README. `hooks/README.md` gains only what it does not say yet: the example
  clause "for example after a first run stopped before writing
  `installed.json`" (bullet at 79); that `setup.sh` makes this one call in a
  real run and in `--dry-run`, and "no other client depends on them"
  (`--per-client` bullet, 147-153); and, in the
  `--empty-claude-attribution` bullet (156-158), that `setup.sh` never passes
  the flag, so Claude Code's own `attribution` setting is left as it is.
- The stub left by Task 1 for README 99-101 moves with README 86-103 into
  `docs/installer.md`.

- [ ] **Step 1: Write `docs/installer.md`**

- [ ] **Step 2: Rewrite README 9-151 as `## Install`, `## Update` and `## Uninstall`, and fix the link on line 5**

- [ ] **Step 3: Add the four clauses to `hooks/README.md`**

- [ ] **Step 4: Check the options and the banned strings**

```bash
for o in --claude --codex --kiro --antigravity --all --with-plugins --no-plugins \
  --no-agents --no-hooks --dry-run --help; do
  grep -q -- "$o" docs/installer.md || echo "MISSING $o"; done
sed -n 75,88p setup.sh
awk '/^## Install$/,/^## What.s in here$/' README.md | grep -nE 'umask|descriptor 9|installed\.json|SIGTERM'
grep -n 'quick-start' README.md
grep -n 'uchg' docs/installer.md
grep -n 'verification.md#earlier-runs' docs/installer.md
```

Expected: the loop prints nothing; every option of the `sed` output is a row
of the `## Options` table with a description that matches the code; the
`awk` pipeline and the `quick-start` search print nothing; the last two
print at least one line each. The report quotes the three limitation
sentences next to their sources in `inputs/archive.md` ("Facts to lift").

- [ ] **Step 5: Run `## Uninstall` in a test profile**

Run this step as one script in one shell invocation: `run`, `$tmp` and
`$home` do not survive between separate shell calls. Start with the wrapper
of Global Constraint 12 and stop unless
`[ -n "$home" ] && [ -d "$home" ] && [ "$home" != "$HOME" ]`. Then
`run ./setup.sh --all --no-plugins`. Then apply `## Uninstall` step by step,
using only what the section says, with two translations: the hook command
runs as `run python3 hooks/install_hooks.py --client all --uninstall` (never
bare), and every `~/` path of the section is written as `"$home"/`. Then:

```bash
[ -n "$home" ] && [ -d "$home" ] || { echo 'home is not set'; exit 1; }
find "$home" -type f -exec sh -c 'printf "%s: " "$1"; head -c 200 "$1" | tr "\n" " "; echo' _ {} \;
find "$home" -type f \( -name '.installed-from' -o -name '*gonzales*' -o -name 'project-guidelines*' \)
rm -rf "$tmp"
```

Expected: the only files left are the hook configuration files holding `{}`
and the two shared `AGENTS.md` files holding a blank line; the second `find`
prints nothing; the folders setup created are empty. If the section as
written leaves anything else, fix the section and run it again. Paste both
outputs into the report.

- [ ] **Step 6: Run the three checks of Global Constraint 14**

- [ ] **Step 7: Commit**

```bash
git add docs/installer.md README.md hooks/README.md
git commit -m "Explain install, update and uninstall in the README"
```

### Task 3: Subagents and guidelines pages

**Files:**
- Create: `docs/subagents.md` (about 140 lines), `docs/guidelines.md` (about
  100 lines)
- Modify: `README.md` (baseline 164, 169, 219-316, 333-377, and the
  `## Update` bullet written in Task 2)
- Modify: `docs/installer.md` (link to `docs/guidelines.md`; the sentence
  from README 70-73 leaves)

**Inputs:** `inputs/task-3-line-map.md`, `inputs/extras-readme-153-331.md`,
`inputs/extras-readme-333-475.md`, `inputs/evidence-inventory.md`,
`inputs/archive.md` (spec lines 33-38 under "Facts to lift"). Spec: "Detalhe
por página" for both pages.

**Interfaces:**
- Consumes: `docs/verification.md#subagents`, `#pending-checks`;
  `docs/installer.md`.
- Produces: `docs/subagents.md`, `docs/guidelines.md`. The README keeps the
  headings `## Subagents` and `## Guidelines` with one line each (a link to
  the page, and for subagents the state sentence left by Task 1) until
  Task 6.

**Decisions:**
- `docs/subagents.md`: the four subagents first; then the format of the
  source, what each client receives, precedence and, last, the name-collision
  rules. It receives the sentence of README 70-73 and the detail "after
  verifying its ownership marker" of README 73-75, merged with README
  295-296; the `## Update` bullet in the README becomes the short form.
- Model and effort have one home, `docs/steering-modes.md`. README 276-278
  shrink to one sentence and a link to `steering-modes.md` (no fragment
  until Task 8). The "Model and effort" column of README 280-285 is removed;
  before removing it, compare each of its four cells with
  baseline `docs/steering-modes.md` 140-154
  (`git show 4c0e0cb:docs/steering-modes.md | sed -n '140,154p'`) and record
  the comparison in the report.
- README 231 (`Codex 0.173.0`, the loader note) and 285 (`agy` 1.5.13, the
  guide the tool mapping came from) say since when a behavior holds: they
  stay on `docs/subagents.md`, next to the behavior. The loader note is a
  fact read in Codex source and gets no state word. It carries two paths:
  `codex-rs/agent-roles/src/discovery.rs` for the sorted walk of `*.toml`
  files (named in `scripts/sync_project_configs.py:474-476`) and
  `codex-rs/agent-roles/src/loader.rs` for keeping the first file of a name
  and warning about the rest (the path README 304 already cites). Write the
  paths as a separate sentence after the note, so the moved sentences of
  README 229-240 stay word for word.
- The sentences of README 263-267 and 310-312 move word for word. After each
  pending sentence add `Pending` and the link as a separate sentence, for
  example `Pending: [Pending checks](verification.md#pending-checks)`. Do
  not reword the moved sentence; Task 11 does that. The cell of README 285 is
  rewritten text: "Not measured" becomes `Pending` with the same link now.
  README 263 "Not checked." is a limit of the name check and stays as it is.
- `docs/guidelines.md`: what the guidelines say; why they live in that file
  in each client, with the caveats of README 341-342 and 356
  (`AGENTS.override.md` in Codex, precedence between the user's file and the
  project's); how the installer edits the file (the table of marker states,
  checked against `setup.sh` and `tests/test_setup.py`, including the states
  the 2026-12-01 record does not list: a path that is not a regular file, a
  link to a file, a file without write permission, a file with several hard
  links, a file changed during the run); how the file is published (links
  followed, refusal when there are hard links); the size limit.
- README 376-377: the sentence moves to `docs/guidelines.md` with state
  words and a link; its pending item is already in the list.
- `docs/installer.md` gains the link to `docs/guidelines.md` for the
  guidelines block.
- README 164 `[Guidelines](#guidelines)` points to `docs/guidelines.md` and
  README 169 `See "Subagents" below` becomes a link to `docs/subagents.md`.
- Blocks 340-347 and 376-377 keep their sentences but are split between
  sections: account for them sentence by sentence in the ledger.

- [ ] **Step 1: Write `docs/subagents.md`**
- [ ] **Step 2: Write `docs/guidelines.md` and check the marker table against `setup.sh:433-619`**
- [ ] **Step 3: Replace README 219-316 and 333-377 with one line each, fix lines 164 and 169, shorten the `## Update` bullet, update `docs/installer.md`**
- [ ] **Step 4: Run the checks**

```bash
grep -niE 'hard link|hard-link' README.md
grep -nE '0\.173\.0|1\.5\.13' README.md
grep -n '#guidelines\|Subagents" below' README.md
grep -nE '2\.1\.334|2\.37\.0|1\.5\.23|2\.36\.0|1\.4\.121' docs/subagents.md docs/guidelines.md
```

Expected: all four print nothing. Then the three checks of Global
Constraint 14.

- [ ] **Step 5: Commit**

```bash
git add docs/subagents.md docs/guidelines.md docs/installer.md README.md
git commit -m "Move subagents and guidelines to their own pages"
```

### Task 4: Plugins page

**Files:**
- Create: `docs/plugins.md` (about 100 lines)
- Modify: `README.md` (baseline 402, 429-475, 635-668)
- Modify: `docs/references.md` (baseline 300-304)
- Modify: `docs/installer.md` (README baseline 123-127 has been there since
  Task 2; see the decision)

**Inputs:** `inputs/task-4-line-map.md`, `inputs/extras-readme-333-475.md`,
`inputs/extras-readme-635-702.md`, `inputs/side-edits.md`
("docs/references.md: other edits"). Spec: "Detalhe por página" for
`docs/plugins.md`.

**Interfaces:**
- Consumes: `docs/verification.md#plugins`; `README.md#install`;
  `docs/installer.md#options`.
- Produces: `docs/plugins.md` with `## Suggested, not installed`.

**Decisions:**
- The page holds: the eight plugins and for which clients the installer asks
  for each; the commands per client; `--with-plugins` and `--no-plugins`,
  said here in the page's own words, for plugins only, with a link to
  `installer.md#options`;
  `## Suggested, not installed` (README 635-668).
- `docs/installer.md` keeps its option rows, the plugin question and the four
  sentences of README 123-127 word for word (a `move` block, checked in
  Task 11). Trim from `docs/installer.md` only text Task 2 wrote beyond
  those about what each client's CLI runs, and leave a link to `plugins.md`
  in its place. If there is none, trim nothing and say so in the report.
- "skill directories above" (README 665-666) becomes a link to
  `../README.md#what-a-run-changes-in-your-profile` for the profile folders.
  Task 6 adds the link to `skills.md` for the project folders.
- The label of README 657, already edited by Task 1, moves with its link
  re-pathed to `verification.md#plugins`.
- README 402, "the optional quality-gate tools below": "below" becomes a
  link to `docs/plugins.md#suggested-not-installed`.
- The README keeps the heading `## Plugins I pair with this` with one line
  linking to `docs/plugins.md`, until Task 6, and the heading
  `## Suggested, not installed` with one line linking to
  `docs/plugins.md#suggested-not-installed`, until Task 7 (`setup.sh` prints
  a pointer to that README section).
- `docs/references.md` 300-304: "The README points to" becomes "The plugins
  page points to", and `[README setup options](../README.md)` becomes
  `[Plugin setup options](plugins.md)`. Lines 305-307 stay.
- Versions that say since when (Kiro CLI 2.25.0, 3.7.0+, Kiro IDE 1.4.26+,
  Node.js 20+) stay on this page next to the behavior.

- [ ] **Step 1: Write `docs/plugins.md`**
- [ ] **Step 2: Replace the two README sections, fix README 402, edit `docs/references.md` and `docs/installer.md`**
- [ ] **Step 3: Run the checks**

```bash
sed -n 796,842p setup.sh
grep -n 'The README points to' docs/references.md
grep -n 'humanizer\|crapper\|marketplace add' README.md
grep -n '^## Suggested, not installed$' README.md docs/plugins.md
```

Expected: the plugin lists per client in `docs/plugins.md` equal the lists
in the `sed` output (8 for Claude Code, 8 for Codex, 2 for Antigravity:
`context7` and `superpowers`, 2 for Kiro: `context7` and `terraform`); the
second and third commands print nothing; the fourth prints one line per
file. Then the three checks of Global
Constraint 14.

- [ ] **Step 4: Commit**

```bash
git add docs/plugins.md docs/installer.md docs/references.md README.md
git commit -m "Move the plugins to their own page"
```

### Task 5: Hooks page and the hooks reference

**Files:**
- Create: `docs/hooks.md` (about 90 lines)
- Modify: `hooks/README.md` (title; baseline 192, 352-369, 388-389)
- Modify: `README.md` (baseline 172-176)

**Inputs:** `inputs/task-5-line-map.md`, `inputs/extras-hooks-readme.md`,
`inputs/client-docs.md`. Spec: "Detalhe por página" for `docs/hooks.md` and
`hooks/README.md`.

**Interfaces:**
- Consumes: `README.md#uninstall`; `docs/verification.md#hooks`.
- Produces: `docs/hooks.md` with `## Turn hooks off` and `## Register
  temporary files`; the title `# Hooks reference`.

**Decisions:**
- `docs/hooks.md` is written in the user's terms (denied, asked, warned). It
  summarizes `hooks/README.md` 1-17 and 276-287, which stay there. The other
  origins the spec lists for this page (`hooks/README.md` 62, 103-104,
  156-158, 188-190, 210, 255-258, 346-348, 387-389) are sources for a
  restatement and also stay. Only 352-367 leaves `hooks/README.md`.
- It names the four hooks a profile gets and says in one sentence that a
  fifth guard, for the generated copies, exists only in this repository's
  project, with a link to `../hooks/README.md`.
- `## Turn hooks off`, with the wording of `inputs/client-docs.md`:
  - All hooks of a client: link to `../README.md#uninstall`; `--no-hooks`
    only stops installing.
  - One hook in Kiro or Antigravity: `"enabled": false` on the hook, which
    the installer keeps when it runs again (and `--uninstall` still removes
    the entry). The clients document the field; its effect in a session is
    Pending.
  - One hook in Codex: Codex documents that `/hooks` can disable one hook
    without removing it, and that a hook not trusted yet is skipped.
  - Claude Code: it documents no way to disable one hook while keeping it
    configured; `"disableAllHooks": true` in a settings file turns off every
    user, project, local and plugin hook, not only the ones installed here,
    together with any custom status line and file suggestion command.
  - Do not copy the vendor word "non-managed": in this repository "managed"
    means written by the installer.
- One line on `--empty-claude-attribution`, including that `setup.sh` never
  passes it.
- `## Register temporary files` receives the how-to of `hooks/README.md`
  352-367 (how to create the registry and the launcher snippet). In
  `hooks/README.md` one sentence stays with the link
  `../docs/hooks.md#register-temporary-files`; that sentence names
  `--new-registry` and `GONZALES_SCRATCH_REGISTRY`, and line 369 names the
  variable instead of "the launcher variable".
- The remedy `git remote set-head <remote> --auto` for when the Git guard
  cannot find the default branch.
- `hooks/README.md`: the title becomes `# Hooks reference` and "(Phase 2)"
  goes. Right under the title, above the existing paragraph (baseline 3-6,
  which stays), one sentence says what the reference answers and points to
  `../docs/hooks.md` for readers who want the short version. Lines 388-389: "a hook definition or script"
  becomes the definition only, followed by the sentence that Codex documents
  a new review after a script change only for hooks bundled in a plugin, and
  the hooks installed here are entries in `~/.codex/hooks.json`. Line 192
  already agrees and stays.
- README 172-176: the bullet keeps only what `CONTRIBUTING.md` will need in
  Task 7 (the path and one clause), with a link to `docs/hooks.md`.

- [ ] **Step 1: Write `docs/hooks.md`**
- [ ] **Step 2: Edit `hooks/README.md` and README 172-176**
- [ ] **Step 3: Check each switch against its source**

`--uninstall` and `"enabled": false` against `hooks/install_hooks.py`
(lines 302-345); `--no-hooks` against `setup.sh:84-85`; the Codex and Claude
Code sentences against the quotes in `inputs/client-docs.md`. Record each
comparison in the report.

- [ ] **Step 4: Run the checks**

```bash
grep -nE '^## Installer$|^## Verification status$|^#### Opt-in: leave the Git guard to the profile' hooks/README.md
grep -hoE '(^|[ `(])hooks/[A-Za-z0-9_./-]*[A-Za-z0-9_/-]' docs/hooks.md hooks/README.md | sed -E 's/^[ `(]//' | sort -u | while read -r p; do [ -e "$p" ] || echo "MISSING $p"; done
grep -nE 'status table above|probe above|Phase 2|definition or script' hooks/README.md
grep -nE '^## Turn hooks off$|^## Register temporary files$' docs/hooks.md
```

Expected: three heading lines; the loop prints nothing; the third command
prints nothing; two heading lines. Then the three checks of Global
Constraint 14.

- [ ] **Step 5: Commit**

```bash
git add docs/hooks.md hooks/README.md README.md
git commit -m "Add a short hooks page and keep the reference technical"
```

### Task 6: README top and the skills page

**Files:**
- Create: `docs/skills.md` (about 140 lines)
- Modify: `README.md` (baseline 1-7, 182-184, 188-217, 379-427, and the
  one-line sections left by Tasks 3 and 4)
- Modify: `docs/plugins.md` (one link in the humanizer sentence)

**Inputs:** `inputs/task-6-line-map.md`, `inputs/extras-readme-153-331.md`,
`inputs/extras-readme-333-475.md`. Spec: "README" (table), Anexo A (spec
lines 768-905, copy from the file), "Detalhe por página" for
`docs/skills.md`, Anexo B.

**Interfaces:**
- Consumes: every page created so far; `docs/verification.md#pending-checks`
  and `#skills-and-guidelines`.
- Produces: the README top and the sections `## What you get`, `## Skills`,
  `## Subagents`, `## Hooks`; `docs/skills.md` with `## How a skill starts`
  and `## What each skill needs`.

**Decisions:**
- The README from line 1 to just before `## Install` becomes the text of
  Anexo A, word for word: title, three paragraphs, navigation line,
  `## What you get`, `## Skills`, `## Subagents`, `## Hooks`. Two
  differences from Anexo A: the navigation line omits
  `[Documentation](#documentation)` until Task 7 creates that section, and
  `## Support status` is already in the file from Task 1 and stays where it
  is.
- The one-line sections `## Subagents`, `## Guidelines` and `## Plugins I
  pair with this`, and the old `## How it works` and `## Supported tools`,
  leave the README. README 182-184 is absorbed by the new top. The new
  sections are inserted above `## Install`; `## Install`, `## Update`,
  `## Uninstall`, `## Support status` and the one-line
  `## Suggested, not installed` are not moved.
- `docs/plugins.md`: the humanizer sentence gains the link to `skills.md`
  for the project skill folders.
- README 422-427 (the link "Skill sources and licenses" and the notice on
  Fabio Akita's material) move word for word into `## License`, with the link
  line directly above the notice, below the existing paragraph.
- Every bullet of `## What's in here` except README 182-184 stays untouched
  under its heading until Task 7: README 155-171, the hooks bullet as Tasks 1
  and 5 left it (baseline 172-181) and 185-186. For one commit the README
  says some of these facts twice. That heading now sits between
  `## Uninstall` and `## Support status`.
- `docs/skills.md`:
  - `## How a skill starts`: the four client columns of the table at README
    386-402, written in the vocabulary: a cell that says "Manual" becomes
    "By name"; "Agent Skill", "Delegation" and Kiro's "Slash or description"
    become "By name or by request". (The README catalog says "By name or
    request", as in Anexo A. Both spellings are intended.) Cells that state
    what was seen or is pending (the `reflect` row, the Antigravity cells)
    carry the state word and a link. Record the mapping in the cell-by-cell
    comparison.
  - Under the same heading, the settings of README 410-414:
    `disable-model-invocation: true` for Claude Code,
    `policy.allow_implicit_invocation: false` in each skill's
    `agents/openai.yaml` for Codex, Kiro's `/name` and matching by
    description, and that `inclusion: manual` belongs to steering files, with
    the two Kiro links of line 414. The `[Antigravity plugins]` link of line
    420 goes with the Antigravity sentence.
  - `## What each skill needs`: the skill and "Runtime requirements" columns
    of the same table.
  - The three grill skills, with the notice about Antigravity's built-in
    `/grill-me` (README 388, the sentence that starts in the middle of 417,
    and its link on 420).
  - Where each client looks for skills (README 188-214); README 216-217 is
    rewritten without the number, keeping "there is no exclusion list".
  - The migration from `CONTEXT.md` to `GLOSSARY.md` (README 404-408).
  - The row of `ub-mode` links "the optional quality-gate tools" to
    `plugins.md#suggested-not-installed`.
  - The `research` cell for Codex reads: delegation to `researcher` Observed
    with a mock API; a run of the skill is Pending, with a link to
    `verification.md#pending-checks`. The Antigravity sentence on
    `disable-model-invocation` carries `Pending` and the same link.
  - `drawio` versus `diagram-design` (README 381-384) is not repeated here:
    its home is the README.
  - Kiro CLI 3.7.1+ stays next to the behavior it dates.
- The table at README 386-402 is split by column, so a line diff will not
  match it: record a cell-by-cell comparison in the report.

- [ ] **Step 1: Write `docs/skills.md`**
- [ ] **Step 2: Replace the top of the README with Anexo A and remove the old sections**
- [ ] **Step 3: Check every catalog row against its skill**

For each of the 15 rows, read `skills/<name>/SKILL.md` (frontmatter and
first section) and `skills/<name>/agents/openai.yaml`, and confirm that the
row says nothing the skill does not do and that "Starts" matches. Record one
line per row in the report.

- [ ] **Step 4: Run the checks**

```bash
diff <(grep -oE '^\| \[[a-z-]+\]\(skills/[a-z-]+/SKILL\.md\)' README.md | sed -E 's/^\| \[([a-z-]+)\].*/\1/' | sort) <(ls skills | sort)
grep -l 'disable-model-invocation: true' skills/*/SKILL.md
grep -nE '^\| \[[a-z-]+\]\(skills/.*\| By name \|$' README.md
grep -n '^| PreCompact snapshot' README.md
grep -nE '^## How a skill starts$|^## What each skill needs$' docs/skills.md
grep -n '#documentation\|#supported-tools\|#guidelines' README.md
```

Expected: the `diff` prints nothing; the five files of the second command
are the five rows of the third (`grill-me`, `grill-with-docs`, `handoff`,
`teach`, `reflect`); the line number of the fourth is below 120; two heading
lines; the last prints nothing. Then the three checks of Global
Constraint 14.

- [ ] **Step 5: Commit**

```bash
git add docs/skills.md docs/plugins.md README.md
git commit -m "Open the README with what it is and what each skill does"
```

### Task 7: CONTRIBUTING.md and the README sections Documentation, Contributing, License

**Files:**
- Create: `CONTRIBUTING.md` (about 85 lines)
- Modify: `README.md` (navigation line; the leftover `## What's in here`;
  `### Running the tests`; baseline 670-692; `## License`)

**Inputs:** `inputs/task-7-line-map.md`, `inputs/extras-readme-153-331.md`,
`inputs/extras-readme-477-633.md`, `inputs/extras-readme-635-702.md`,
`inputs/archive.md` (the fact about `pty` and symbolic links).
Spec: "README" (rows `## Documentation`, `## Contributing`, `## License`),
"Detalhe por página" for `CONTRIBUTING.md`, "Vocabulário".

**Interfaces:**
- Consumes: every page; `AGENTS.md#edit-only-the-canonical-sources`,
  `AGENTS.md#verify-before-you-claim-done`.
- Produces: `CONTRIBUTING.md` with the vocabulary table; README
  `## Documentation`; the navigation link `[Documentation](#documentation)`.

**Decisions:**
- `CONTRIBUTING.md` holds: how to report a problem and send a pull request,
  and where to edit (README 670-692 and the contributor sentences of README
  155-176); the checklist to add a skill, including the three links in
  `.claude/skills/`, `.agents/skills/` and `.kiro/skills/`, the counts fixed
  in the tests and the documentation rows to update; the vocabulary table
  (spec, "Vocabulário": two columns, the word and its meaning; the spec's
  third column is the working list of Task 11 and is not copied; the four
  state words by link to `docs/verification.md#state-words`); how to run the checks, including the
  sentences parked under `### Running the tests`, the dependency on Python's
  `pty` module and on POSIX symbolic links (so Windows support has to be
  stated separately), and the temporary `HOME` on a physical path
  (`pwd -P`); the license of contributions and of adapted material.
- `Claude Code v2.1.277+` (README 155) is not carried into the README or
  `CONTRIBUTING.md`: `AGENTS.md:3` already holds it and `CONTRIBUTING.md`
  links to `AGENTS.md`.
- The README loses `## What's in here` with every bullet still under it
  (including the hooks bullet and the state sentence Task 1 left in it),
  `### Running the tests` and the one-line `## Suggested, not installed`,
  whose pointer becomes a row of `## Documentation`.
- `docs/verification.md` is not edited in this task; the link suggested in
  `inputs/task-7-line-map.md` (block 533-538) is not added.
- `## Documentation` (18 lines) is a table "To ... / Read ..." with one row
  per page: `docs/skills.md`, `docs/guidelines.md`, `docs/subagents.md`,
  `docs/hooks.md`, `hooks/README.md`, `docs/plugins.md` (its row names
  "Suggested, not installed"), `docs/installer.md`, `docs/verification.md`,
  `docs/steering-modes.md` (this row replaces README 185-186),
  `docs/references.md`, `CONTRIBUTING.md`. It sits between `## Support
  status` and `## Contributing`.
- `## Contributing` shrinks to 6 lines: issues, pull requests and the link to
  `CONTRIBUTING.md`.
- `## License` keeps its paragraph and the two blocks Task 6 moved in.
- The navigation line gains `[Documentation](#documentation)` in the position
  Anexo A gives it.

- [ ] **Step 1: Write `CONTRIBUTING.md`**
- [ ] **Step 2: Edit the README**
- [ ] **Step 3: Follow the add-a-skill checklist on a scratch copy**

```bash
tmp=$(mktemp -d) && echo "scratch copy: $tmp" && git archive HEAD | tar -x -C "$tmp" && cp CONTRIBUTING.md README.md "$tmp"/ && cp -R docs "$tmp"/
```

Keep the printed path and write it out in every later command: a shell
variable may not survive to the next command, and `cd ""` succeeds without
moving. In that folder add a skill named `scratch-skill` doing only what the
checklist says, then run
`(cd <path> && python3 -m unittest discover -s tests && python3 scripts/sync_project_configs.py --check)`
and, inside the copy, the `diff` of the catalog against `ls skills`:

```bash
(cd <path> && diff <(grep -oE '^\| \[[a-z-]+\]\(skills/[a-z-]+/SKILL\.md\)' README.md | sed -E 's/^\| \[([a-z-]+)\].*/\1/' | sort) <(ls skills | sort))
```

Expected: both commands pass and the `diff` prints nothing. If not, the
checklist is missing a step: fix the checklist and repeat. Then
`rm -rf <path>` and confirm the folder is gone. Paste the final test summary
into the report.

- [ ] **Step 4: Run the checks**

```bash
grep -nE '^## Edit only the canonical sources$|^## Verify before you claim done$' AGENTS.md
grep -n "^## What.s in here\|^### Running the tests\|^## Suggested\|2\.1\.277" README.md
grep -n '^## ' README.md
wc -l README.md
```

Expected: two heading lines; nothing; the headings in this order: What you
get, Skills, Subagents, Hooks, Install, Update, Uninstall, Support status,
Documentation, Contributing, License; 300 lines or fewer. Then the three
checks of Global Constraint 14.

- [ ] **Step 5: Commit**

```bash
git add CONTRIBUTING.md README.md
git commit -m "Add a contributing guide and a map of the documentation"
```

### Task 8: Source and license table, clearer steering headings

**Files:**
- Modify: `docs/references.md` (new table after baseline line 13; new
  section before baseline line 324)
- Modify: `docs/steering-modes.md` (baseline headings at 20, 59, 138; lines
  7, 9, 52)
- Modify: `docs/subagents.md`, `docs/verification.md` (one link each)

**Inputs:** `inputs/side-edits.md` (steering headings, references table,
"Terms still unconfirmed", other edits). Spec: "Detalhe por página" for both
files.

**Interfaces:**
- Produces: `docs/steering-modes.md#model-and-effort`;
  `docs/references.md#terms-still-unconfirmed`.

**Decisions:**
- `docs/references.md`: a table with one row for each of the 15 skill
  folders (skill, source, license, open doubt) goes right under
  `## Bundled materials`, after line 13 and before
  `### Matt Pocock's skills`, each row linking to the section with the
  detail. The skill name opens the first cell (plain, in backticks or as
  link text). Every cell says only what the file already says; where the file
  gives two notices (`frontend-design`), the cell gives both and the doubt
  column says that the file does not state which one governs the bundled
  copy.
- `## Terms still unconfirmed` goes after line 322, before
  `[Back to README](../README.md)`. It lists the four sentences where terms
  remain unconfirmed or unverified (lines 112-113, 124-126, 294-295,
  295-296). Missing license files and notices stay in the doubt column of
  the table. The original sentences stay where they are.
- `docs/verification.md` gains one line under `## Pending checks` pointing to
  `references.md#terms-still-unconfirmed` for doubts about license terms.
- `docs/steering-modes.md` headings:
  `## Persistent posture: output styles (Claude Code)` becomes
  `## Output styles: instructions for every session (Claude Code)`;
  `## Per-invocation addition: the unattended append` becomes
  `## The unattended append: instructions for one run`;
  `## The two dials: model and effort` becomes `## Model and effort`. The
  body follows: line 7 "persistent posture" becomes "instructions for every
  session", line 9 "per-invocation addition" becomes "instructions for one
  run", and the column header on line 52 becomes "For every session".
- `docs/subagents.md`: the link to `steering-modes.md` written in Task 3
  gains `#model-and-effort`.
- The block of MIT notices (`### MIT notices` up to
  `## Articles and design references`) is not touched.
- `docs/steering-modes.md` and `docs/references.md` each open, right under
  the title, with one sentence saying what the page answers. If the page
  already opens that way, keep its sentence and say so in the report.

- [ ] **Step 1: Add the table and the list to `docs/references.md`**
- [ ] **Step 2: Rename the headings and the three body phrases in `docs/steering-modes.md`; add the two links**
- [ ] **Step 3: Run the checks**

```bash
for h in '## Bundled materials' "### Multica's Karpathy-inspired guidelines" \
  '### Anthropic frontend-design' "### Robert C. Martin's ub-mode" \
  "### Fabio Akita's my-skills" '### Optional installer catalog' '### Manual options'; do
  grep -qxF "$h" docs/references.md || echo "MISSING $h"; done
diff <(git show 4c0e0cb:docs/references.md | sed -n '/^### MIT notices$/,/^## Articles and design references$/p') \
     <(sed -n '/^### MIT notices$/,/^## Articles and design references$/p' docs/references.md)
for s in $(ls skills); do
  n=$(sed -n '/^## Bundled materials$/,/^### Matt Pocock/p' docs/references.md | grep -cE "^\| \[?\`?$s\`?(\]\([^)]*\))? \|")
  [ "$n" = 1 ] || echo "ROWS $s=$n"; done
grep -niE 'posture|dials|per-invocation addition' docs/steering-modes.md
grep -n '^## Terms still unconfirmed$' docs/references.md
grep -n 'references.md#terms-still-unconfirmed' docs/verification.md
grep -n 'steering-modes.md#model-and-effort' docs/subagents.md
```

Expected: the first loop, the `diff`, the second loop and the fourth command
print nothing; the last three print one line each. Then the three checks of Global
Constraint 14.

- [ ] **Step 4: Commit**

```bash
git add docs/references.md docs/steering-modes.md docs/subagents.md docs/verification.md
git commit -m "List source and license per skill and rename steering headings"
```

### Task 9: Archive the old records

**Files:**
- Move: `docs/revisao-antigravity-kiro.md` to `docs/archive/`;
  `docs/superpowers/plans/2026-12-01-antigravity-kiro.md` and
  `docs/superpowers/plans/2026-12-03-multi-harness-steering-plan.md` to
  `docs/archive/plans/`;
  `docs/superpowers/specs/2026-12-01-antigravity-kiro-design.md` to
  `docs/archive/specs/`
- Create: `docs/archive/README.md` (about 15 lines)
- Modify: `CONTRIBUTING.md` (one pointer)

**Inputs:** `inputs/archive.md` (the table of 47 links with the rewritten
target of each). Spec: "Arquivo".

**Decisions:**
- `mkdir -p docs/archive/plans docs/archive/specs` first, then `git mv` file
  by file. The folders `docs/superpowers/plans/` and `specs/` are not moved
  whole: they hold the spec and this plan until Task 12.
- Each archived file gains, as its first line, followed by a blank line:
  `> Archived record, not maintained. It describes the repository as it was
  on its date; links and line numbers may no longer match.` (one physical
  line).
- Rewrite the links exactly as the table says: 38 change, the one to
  `CLAUDE.md` becomes plain text, 8 stay as they are. Nothing else in the
  text changes, including the stale path in inline code on line 187 of the
  2026-12-03 plan.
- `docs/archive/README.md` says in English that these are old records in
  Portuguese, kept as history and not maintained, and lists the files.
- `CONTRIBUTING.md` gains one sentence pointing to `docs/archive/`. No other
  current page may point there.
- Left only in the archive, on purpose: the decision not to package the
  repository as a plugin, the reason for the `agy plugin --help` probe, the
  legacy folder `~/.gemini/antigravity/skills/`, `agy plugin import`, and the
  sibling run reports next to the lines already lifted in Task 1.

- [ ] **Step 0: Confirm the lifted facts are in the English pages**

```bash
for t in 'Debian 13.6' '2.1.330' '0.171.0' 'uchg'; do grep -qF "$t" docs/verification.md || echo "NOT LIFTED $t"; done
grep -qF 'uchg' docs/installer.md || echo 'NOT LIFTED uchg limitation'
grep -q 'verification.md#earlier-runs' docs/installer.md || echo 'NOT LIFTED link to Earlier runs'
grep -qw 'pty' CONTRIBUTING.md || echo 'NOT LIFTED pty'
```

Expected: nothing. Then read `## Pending checks` in `docs/verification.md`
and confirm the two open checks listed in `inputs/archive.md` ("Facts to
lift"): the third-party skill with the same name after the
`.bak-<timestamp>` backup, and whether the CLI asks for interaction on the
first authenticated plugin install. If anything is missing, stop and report;
do not archive.

- [ ] **Step 1: Create the folders, move the four files, add the notice line**
- [ ] **Step 2: Rewrite the links, write `docs/archive/README.md`, add the pointer**
- [ ] **Step 3: Check the links of the archive**

Write a scratch script (outside the repository, deleted afterwards) that
reuses `relative_links` from `tests/test_docs.py` over every `.md` file
under `docs/archive/` and prints each target that does not resolve from the
file's folder or that starts with `/Users/`.

```bash
grep -rn 'archive/' README.md CONTRIBUTING.md AGENTS.md docs/*.md hooks/README.md
git ls-files docs/superpowers
```

Expected: the script prints nothing; the first `grep` prints only the
`CONTRIBUTING.md` line; `git ls-files` prints exactly two files, the spec
and this plan. Then the three checks of
Global Constraint 14.

- [ ] **Step 4: Commit**

```bash
git add -A docs CONTRIBUTING.md
git commit -m "Archive the old Portuguese records"
```

### Task 10: Second rule stage, AGENTS.md and the rest of the test

**Files:**
- Modify: `tests/test_docs.py`
- Modify: `rules/docs-parity.md`, `rules/skill-authoring.md`,
  `rules/setup-installer.md`, `rules/guidelines-budget.md` (line 12)
- Modify: `AGENTS.md` (baseline 1, 3-6, 59-64, 66-68, 81-83, 97, one new
  line), `CONTRIBUTING.md` (one line in the add-a-skill checklist, and one
  sentence with a link saying that `rules/docs-parity.md` holds how the
  documentation is organized)
- Regenerate: the 12 copies in `.claude/rules/`, `.agents/rules/`,
  `.kiro/steering/`

**Inputs:** `inputs/side-edits.md` (sections "AGENTS.md edits" and "Rule and
skill edits", step 10). Spec: "Regras e arquivos que mudam o que os agentes
leem", "Teste".

**Interfaces:**
- Consumes: `relative_links`, `doc_files`, `ROOT` (Task 1); the final README
  and pages.
- Produces: in `tests/test_docs.py`, `ReadmeTests.test_readme_has_at_most_300_lines`,
  `ReadmeTests.test_catalog_lists_exactly_the_skill_folders`,
  `ProtectedHeadingTests.test_protected_headings_exist`.

**Decisions:**
- Use the proposed texts of `inputs/side-edits.md`, with these rulings:
  - `rules/docs-parity.md`: the body proposed there (three items at the top,
    the reworded claims item, "Never write Observed without a client session
    that showed it", two items at the end). Add to the claims item: "A cell
    about a feature the client does not have, or a fact read in a client's
    source, carries a sentence and no state word." The item on evidence says
    "Commit hashes of a run, tested client versions and run logs", because
    `hooks/README.md` keeps the hash of an old command format and the part
    pages keep versions that date a behavior. `globs` gains
    `"CONTRIBUTING.md"` and `"hooks/README.md"`, one per line, double-quoted.
    The `description` line does not change.
  - `rules/skill-authoring.md` and `rules/setup-installer.md`: one item each,
    as proposed. The skill item also names the count in the list of what the
    tests check in `docs/verification.md` ("15 skills"), and the checklist
    in `CONTRIBUTING.md` gains the same line.
  - `rules/guidelines-budget.md:12`: "under 120 lines" becomes "95-110
    lines".
  - `AGENTS.md`: line 1 `hardness` becomes `harness`; the summary names the
    four parts; one line points people to `CONTRIBUTING.md`; the rule
    summaries of 59-64; 66-68 and 81-83 say that the clients document this
    loading, with a link to `docs/verification.md`; the last line of "Known
    client caveats" uses the state words and the link. `AGENTS.md:16` still
    points to `hooks/README.md`. The two protected headings stay.
- The three new tests:

```python
class ReadmeTests(unittest.TestCase):
    def test_readme_has_at_most_300_lines(self):
        lines = (ROOT / "README.md").read_text(encoding="utf-8").splitlines()
        self.assertLessEqual(len(lines), 300)

    def test_catalog_lists_exactly_the_skill_folders(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        linked = set(re.findall(r"\]\(skills/([a-z0-9-]+)/SKILL\.md\)", readme))
        folders = {p.name for p in (ROOT / "skills").iterdir() if p.is_dir()}
        self.assertEqual(linked, folders)


class ProtectedHeadingTests(unittest.TestCase):
    def test_protected_headings_exist(self):
        missing = [f"{rel}: {heading}" for rel, headings in PROTECTED.items()
                   for heading in headings
                   if heading not in (ROOT / rel).read_text(encoding="utf-8").splitlines()]
        self.assertEqual(missing, [])
```

  `PROTECTED` maps each file to its literal heading lines: the seven of
  `docs/references.md`, the two of `AGENTS.md` and the three of
  `hooks/README.md` (Global Constraint 5), plus `## How a skill starts` and
  `## What each skill needs` in `docs/skills.md`, and `## Turn hooks off` and
  `## Register temporary files` in `docs/hooks.md`.

- [ ] **Step 1: Add the three tests and `PROTECTED`; run them**

Run: `python3 -m unittest tests.test_docs -v`
Expected: 5 tests, OK (the earlier tasks already built what they guard). Run
it also with `/usr/bin/python3` (Python 3.9 on macOS): same result.

- [ ] **Step 2: Prove each new test can fail**

One at a time, and undoing each before the next: rename
`## Turn hooks off` in `docs/hooks.md` (expect FAIL naming it); remove one
catalog row from the README (expect FAIL showing the missing folder); append
40 blank lines to the README (expect FAIL on the count, if the README is
within 40 lines of the cap; otherwise append enough). After the three,
`git status --short` shows only `tests/test_docs.py`.

- [ ] **Step 3: Edit the four rules and `AGENTS.md`; regenerate**

Run: `python3 scripts/sync_project_configs.py`
Expected: 12 files rewritten.

- [ ] **Step 4: Run the checks**

```bash
python3 scripts/sync_project_configs.py --check
python3 -m unittest discover -s tests
grep -nE '[0-9]+\.[0-9]+(\.[0-9]+)?' README.md | grep -vE 'Bash 3\.2|`python3` 3\.9'
grep -n 'pending\|Pending' AGENTS.md
grep -nE '^## Edit only the canonical sources$|^## Verify before you claim done$|gonzales-skills-harness' AGENTS.md
grep -cE '^  - "(CONTRIBUTING\.md|hooks/README\.md)"$' .claude/rules/docs-parity.md
grep -n 'rules/docs-parity.md' CONTRIBUTING.md
```

Expected: both commands pass; the third prints nothing; every line of the
fourth has, in its own paragraph, a link to `docs/verification.md`; the
fifth prints the two headings and the title; the sixth prints exactly `2`;
the last prints at least one line. Then `/bin/bash -n setup.sh`. If the
README search prints a line, fix the README and add `README.md` to the
`git add` of Step 5.

- [ ] **Step 5: Commit**

```bash
git add tests/test_docs.py rules AGENTS.md CONTRIBUTING.md .claude/rules .agents/rules .kiro/steering
git commit -m "Teach the rules where each kind of documentation goes"
```

### Task 11: Check the moves, swap the words, verify everything

**Files:**
- Modify: `README.md`, `CONTRIBUTING.md`, `docs/*.md` (not `docs/archive/`),
  `hooks/README.md`, only where a check below finds something
- Modify: `AGENTS.md` (only a link, anchor or table fix that a check prints;
  no word swap)

**Inputs:** `inputs/line-map.json` (every baseline block: file, start, end,
kind, tasks, destinations), `inputs/task-11-line-map.md`,
`inputs/side-edits.md` (section "docs/steering-modes.md text that leaves for
docs/verification.md"), the `extras-*`
files (items "(f)" of the hooks file list the word hits by line),
`inputs/pending-inventory.md`, `inputs/evidence-inventory.md`. Spec:
"Vocabulário" (with "Alcance da troca de palavras"), "Como se prova que nada
se perdeu", Anexo B, Anexo C.

**Decisions:**
- Order matters: the move check runs before the word swap.
- Scratch scripts live outside the repository, in one `mktemp -d` folder,
  and are deleted at the end. Nothing from this task enters `tests/`.
- Word swap, by meaning and not by search and replace, in the files above.
  Replaced: the words in the "Substitui" column of the spec's vocabulary
  table, plus "verified", "supported", "measured" and "Phase N" when they
  state the status of this repository ("verified effect" becomes "effect").
  Kept as they are: protected headings; names of files, scripts and options
  (`guard_canonical_sources`); vendor terms (Kiro's "workspace"); Git
  operations (`git checkout`); the project's name; "this harness"; uses of
  those words that do not state the status of this repository. "tool" keeps
  only the meaning "what the model calls inside a client"; when it means
  another program it becomes "program". Also kept: `### Manual options`
  (protected heading); Kiro's `inclusion: manual`; "manual" and "export" in
  their ordinary sense (a manual check, PNG export); product names such as
  "Antigravity App"; "Agent Skills" as the name of the format; a software
  package.
- A "Phase N" label is deleted, not replaced: "Phase 5 headless acceptance
  at" becomes "Headless acceptance at", "The following Phase 4 checks"
  becomes "The following checks".
- Inside the evidence moved into `docs/verification.md`, only these change:
  the state words, the "Phase" labels and the column header `Observed` of the
  five evidence tables (baseline README 326, 604, 613; `hooks/README.md` 24;
  `docs/steering-modes.md` 162), which becomes `Evidence`. The cells of
  those tables get no state word; "Not measured." becomes "No session has
  been run." Words such as "disposable" and "fixture" inside moved evidence
  stay.
- In `hooks/README.md`, reword baseline 281 ("across supported V3 versions")
  and 408 ("is unsupported"), which state what this repository covers; keep
  line 11 ("supported shell commands").

- [ ] **Step 1: Check the pure moves**

A scratch script reads `inputs/line-map.json`. For every block of kind
`move`: take the baseline lines (`git show 4c0e0cb:<file>`), join them,
split into sentences, and look for each sentence in the joined text of
`README.md`, `CONTRIBUTING.md`, `docs/*.md` and `hooks/README.md`. Before
comparing, on both sides, collapse whitespace and replace every `](target)`
with `]`, so that a link whose target changed still matches. Print every
sentence not found. For each miss, either restore the sentence or record in the
report where its facts are now. For every block of kind `rewrite`,
`summarize` or `drop`, read the baseline block and the destination and
confirm each fact, one ledger line per block.

The map includes the nine ranges of `docs/steering-modes.md`; their quotes
and the texts left in place are in `inputs/side-edits.md`. Expected miss: the
sentence of `hooks/README.md` 52-53, where Task 1 replaced "the limitations
below" with a link to `../hooks/README.md#known-limitations`.

- [ ] **Step 2: Swap the words**

- [ ] **Step 3: Search for what is left**

```bash
grep -nwiE 'harness|app|apps|layer|layers|user scope|user-scope|user-level|global|workspace|checkout|export|exported|manual|agent skill|slash or description|delegation|coding rules|project rules|catalog packages?|canonical|projection|projections|projected|owned|ownership|foreign|fixture|fixtures|disposable|verified|supported|unsupported|measured|unmeasured|tool|tools' \
  README.md CONTRIBUTING.md docs/*.md hooks/README.md
grep -nE 'Phase [0-9]' README.md CONTRIBUTING.md docs/*.md hooks/README.md
```

Expected: every hit of the first command falls under a kept category above,
or is a word that stays inside moved evidence (disposable, fixture,
checkout, export and the like). A hit of verified, supported, unsupported,
measured or unmeasured that states the status of this repository is never
excused by sitting in moved evidence. List the hits by category in the
report. The second prints nothing.

- [ ] **Step 4: Check evidence, pending checks and directions**

```bash
for h in 71eea18 e2ee96a 3ba15c3 714c859 323bed8 963c788 46a52f0 b6adab6 469a03f 81a4646; do
  grep -q "$h" docs/verification.md || echo "MISSING $h"; done
for v in 2.1.334 0.173.0 2.37.0 1.5.13 1.5.23 2.36.0 1.4.121; do
  grep -qF "$v" docs/verification.md || echo "MISSING $v"; done
grep -nE '71eea18|e2ee96a|3ba15c3|714c859|323bed8|963c788|46a52f0|b6adab6|469a03f|81a4646|9923c3e' \
  README.md CONTRIBUTING.md hooks/README.md docs/skills.md docs/guidelines.md docs/subagents.md \
  docs/hooks.md docs/plugins.md docs/installer.md docs/steering-modes.md
python3 - README.md CONTRIBUTING.md AGENTS.md hooks/README.md docs/skills.md docs/guidelines.md \
  docs/subagents.md docs/hooks.md docs/plugins.md docs/installer.md docs/steering-modes.md docs/references.md <<'EOF'
import re, sys
words = ("pending|unverified|unconfirmed|unmeasured|not measured|not exercised|not been observed|"
         "not repeated|not checked|still need|tested only|stand-in|reserved for|stopped at sign-in|"
         "documentation only")
pat = re.compile("|".join(r"[\s-]+".join(map(re.escape, re.split(r"[ -]", w))) for w in words.split("|")), re.I)
for name in sys.argv[1:]:
    text = open(name, encoding="utf-8").read()
    for m in pat.finditer(text):
        print(f"{name}:{text.count(chr(10), 0, m.start()) + 1}: {' '.join(m.group(0).split())}")
EOF
grep -nwiE 'above|below' README.md CONTRIBUTING.md docs/*.md hooks/README.md
```

Expected: the two loops and the third command print nothing. For the fourth:
every hit has, in its own paragraph or table, a link to
`docs/verification.md` (in the README a link to `#support-status` is
enough; the table of `## Support status` is covered by the link in the
legend paragraph right below it, so do not add a link to the table); doubts about license terms are exempt and stay in
`docs/references.md`; "Not checked." in `docs/subagents.md` is exempt. For
the fifth: every hit refers to something in the same file, or is a position
in the file system.

- [ ] **Step 5: Check anchors and table shapes**

Scratch scripts over `README.md`, `CONTRIBUTING.md`, `AGENTS.md`,
`docs/*.md` and `hooks/README.md`:
- Anchors: for each link with a fragment (to the same file or another), the
  target file has a heading whose GitHub anchor equals the fragment
  (lowercase; drop everything except letters, digits, spaces, hyphens and
  underscores; spaces become hyphens). Print the links that do not match.
- Tables: outside fenced code, every row of a table has the same number of
  unescaped `|` as its header row. Print the rows that differ.
- Headings: print any heading text that occurs twice in one file.

Expected: all three print nothing. Fix what they print.

- [ ] **Step 6: Match every status sentence to the evidence page**

List each sentence outside `docs/verification.md` that uses a state word or
describes what was seen (the third paragraph of the README, `## Support
status`, the status sentences of `## Skills`, `## Subagents`, `## Hooks`,
and the state-and-link sentences of the part pages). For each, name the row
or sentence of `docs/verification.md` that supports it. A sentence with no
support is rewritten to what the page supports. Put the table in the report.

- [ ] **Step 7: Audit the README against Anexo B**

For each of the 11 questions and 14 tasks of the spec's Anexo B, give the
README line range that answers it, or the single link that does. Expected:
at least 9 of the 11 questions are answered completely in the README; at
least 11 of the 14 tasks are solved inside the README and the others with
one click. Also: `wc -l README.md` is 300 or fewer, and the last row of the
hooks table is above line 120.

- [ ] **Step 8: Run the final commands**

```bash
python3 -m unittest discover -s tests
python3 scripts/sync_project_configs.py --check
/bin/bash -n setup.sh
tmp=$(mktemp -d) && home=$(cd "$tmp" && pwd -P)
env -i HOME="$home" PATH="$PATH" ./setup.sh --all --dry-run </dev/null; echo "exit $?"
find "$home" -mindepth 1 | head
rm -rf "$tmp"
git status --short
```

Expected: the first three pass; the dry run exits 0; `find` prints nothing;
`git status` shows only the files this task edited.

- [ ] **Step 9: Commit**

Add `AGENTS.md` to the `git add` if a check made you edit it.

```bash
git add README.md CONTRIBUTING.md docs hooks/README.md
git commit -m "Use one vocabulary across the documentation"
```

### Task 12: Archive the spec and this plan

**Files:**
- Move: `docs/superpowers/specs/2026-12-07-docs-front-door-design.md` to
  `docs/archive/specs/`; `docs/superpowers/plans/2026-12-08-docs-front-door.md`
  to `docs/archive/plans/`
- Modify: `docs/archive/README.md`

**Decisions:**
- `git mv` both files. Each gains, as its first line, followed by a blank
  line, this one physical line: `> Archived record, not maintained. It
  describes the repository as it was on its date; links and line numbers may
  no longer match.` Nothing else in them changes.
- `docs/archive/README.md` lists both, says that this plan is written in
  English, and adjusts the sentence that calls the records Portuguese.
- The spec and this plan contain link-shaped strings. All of them sit inside
  fenced code or single-line inline code, or are anchor-only, so the link
  check below skips them.

- [ ] **Step 1: Move the two files, add the notice line, list them**

After the two `git mv` commands, remove the emptied folders:
`rmdir docs/superpowers/plans docs/superpowers/specs docs/superpowers`. If
`rmdir` refuses, list what is left in the report and do not delete it.

- [ ] **Step 2: Run the checks**

```bash
git ls-files docs | grep superpowers
ls docs/superpowers 2>/dev/null
python3 -m unittest discover -s tests
python3 scripts/sync_project_configs.py --check
/bin/bash -n setup.sh
tmp=$(mktemp -d) && home=$(cd "$tmp" && pwd -P)
env -i HOME="$home" PATH="$PATH" ./setup.sh --all --dry-run </dev/null; echo "exit $?"
find "$home" -mindepth 1 | head
rm -rf "$tmp"
```

Run the last four lines in one shell invocation. Expected: the first two
commands print nothing; the three commands pass; the dry run prints
`exit 0` and `find` prints nothing.

Archive link check: a scratch script outside the repository (deleted
afterwards) imports `relative_links` from `tests/test_docs.py`, runs it over
every `.md` file under `docs/archive/` and prints each target that does not
resolve from the file's folder or that starts with `/Users/`. Expected:
nothing.

- [ ] **Step 3: Commit**

```bash
git add -A docs
git commit -m "Archive the design and plan of the documentation front door"
```
