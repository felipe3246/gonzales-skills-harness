# Skills

This page explains how skills start in each client, where clients find them,
what each skill needs, and what each skill runs, fetches, sends and writes.

## How a skill starts

| Skill | Claude Code | Codex | Kiro | Antigravity |
|---|---|---|---|---|
| [grill-me](../skills/grill-me/SKILL.md) | By name | By name | By name or by request | Shares `/grill-me` with a built-in command |
| [grill-with-docs](../skills/grill-with-docs/SKILL.md) | By name | By name | By name or by request | By name with `/name` |
| [grilling](../skills/grilling/SKILL.md) | By name or by request | By name or by request | By name or by request | By name or by request |
| [domain-modeling](../skills/domain-modeling/SKILL.md) | By name or by request | By name or by request | By name or by request | By name or by request |
| [handoff](../skills/handoff/SKILL.md) | By name | By name | By name or by request | By name with `/name` |
| [teach](../skills/teach/SKILL.md) | By name | By name | By name or by request | By name with `/name` |
| [reflect](../skills/reflect/SKILL.md) | By name with `/reflect`. | By name with `$reflect`. | By name or by request | Request `reflect` by name |
| [codebase-design](../skills/codebase-design/SKILL.md) | By name or by request | By name or by request | By name or by request | By name or by request |
| [research](../skills/research/SKILL.md) | By name or by request | By name or by request. | By name or by request | By name or by request |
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

Antigravity documents `disable-model-invocation` for plugin skills.
[Antigravity plugins](https://antigravity.google/docs/build-plugins/)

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
| [drawio](../skills/drawio/SKILL.md) | Produces native `.drawio` files. PNG/SVG/PDF export, Mermaid conversion and ELK layout need the draw.io Desktop CLI. The browser link needs Node.js. The bundled validator needs Python 3 and can use `xmllint`. [URL output](../skills/drawio/references/general-diagrams.md#url-output) |
| [skill-creator](../skills/skill-creator/SKILL.md) | Parallel evals need subagents. Running the packager module needs Python, PyYAML and a writable destination directory, while the skill's Package and Present step runs only when the `present_files` tool is available. Description optimization requires `claude -p`. The review viewer and description optimization require Python 3.10 or newer. |
| [frontend-design](../skills/frontend-design/SKILL.md) | Design guidance included in basic setup |
| [verification-planning](../skills/verification-planning/SKILL.md) | Uses `ub-mode` for implementation and delegates research when evidence is missing |
| [ub-mode](../skills/ub-mode/SKILL.md) | Uses project checks or the [optional quality-gate programs](plugins.md#suggested-not-installed) |

## What each skill runs, fetches, sends and writes

This table comes from reading the bundled files. It describes what they ask
the agent or you to do and what their scripts and pages do when run. The
model can act beyond these instructions. Your client's permission settings,
and its sandbox where it has one, apply to those actions.

The Agent Skills specification says clients load every skill's name and
description when a session starts. They load the `SKILL.md` body when the
skill starts and its other files when the agent reads them.
[Progressive disclosure](https://agentskills.io/specification#progressive-disclosure)

Your client sends the loaded text to its model provider with the conversation.
The Sends column covers other transfers. Runs also lists the skills and
subagents a skill starts in your client. None means the files specify no action
for that column.

| Skill | Runs | Fetches | Sends | Writes |
|---|---|---|---|---|
| [grill-me](../skills/grill-me/SKILL.md) | Calls `grilling`. That skill may dispatch a subagent to look up a fact. [Entry point](../skills/grill-me/SKILL.md) · [Interview](../skills/grilling/SKILL.md) | None | None | None |
| [grill-with-docs](../skills/grill-with-docs/SKILL.md) | Calls `grilling` and `domain-modeling`. That interview may dispatch a subagent to look up a fact. [Entry point](../skills/grill-with-docs/SKILL.md) · [Interview](../skills/grilling/SKILL.md) | None | None | Creates or updates the project's `GLOSSARY.md`, or a context's, as terms are settled. Later sessions read its terms. Offers decision records for real trade-offs that are hard to reverse and surprising without context. They go in `docs/adr/` or a context's `docs/adr/`. [Domain modeling](../skills/domain-modeling/SKILL.md) · [Decision record format](../skills/domain-modeling/ADR-FORMAT.md) |
| [grilling](../skills/grilling/SKILL.md) | Dispatches a subagent when an interview question needs a fact from the environment. [Interview](../skills/grilling/SKILL.md) | None | None | None |
| [domain-modeling](../skills/domain-modeling/SKILL.md) | None | None | None | Creates or updates the project's `GLOSSARY.md`, or a context's, as terms are settled. Later sessions read its terms. Offers decision records for real trade-offs that are hard to reverse and surprising without context. They go in `docs/adr/` or a context's `docs/adr/`. [Domain modeling](../skills/domain-modeling/SKILL.md) · [Decision record format](../skills/domain-modeling/ADR-FORMAT.md) |
| [handoff](../skills/handoff/SKILL.md) | None | None | None | Saves a conversation summary in the operating system's temporary directory for a later agent to read. The skill tells the agent to redact sensitive information such as API keys, passwords and personal data. [Handoff](../skills/handoff/SKILL.md) |
| [teach](../skills/teach/SKILL.md) | Opens the generated HTML lesson with a command if possible. Interactive lessons can run quizzes or tasks in the browser. [Lessons](../skills/teach/SKILL.md#lessons) · [Interactive practice](../skills/teach/SKILL.md#skills) | Looks up sources for the learning topic, mainly while `RESOURCES.md` is sparse. Prefers primary sources and experts. Looks up communities for questions that need real-world practice. Stops proposing them if the user opts out. Lessons link to sources the user can open. [Source focus](../skills/teach/SKILL.md#philosophy) · [Knowledge](../skills/teach/SKILL.md#knowledge) · [Communities](../skills/teach/SKILL.md#acquiring-wisdom) · [Resources format](../skills/teach/RESOURCES-FORMAT.md) | Web searches can send terms from the learning topic and mission to the search service used. [Source selection](../skills/teach/SKILL.md#philosophy) · [Search for gaps](../skills/teach/RESOURCES-FORMAT.md#rules) · [Mission format](../skills/teach/MISSION-FORMAT.md) | Saves `MISSION.md`, `RESOURCES.md`, `NOTES.md`, learning records, HTML lessons and references, and reusable `assets/` in the working directory. Keeps a `GLOSSARY.md` for learned terms. Mission changes need confirmation. Later sessions read these files. [Workspace](../skills/teach/SKILL.md#teaching-workspace) · [Mission](../skills/teach/SKILL.md#the-mission) · [Glossary](../skills/teach/GLOSSARY-FORMAT.md) |
| [reflect](../skills/reflect/SKILL.md) | Runs the project's own checks after approved edits. [Review and approval](../skills/reflect/SKILL.md#5-propose-then-wait) | Consults external documentation when a proposal depends on a third-party behavior or uncertain client support. [Gather evidence](../skills/reflect/SKILL.md#1-gather-evidence) · [Choose the form](../skills/reflect/SKILL.md#3-choose-the-form-seven-choices-plus-no-change) | None | Proposes project or profile changes to `AGENTS.md` or `CLAUDE.md`, file-scoped guidance, skills, subagents, hooks, permissions or output styles. Applies approved changes. The client loads them in later sessions. Approved hooks run commands on matching events. [Forms](../skills/reflect/SKILL.md#3-choose-the-form-seven-choices-plus-no-change) · [Approval](../skills/reflect/SKILL.md#5-propose-then-wait) |
| [codebase-design](../skills/codebase-design/SKILL.md) | Starts at least three subagents when the user wants alternative interfaces. Their briefs include project paths, coupling details, and glossary terms. [Design It Twice](../skills/codebase-design/DESIGN-IT-TWICE.md) | None | None | In a module deepening, changes project code by merging modules or adding ports and adapters, for example. Deletes the old modules' unit tests once tests at the new interface exist. [Dependency categories](../skills/codebase-design/DEEPENING.md#dependency-categories) · [Testing strategy](../skills/codebase-design/DEEPENING.md#testing-strategy-replace-dont-layer) |
| [research](../skills/research/SKILL.md) | Briefs the collection's `researcher` or a fallback background agent with the question, scope, and starting sources. [Research workflow](../skills/research/SKILL.md) · [Researcher](../agents/researcher.md) | Looks up primary sources such as official docs, source code, specs, or first-party APIs. The topic determines the hosts. [Research workflow](../skills/research/SKILL.md) · [Researcher](../agents/researcher.md) | Web searches can send terms from the research question to the search service used. [Research workflow](../skills/research/SKILL.md) · [Researcher](../agents/researcher.md) | Saves one cited Markdown report where the project keeps research notes. If there is no convention, the agent picks a path in the project and says where. The fallback agent saves it when used. [Research workflow](../skills/research/SKILL.md) |
| [diagram-design](../skills/diagram-design/SKILL.md) | Runs Python import and validation scripts. Uses a browser for motion checks, brand font checks, Cyrillic label widths, site onboarding or requested PNG export. [Workflow](../skills/diagram-design/SKILL.md) · [Details](#diagram-design-details) | Pages and SVGs can load Google Fonts. Site onboarding opens selected web pages. The PNG setup commands download Playwright and Chromium if the user runs them. [Template](../skills/diagram-design/assets/template.html) · [Onboarding](../skills/diagram-design/references/onboarding.md) · [Export](../skills/diagram-design/references/export.md) | Google Fonts stylesheet requests name font families and weights, which can come from the user's brand. Font downloads can reveal which scripts the labels use, such as Cyrillic. For Korean and Traditional Chinese they can also reveal which character groups the labels use. [Font selection](../skills/diagram-design/references/onboarding.md#exact-font-gate-for-brand-matched-output) · [Template](../skills/diagram-design/assets/template.html) · [Korean labels](../skills/diagram-design/references/style-guide.md#korean-labels) · [Chinese labels](../skills/diagram-design/references/style-guide.md#traditional-chinese-labels) · [Cyrillic labels](../skills/diagram-design/references/style-guide.md#cyrillic-labels) | Writes diagrams and exports. Can rewrite its skill folder's style guide, in your profile for a setup install. Later runs in any project using that copy read it when there is no valid marker. Keeps home-folder style profiles and an optional project marker for later runs. [Output](../skills/diagram-design/SKILL.md#12-output) · [Style profiles](../skills/diagram-design/references/profiles.md) · [Working copy](../skills/diagram-design/references/profiles.md#paths-and-terms) · [Details](#diagram-design-details) |
| [drawio](../skills/drawio/SKILL.md) | Runs the local validator, draw.io Desktop for conversion, layout or export, and Node for a requested browser link. Opens the result. [Workflow](../skills/drawio/SKILL.md) · [URL output](../skills/drawio/references/general-diagrams.md#url-output) · [Details](#drawio-details) | Can consult a Mermaid reference at `raw.githubusercontent.com`. Opening a requested browser link loads the editor at `app.diagrams.net`. [Mermaid and URL output](../skills/drawio/references/general-diagrams.md) | The link carries the entire diagram in its `#create` fragment, which stays in the browser on the initial page request. The request sends editor options in its query string. The skill prints the link so the user can share it. [URL builder](../skills/drawio/references/general-diagrams.md#url-output) | Writes the `.drawio`, requested exports and any Mermaid intermediate in the working directory. Writes validator logs and the Windows/WSL `.url` shortcut in the temporary folder. The shortcut keeps the whole link after opening. [Workflow](../skills/drawio/SKILL.md) · [Validator](../skills/drawio/scripts/validate-drawio.sh) · [URL output](../skills/drawio/references/general-diagrams.md#url-output) |
| [skill-creator](../skills/skill-creator/SKILL.md) | Runs evaluations, grading, and Python helpers. The review server opens a browser and can terminate other processes using its port. Optional optimization runs `claude -p`. [Evaluation workflow](../skills/skill-creator/references/evaluation-workflow.md) · [Review server](../skills/skill-creator/eval-viewer/generate_review.py) · [Details](#skill-creator-details) | Review pages and reports load fonts through `fonts.googleapis.com` and `fonts.gstatic.com`. The output viewer loads SheetJS from `cdn.sheetjs.com`. The agent can use MCP tools to look up docs and similar skills. [Viewer](../skills/skill-creator/eval-viewer/viewer.html) · [Query review](../skills/skill-creator/assets/eval_review.html) · [Optimization report](../skills/skill-creator/scripts/generate_report.py) · [Research](../skills/skill-creator/SKILL.md#interview-and-research) | Separate `claude -p` calls send test queries and skill descriptions to Claude Code's model provider, whichever client you use. Description rewrites send the full `SKILL.md`, failures and prior attempts. [Trigger evaluation](../skills/skill-creator/scripts/run_eval.py) · [Rewrite prompt](../skills/skill-creator/scripts/improve_description.py) · [Details](#skill-creator-details) | Writes skill files, eval workspaces, HTML reports, downloads and a `.skill` archive. Optimization writes command files that Claude Code can load. With a profile copy they usually go in `~/.claude/commands/`. From the clone, they go in the clone's `.claude/commands/`. [Writing and packaging](../skills/skill-creator/SKILL.md) · [Trigger evaluation](../skills/skill-creator/scripts/run_eval.py) · [Details](#skill-creator-details) |
| [frontend-design](../skills/frontend-design/SKILL.md) | Takes screenshots for design review when the environment supports it. [Review](../skills/frontend-design/SKILL.md#restraint-and-self-critique) | None | None | Writes UI code for the requested design. Can capture screenshots. If there is a place for notes, records what it tried for later passes to read. The skill names no location for the notes. [Build and review](../skills/frontend-design/SKILL.md) · [Notes](../skills/frontend-design/SKILL.md#restraint-and-self-critique) |
| [verification-planning](../skills/verification-planning/SKILL.md) | Uses project checks, delegates research if the path to evidence is unclear, and hands the checks to a `verifier` when available. Implementation follows `ub-mode`. [Verification workflow](../skills/verification-planning/SKILL.md) | Delegated research can consult official or project-specific sources. [Research step](../skills/verification-planning/SKILL.md#4-research-when-the-path-is-unknown) · [Research workflow](../skills/research/SKILL.md) | Web searches in delegated research can send terms from the research question to the search service used. [Research step](../skills/verification-planning/SKILL.md#4-research-when-the-path-is-unknown) · [Research workflow](../skills/research/SKILL.md) · [Researcher](../agents/researcher.md) | Can add support for checks before implementation. Removes temporary support after use. Asks before adding dependencies, lasting diagnostics or structural changes solely for evidence. Delegated `research` can save a report in the project. [Check support](../skills/verification-planning/SKILL.md#5-make-the-path-runnable) · [Setup](../skills/verification-planning/SKILL.md#3-create-a-verification-affordance-when-needed) · [Research workflow](../skills/research/SKILL.md) |
| [ub-mode](../skills/ub-mode/SKILL.md) | Runs project tests and checks. Uses `crapper`, `dryer`, `mutator` or `jscpd` when available. Default `crapper` and `mutator` runs execute the project's tests. May invoke related skills. Uses Git to commit only on explicit request, and to push only with explicit authorization covering the push. [Coding workflow](../skills/ub-mode/SKILL.md) · [Quality gates](../skills/ub-mode/references/quality-gates.md) · [Commit and push](../skills/ub-mode/SKILL.md#commit-and-push) · [Gate tool installation](plugins.md#install-the-gate-tools) | Default `crapper` and `mutator` runs can install `coverage` and, when the project selects it, `pytest` from PyPI into the interpreter the coverage runner selects. It looks for `.venv/bin/python`, then `venv/bin/python`. Without either, it uses the `python3` on `PATH`. When verification is unclear, `verification-planning` can delegate research. Delegated research can consult official or project-specific sources. [Related skills](../skills/ub-mode/SKILL.md#how-this-fits-other-skills) · [Research step](../skills/verification-planning/SKILL.md#4-research-when-the-path-is-unknown) · [Gate tool installation](plugins.md#install-the-gate-tools) | Pushes to the configured Git remote only with explicit authorization covering the push, including explicit permission for the default branch. Web searches in delegated research can send terms from the research question to the search service used. [Commit and push](../skills/ub-mode/SKILL.md#commit-and-push) · [Related skills](../skills/ub-mode/SKILL.md#how-this-fits-other-skills) · [Research workflow](../skills/research/SKILL.md) · [Researcher](../agents/researcher.md) | Edits project code and tests. Default `crapper`, `dryer` and `mutator` runs write under `.metrics/`, and `crapper` and `mutator` also under `target/`, in the project. Creates or updates the project's `GLOSSARY.md`, or a context's, as terms are settled. Later sessions read its terms. Cleans up scratch. Commits locally only on explicit request. Delegated `research` can save a report in the project. [Coding workflow](../skills/ub-mode/SKILL.md) · [Commit and push](../skills/ub-mode/SKILL.md#commit-and-push) · [Domain modeling](../skills/domain-modeling/SKILL.md) · [Research workflow](../skills/research/SKILL.md) · [Gate tool installation](plugins.md#install-the-gate-tools) |

### Diagram design details

- Before delivery, runs `python3 scripts/self_check.py`. On import, runs
  `drawio_extract.py`, `mermaid_extract.py` or `excalidraw_extract.py` with
  Python. Each prints a digest or writes it to a supplied `--out` path.
  [Checklist](../skills/diagram-design/references/pre-output-checklist.md) ·
  [Draw.io extractor](../skills/diagram-design/scripts/drawio_extract.py) ·
  [Mermaid extractor](../skills/diagram-design/scripts/mermaid_extract.py) ·
  [Excalidraw extractor](../skills/diagram-design/scripts/excalidraw_extract.py)
- Writes the diagram as an HTML file. The files name no folder for it.
  Multiple imported pages or large diagrams can produce several HTML files.
  A requested PNG, SVG or block registry JSON goes next to the source or
  to a supplied path. PNG export writes a temporary Python helper and runs
  it with Playwright and Chromium. SVG export uses local text processing.
  On macOS and Linux, the PNG dependency check shown creates or empties a
  file named `NUL` in the current directory each time it runs.
  On request, diagnostics check Python, Playwright and Chromium. If PNG
  dependencies are missing, the user gets `pip install playwright` and
  `playwright install chromium` instructions.
  Those tools choose the download hosts and write to the Python environment
  and browser cache.
  [Output](../skills/diagram-design/references/output-spec.md) ·
  [Multiple pages](../skills/diagram-design/references/import-drawio.md#multi-page-files) ·
  [Multiple blocks](../skills/diagram-design/references/import-mermaid.md#multi-block-files) ·
  [Image exports](../skills/diagram-design/references/export.md) ·
  [Detection](../skills/diagram-design/references/export.md#detection) ·
  [Registry](../skills/diagram-design/references/export-registry.md) ·
  [Diagnostics](../skills/diagram-design/references/doctor.md)
- A browser opening the HTML or gallery requests the stylesheet from
  `fonts.googleapis.com` and can load the font files that stylesheet lists.
  The SVG export adds a stylesheet import. The gallery opens local examples
  in an iframe. Its icon page links to Tabler Icons and Simple Icons credits.
  Motion-enabled diagrams can run inline playback code. The motion checklist
  calls for browser verification. The pre-output checklist asks to confirm
  brand fonts with `getComputedStyle` for each brand-matched diagram. The
  style guide asks to measure Cyrillic sans names in the browser.
  [Template](../skills/diagram-design/assets/template.html) ·
  [SVG export](../skills/diagram-design/references/export.md#svg-export-procedure) ·
  [Gallery](../skills/diagram-design/assets/index.html) ·
  [Icon credits](../skills/diagram-design/assets/icons.html) ·
  [Motion](../skills/diagram-design/references/animation.md) ·
  [Checklist](../skills/diagram-design/references/pre-output-checklist.md) ·
  [Cyrillic labels](../skills/diagram-design/references/style-guide.md#cyrillic-labels)
- URL onboarding uses `agent-browser` or a plain fetch for the supplied site
  and related pages. The browser can request the site's resources. The example
  command saves `out.html` and `out.png` in the current directory. The page
  and screenshot stay there. Onboarding previews the style-guide changes for
  approval and asks the user to open the gallery afterwards.
  [Onboarding](../skills/diagram-design/references/onboarding.md) ·
  [Fetch step](../skills/diagram-design/references/onboarding.md#step-1--fetch-the-page) ·
  [Onboarding approval](../skills/diagram-design/references/onboarding.md#step-4--preview-the-diff) ·
  [PNG export](../skills/diagram-design/references/export.md#png-export-procedure)
- Before onboarding overwrites a pristine guide, it saves a copy as
  `default.md` in `~/.diagram-design/profiles/` if one is missing. The
  first `save`, `load`, `switch` or `reset` and a project marker naming
  `default` can also create it. The snapshot uses Bash `mkdir` for the
  directory and has no separate approval step. Onboarding offers to save the
  finished guide as a named style profile. `save` writes it to that directory,
  outside the skills folders, and `update` refreshes it. Overwriting a saved
  style profile with `save` and deleting one require confirmation.
  [Default snapshot](../skills/diagram-design/references/profiles.md#built-in-default) ·
  [Onboarding apply](../skills/diagram-design/references/onboarding.md#step-5--apply) ·
  [Save after onboarding](../skills/diagram-design/references/onboarding.md#multiple-clients-save-a-profile) ·
  [Style profile procedures](../skills/diagram-design/references/profiles.md#verb-procedures)
- Onboarding writes `references/style-guide.md` inside the skill folder
  after approval. Without a controlling marker, `load`, `switch` and
  `reset` also replace the guide. `save` adds a header when it saves the
  markerless working copy. `update` refreshes that header when it names
  the updated style profile. The working copy is in your profile for a
  setup install or in `skills/diagram-design/` when run from the clone.
  Later runs in any project using that copy read it without a valid marker
  and skip the first-diagram style question once the guide is customized.
  When the optional `.diagram-design` project marker names a valid style
  profile, each generation reads it directly for that project and leaves
  the working copy intact. Writing or replacing the marker requires
  explicit consent.
  [Working copy](../skills/diagram-design/references/profiles.md#paths-and-terms) ·
  [Style profile procedures](../skills/diagram-design/references/profiles.md#verb-procedures) ·
  [Install paths](../README.md#what-a-run-changes-in-your-profile) ·
  [Project links](#where-clients-look-for-skills) ·
  [Approval and marker consent](../skills/diagram-design/references/onboarding.md#the-flow-all-methods) ·
  [Resolution](../skills/diagram-design/references/profiles.md#2-resolve-without-a-valid-marker) ·
  [Project marker](../skills/diagram-design/references/profiles.md#1-inspect-the-project-marker)
- Re-running `./setup.sh` replaces a changed managed skill copy in full.
  A custom guide kept only in that working copy is lost. Saved style
  profiles survive the update.
  [Installer behavior](installer.md#what-happens-to-existing-files) ·
  [Saved style profiles](../skills/diagram-design/references/profiles.md#failure-and-recovery-cases)

### Draw.io details

- The validator runs Bash, Python 3, `grep` and `xmllint` if installed. It uses
  `sed` to format error output. It creates a private directory with `mktemp`
  under `$TMPDIR` or `/tmp` for validator logs and removes it with `rm` on
  exit. The shape lists and XML schema come from the bundle.
  [Validator](../skills/drawio/scripts/validate-drawio.sh)
- For Mermaid conversion, writes a `.mmd`, runs the Desktop CLI and removes
  the intermediate. The CLI can also update a non-AWS diagram's layout in
  place. Requested PNG, SVG and PDF exports embed the diagram XML and
  accompany the local `.drawio` source. The skill opens the result with
  `open`, `xdg-open` or Windows `start`, using `cmd.exe` and `wslpath` in WSL.
  For a URL result, Node compresses the XML into the link. The Windows/WSL
  flow saves the full link in a `.url` shortcut in the temporary folder to
  open it. That file stays after opening.
  [Workflow and open commands](../skills/drawio/SKILL.md) ·
  [Mermaid and layout](../skills/drawio/references/general-diagrams.md) ·
  [URL output](../skills/drawio/references/general-diagrams.md#url-output)

### Skill creator details

- For each case, it starts two subagents with the test prompt and input
  paths. The with-skill task follows the skill under test. An old-version
  baseline follows its snapshot. Those skills can run programs, use the
  network and write files during evaluation.
  It can write and run checks for assertions. It runs `aggregate_benchmark.py` and
  starts `generate_review.py` in the background with `nohup`. The workflow
  tells the agent to stop the server when review ends. Graders can check
  claims against outside sources. Searches for research or grading can carry
  terms from the task or its outputs. Blind comparison and analysis use
  subagents when requested and write JSON results.
  The viewer's background command sends its output to `/dev/null`, so
  an older Python version makes it exit without showing the error.
  [Evaluation workflow](../skills/skill-creator/references/evaluation-workflow.md) ·
  [Viewer launch](../skills/skill-creator/references/evaluation-workflow.md#step-4-grade-aggregate-and-launch-the-viewer) ·
  [Research](../skills/skill-creator/SKILL.md#interview-and-research) ·
  [Grader](../skills/skill-creator/agents/grader.md) ·
  [Blind comparison](../skills/skill-creator/agents/comparator.md) ·
  [Analysis](../skills/skill-creator/agents/analyzer.md)
- The output viewer serves prompts, outputs, grades, prior feedback and
  benchmarks on `127.0.0.1` and opens `localhost` in the browser. Before
  binding, it sends `SIGTERM` to every process `lsof` lists for port 3117
  or the port given with `--port`. The port match alone selects the processes.
  This includes programs connected to that port, such as a browser.
  The browser posts feedback while the user types and on submission. The
  server saves `feedback.json` in the iteration folder it serves.
  The server can outlive the review if the stop command loses the process ID.
  While it runs, any local program can read outputs and replace
  `feedback.json`, which the agent reads as your review.
  The server answers only requests addressed to `localhost`, `127.0.0.1`
  or `[::1]`. It saves JSON feedback only from the page it served or from
  requests without an `Origin` header. The tests send HTTP requests directly.
  When a proxy serves the page at an address that differs from the `Host`
  it sends to the server (another name or port, or HTTPS), the page still
  shows "Saved" and the completion message for feedback the server refuses
  to write to `feedback.json`.
  The server sends no header to prevent embedding, so a click in a review
  page embedded by another page may submit a review.
  The viewer discovers run folders containing `outputs/` across flat, numbered
  `run-N/` and legacy `runs/eval-*/` layouts. For each run, it searches upward
  for the nearest `eval_metadata.json` from the run folder through its
  enclosing configuration folder up to the `eval-*` folder boundary (or the
  workspace root when no `eval-*` ancestor exists), without reading past that
  boundary. It loads optional `grading.json` without requiring runs to be
  graded, orders `with_skill` runs before baseline runs, escapes less-than
  signs in the embedded JSON so evaluation output stays inside the script
  element, and loads prior `feedback.json` and outputs from
  `--previous-workspace` by matching relative run IDs.
  In the static-file flow (`--static`), the viewer writes standalone HTML at
  the supplied path without starting a server or opening a browser, and
  submitting feedback downloads `feedback.json`. Users can also download
  embedded outputs. The browser runs SheetJS 0.20.3 only if the file
  matches the pinned integrity hash. That script reads workbook outputs
  in the page holding the evaluation data.
  [Review server](../skills/skill-creator/eval-viewer/generate_review.py) ·
  [Viewer](../skills/skill-creator/eval-viewer/viewer.html) ·
  [Viewer tests](../tests/test_skill_creator_viewer.py) ·
  [Feedback and shutdown](../skills/skill-creator/references/evaluation-workflow.md#step-5-read-the-feedback)
- **Known defects in the bundled copy**
  - When an evaluated skill or the input it processed is untrusted, grader
    evidence in tooltips, values from `grading.json` and `benchmark.json`,
    and formatted spreadsheet output can run script in the review page that
    reads evaluation data, sends it elsewhere and saves feedback as the
    reviewer using the page's own origin.
    [Upstream issue #1394](https://github.com/anthropics/skills/issues/1394) ·
    [Upstream issue #1793](https://github.com/anthropics/skills/issues/1793)
  - A symbolic link in the workspace can put a file from outside it in the
    review page if the viewer can read the target. If `feedback.json` is a
    symbolic link to a file, `GET /api/feedback` returns the target's
    contents and saving a review overwrites the target.
    [Upstream pull request #1904](https://github.com/anthropics/skills/pull/1904)
  - During description optimization, `scripts/run_eval.py` can write a
    command file outside `.claude/commands/` when the evaluated `SKILL.md`
    has a `name` containing path separators.
    [Upstream issue #1631](https://github.com/anthropics/skills/issues/1631)
  - The description optimization workflow fills the query review template
    with the skill name, description and query JSON without escaping them.
    Opening that page can run script if those values are untrusted.
    [Upstream pull request #2035](https://github.com/anthropics/skills/pull/2035) ·
    [Query review template](../skills/skill-creator/assets/eval_review.html)

  Evaluate only skills and inputs you trust, and stop the review server when
  the review ends.
- Optional description optimization lets the user review queries in an HTML
  page in the temporary folder, opened with `open`, and download `eval_set.json`
  to the browser's download folder. `run_loop.py` uses `run_eval.py`,
  `improve_description.py` and `generate_report.py`. Its `claude -p`
  subprocesses use Claude Code's local authentication. With 20 queries and
  the defaults, each iteration starts 60 sessions, 10 at a time, for up to
  five iterations. The loop can make up to eight more calls for rewrites
  and length retries. The scripts pass no tool or permission flags, so the
  calls use the local Claude Code settings. Each session can also send what
  Claude Code loads in its starting folder, such as instruction files.
  Trigger tests start in the folder that holds `.claude/`. They stop once
  they can classify the first tool call and have a 30-second timeout.
  Each rewrite call has a 300-second timeout.
  [Description workflow](../skills/skill-creator/references/description-optimization.md) ·
  [Trigger evaluation](../skills/skill-creator/scripts/run_eval.py) ·
  [Rewrite calls](../skills/skill-creator/scripts/improve_description.py) ·
  [Optimization loop](../skills/skill-creator/scripts/run_loop.py)
- Trigger tests pass each query and make a candidate skill name and
  description available in a `.claude/commands/` file. The workflow asks
  for realistic queries with details such as file paths, the user's job or
  situation, column names and values, company names and URLs. Rewrite calls
  pass the full instructions, descriptions, scores, failing queries and prior
  training results. A length retry also sends the proposed rewrite.
  [Query examples](../skills/skill-creator/references/description-optimization.md#step-1-generate-trigger-eval-queries) ·
  [Trigger evaluation](../skills/skill-creator/scripts/run_eval.py) ·
  [Rewrite calls](../skills/skill-creator/scripts/improve_description.py)
- Creates or copies a skill for editing and writes its `SKILL.md` and
  supporting files. Saves test cases under `evals/` and snapshots, outputs,
  timing, grading and benchmark files in a sibling `<skill-name>-workspace/`.
  The aggregator rejects empty workspaces, mixed layouts, the reserved
  configuration name `delta`, invalid grading and unreadable or malformed
  `timing.json` files. Validation errors leave any existing `benchmark.json`
  and `benchmark.md` intact.
  [Skill files](../skills/skill-creator/SKILL.md) ·
  [Evaluation files](../skills/skill-creator/references/evaluation-workflow.md) ·
  [Aggregator](../skills/skill-creator/scripts/aggregate_benchmark.py)
- The workflow starts optimization from the skill-creator folder. It looks
  there and then walks up to the first folder with `.claude/`. If a profile
  copy finds `~/.claude/` first, the files go in your profile's
  `~/.claude/commands/`, where Claude Code loads them. Run from the clone,
  the search stops at its tracked `.claude/`. The files go in the clone's
  `.claude/commands/`, where Claude Code can load them in sessions opened
  in the clone. If a profile copy finds no `.claude/`, it creates
  `.claude/commands/` in that skill folder in your profile.
  The default loop writes up to ten files at a time without asking. It
  removes each file when its query ends. If a worker is killed before
  cleanup, its file can stay where later Claude Code sessions can load it.
  The `commands/` folder it creates stays.
  [Working directory](../skills/skill-creator/references/description-optimization.md#step-3-run-the-optimization-loop) ·
  [Project links](#where-clients-look-for-skills) ·
  [Command files and cleanup](../skills/skill-creator/scripts/run_eval.py) ·
  [Optimization loop](../skills/skill-creator/scripts/run_loop.py)
- By default, optimization writes and opens a live HTML report in the OS
  temporary directory. The report keeps the queries and evaluated
  descriptions. Both the report and the query review page stay after the
  run. Optimization can also write JSON results, HTML reports and rewrite
  transcripts to a supplied results directory. The agent applies the selected
  description to `SKILL.md`.
  [Reports](../skills/skill-creator/scripts/run_loop.py) ·
  [Transcripts](../skills/skill-creator/scripts/improve_description.py) ·
  [Applying the description](../skills/skill-creator/references/description-optimization.md#step-4-apply-the-result) ·
  [Query review](../skills/skill-creator/references/description-optimization.md#step-2-review-with-user)
- Running `python -m scripts.package_skill <skill-directory> [output-directory]`
  from the installed `skill-creator` directory imports `scripts/quick_validate.py`
  and requires Python, PyYAML and a writable destination directory.
  The skill's Package and Present step runs only
  when the `present_files` tool is available to deliver the archive to the user.
  After validation passes, the packager creates the supplied output directory
  if needed and writes `<skill-name>.skill` there, using the skill folder's
  name. The default is the current directory. Choose a destination outside
  both the source skill and the installed `skill-creator` folder, which setup
  can replace. Repackaging overwrites an existing archive of the same name.
  A write error can leave an incomplete ZIP. The ZIP stores entries under
  `<skill-name>/`, includes regular files from the skill folder, and excludes
  `__pycache__` and `node_modules` directories, `*.pyc` and `.DS_Store` files at
  any depth, and `evals` directly at the skill root (nested `evals` paths deeper
  in the tree stay included). Failed validation exits without creating an
  archive. Running the Python helpers without `-B` can also write bytecode to
  `scripts/__pycache__/` in that skill folder.
  [Packaging workflow](../skills/skill-creator/SKILL.md#package-and-present-only-if-present_files-tool-is-available) ·
  [Environments](../skills/skill-creator/references/environments.md) ·
  [Packager](../skills/skill-creator/scripts/package_skill.py) ·
  [Validator](../skills/skill-creator/scripts/quick_validate.py) ·
  [Optimization loop](../skills/skill-creator/scripts/run_loop.py)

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

Migration from the pre-1.0 `CONTEXT.md` and `CONTEXT-MAP.md` convention moved
to [Legacy glossary migration](installer.md#legacy-glossary-migration).
