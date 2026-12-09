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

## What each skill runs, fetches, sends and writes

This table comes from the bundled files. It describes what they ask the
agent to do and what their scripts and pages do when run. The model can act
beyond these instructions. Your client's permission prompts and sandbox
control those actions. When a skill is loaded, its text goes to your client's
model provider with the conversation. The Sends column covers other transfers.

| Skill | Runs | Fetches | Sends | Writes |
|---|---|---|---|---|
| [grill-me](../skills/grill-me/SKILL.md) | Calls `grilling`. That skill may dispatch a subagent to look up a fact. [Entry point](../skills/grill-me/SKILL.md) · [Interview](../skills/grilling/SKILL.md) | None | None | None |
| [grill-with-docs](../skills/grill-with-docs/SKILL.md) | Calls `grilling` and `domain-modeling`. That interview may dispatch a subagent to look up a fact. [Entry point](../skills/grill-with-docs/SKILL.md) · [Interview](../skills/grilling/SKILL.md) | None | None | Updates the project or context `GLOSSARY.md` as terms are settled. Offers decision records in `docs/adr/` for hard-to-reverse trade-offs. [Domain modeling](../skills/domain-modeling/SKILL.md) · [Decision record format](../skills/domain-modeling/ADR-FORMAT.md) |
| [grilling](../skills/grilling/SKILL.md) | Dispatches a subagent when an interview question needs a fact from the environment. [Interview](../skills/grilling/SKILL.md) | None | None | None |
| [domain-modeling](../skills/domain-modeling/SKILL.md) | None | None | None | Updates the project or context `GLOSSARY.md` as terms are settled. Offers decision records in `docs/adr/` for hard-to-reverse trade-offs. [Domain modeling](../skills/domain-modeling/SKILL.md) · [Decision record format](../skills/domain-modeling/ADR-FORMAT.md) |
| [handoff](../skills/handoff/SKILL.md) | None | None | None | Saves a redacted conversation summary in the operating system's temporary directory for a later agent to read. [Handoff](../skills/handoff/SKILL.md) |
| [teach](../skills/teach/SKILL.md) | Opens the generated HTML lesson with a command if possible. Interactive lessons can run quizzes or tasks in the browser. [Lessons](../skills/teach/SKILL.md#lessons) · [Interactive practice](../skills/teach/SKILL.md#skills) | Looks up trusted sources and, when appropriate, communities for the current learning topic. Lesson links lead to sources the user can open. [Knowledge](../skills/teach/SKILL.md#knowledge) · [Communities](../skills/teach/SKILL.md#acquiring-wisdom) | Web searches can carry the learning topic to the search service used. [Source selection](../skills/teach/SKILL.md#philosophy) | In the working directory, saves `MISSION.md`, `RESOURCES.md`, `NOTES.md`, learning records, HTML lessons and references, and reusable `assets/`. Mission changes need confirmation. The skill reads these files in later sessions. [Teaching workspace](../skills/teach/SKILL.md#teaching-workspace) · [Mission](../skills/teach/SKILL.md#the-mission) |
| [reflect](../skills/reflect/SKILL.md) | Runs the project's own checks after approved edits. [Review and approval](../skills/reflect/SKILL.md#5-propose-then-wait) | Consults external documentation when a proposal depends on a third-party behavior or uncertain client support. [Gather evidence](../skills/reflect/SKILL.md#1-gather-evidence) · [Choose the form](../skills/reflect/SKILL.md#3-choose-the-form-seven-choices-plus-no-change) | None | Proposes project or profile instructions (`AGENTS.md` or `CLAUDE.md`), rules, skills, subagents, hooks, permissions, or output styles. A one-run system prompt is also an option. Applies each file or setting change after the user approves it. [Forms of guidance](../skills/reflect/SKILL.md#3-choose-the-form-seven-choices-plus-no-change) · [Approval](../skills/reflect/SKILL.md#5-propose-then-wait) |
| [codebase-design](../skills/codebase-design/SKILL.md) | Starts at least three subagents when the user wants alternative interfaces. Their briefs include project paths, coupling details, and glossary terms. [Design It Twice](../skills/codebase-design/DESIGN-IT-TWICE.md) | None | None | In a module deepening, replaces tests of the old modules with tests of the new interface in the project. [Testing strategy](../skills/codebase-design/DEEPENING.md#testing-strategy-replace-dont-layer) |
| [research](../skills/research/SKILL.md) | Briefs the collection's `researcher` or a fallback background agent with the question, scope, and starting sources. [Research workflow](../skills/research/SKILL.md) | Looks up primary sources such as official docs, source code, specs, or first-party APIs. The topic determines the hosts. [Research workflow](../skills/research/SKILL.md) | Web searches can send terms from the research question to the search service used. [Research workflow](../skills/research/SKILL.md) | Saves one cited Markdown report where the project keeps research notes. The fallback agent saves it when used. [Research workflow](../skills/research/SKILL.md) |
| [diagram-design](../skills/diagram-design/SKILL.md) | Runs Python import and validation scripts. Uses a browser for motion checks, site onboarding, or requested PNG export. [Workflow](../skills/diagram-design/SKILL.md) · [Details](#diagram-design-details) | Pages and SVGs can load Google Fonts. Site onboarding opens selected web pages. The PNG setup commands download Playwright and Chromium if the user runs them. [Template](../skills/diagram-design/assets/template.html) · [Onboarding](../skills/diagram-design/references/onboarding.md) · [Export](../skills/diagram-design/references/export.md) | Google Fonts stylesheet requests include the chosen font families and weights, which can come from the user's brand. [Font selection](../skills/diagram-design/references/onboarding.md#exact-font-gate-for-brand-matched-output) · [Template](../skills/diagram-design/assets/template.html) | Writes diagram and export files, a style guide agents read later, home-folder style profiles and an optional project marker. [Output](../skills/diagram-design/SKILL.md#12-output) · [Profiles](../skills/diagram-design/references/profiles.md) · [Details](#diagram-design-details) |
| [drawio](../skills/drawio/SKILL.md) | Runs the local validator, draw.io Desktop for conversion, layout or export, and Node for a requested browser link. Opens the result. [Workflow](../skills/drawio/SKILL.md) · [URL output](../skills/drawio/references/general-diagrams.md#url-output) · [Details](#drawio-details) | Can consult a Mermaid reference at `raw.githubusercontent.com`. Opening a requested browser link loads the editor at `app.diagrams.net`. [Mermaid and URL output](../skills/drawio/references/general-diagrams.md) | The link carries the entire diagram in its `#create` fragment, which stays in the browser on the initial page request. The request sends editor options in its query string. [URL builder](../skills/drawio/references/general-diagrams.md#url-output) | Writes a local `.drawio`, requested exports, temporary validator logs, a Mermaid intermediate when converting, and a temporary `.url` for the Windows/WSL link flow. [Workflow](../skills/drawio/SKILL.md) · [Validator](../skills/drawio/scripts/validate-drawio.sh) · [URL output](../skills/drawio/references/general-diagrams.md#url-output) |
| [skill-creator](../skills/skill-creator/SKILL.md) | Runs evaluations, grading, and Python helpers. The review server opens a browser and can terminate other processes using its port. Optional optimization runs `claude -p`. [Evaluation workflow](../skills/skill-creator/references/evaluation-workflow.md) · [Review server](../skills/skill-creator/eval-viewer/generate_review.py) · [Details](#skill-creator-details) | Review pages and reports load fonts through `fonts.googleapis.com` and `fonts.gstatic.com`. The output viewer loads SheetJS from `cdn.sheetjs.com`. It can also look up docs and similar skills via available MCP tools. [Viewer](../skills/skill-creator/eval-viewer/viewer.html) · [Query review](../skills/skill-creator/assets/eval_review.html) · [Optimization report](../skills/skill-creator/scripts/generate_report.py) · [Research](../skills/skill-creator/SKILL.md#interview-and-research) | Separate calls to the Claude CLI's model provider carry test queries and skill descriptions. Description rewrites send the full `SKILL.md`, failures, and prior attempts. [Trigger evaluation](../skills/skill-creator/scripts/run_eval.py) · [Rewrite prompt](../skills/skill-creator/scripts/improve_description.py) · [Details](#skill-creator-details) | Writes skill instructions and supporting files, eval workspaces, temporary command files agents can load, HTML reports, downloads and a `.skill` archive. [Writing and packaging](../skills/skill-creator/SKILL.md) · [Trigger evaluation](../skills/skill-creator/scripts/run_eval.py) · [Details](#skill-creator-details) |
| [frontend-design](../skills/frontend-design/SKILL.md) | Takes screenshots for design review when the environment supports it. [Review](../skills/frontend-design/SKILL.md#restraint-and-self-critique) | None | None | Writes UI code for the requested design. Can capture screenshots and jot down design notes when a space is available. [Build and review](../skills/frontend-design/SKILL.md) |
| [verification-planning](../skills/verification-planning/SKILL.md) | Uses project checks, delegates research if the path to evidence is unclear, and hands the checks to a `verifier` when available. Implementation follows `ub-mode`. [Verification workflow](../skills/verification-planning/SKILL.md) | A delegated research task may consult official or project-specific sources. [Research step](../skills/verification-planning/SKILL.md#4-research-when-the-path-is-unknown) · [Research workflow](../skills/research/SKILL.md) | Web searches in delegated research can carry terms from the question to the search service used. [Research step](../skills/verification-planning/SKILL.md#4-research-when-the-path-is-unknown) · [Research workflow](../skills/research/SKILL.md) | During implementation, can create temporary or lasting support for checks. Asks before adding dependencies, persistent diagnostics or structural changes for evidence gathering. The `research` skill can save a report when used. [Verification support](../skills/verification-planning/SKILL.md#5-make-the-path-runnable) · [Research workflow](../skills/research/SKILL.md) |
| [ub-mode](../skills/ub-mode/SKILL.md) | Runs project tests and checks or installed tools such as `crapper`, `dryer`, `mutator`, and `jscpd`. May invoke related skills as needed and use Git when a commit or push is called for. [Coding workflow](../skills/ub-mode/SKILL.md) · [Quality gates](../skills/ub-mode/references/quality-gates.md) | When verification is unclear, `verification-planning` can delegate research that looks up official or project-specific sources. [Related skills](../skills/ub-mode/SKILL.md#how-this-fits-other-skills) · [Research step](../skills/verification-planning/SKILL.md#4-research-when-the-path-is-unknown) | A push sends commits to the configured Git remote when authorized. The default branch requires an explicit request. Web searches in delegated research can share terms from the question with the search service. [Commit and push](../skills/ub-mode/SKILL.md#commit-and-push) · [Related skills](../skills/ub-mode/SKILL.md#how-this-fits-other-skills) · [Research workflow](../skills/research/SKILL.md) | Edits project code and tests, maintains `GLOSSARY.md` for domain terms, cleans up its scratch, and creates local commits when asked or when the project workflow calls for them. [Coding workflow](../skills/ub-mode/SKILL.md) |

### Diagram design details

- Before delivery, runs `python3 scripts/self_check.py`. On import, runs
  `drawio_extract.py`, `mermaid_extract.py` or `excalidraw_extract.py` with
  Python. Each prints a digest or writes it to a supplied `--out` path.
  [Checklist](../skills/diagram-design/references/pre-output-checklist.md) ·
  [Draw.io extractor](../skills/diagram-design/scripts/drawio_extract.py) ·
  [Mermaid extractor](../skills/diagram-design/scripts/mermaid_extract.py) ·
  [Excalidraw extractor](../skills/diagram-design/scripts/excalidraw_extract.py)
- Writes HTML at the requested destination. Multiple imported pages or
  large diagrams can produce several HTML files. A requested PNG, SVG or
  block registry JSON goes next to the source or to a supplied path. PNG
  export writes a temporary Python helper and runs it with Playwright and
  Chromium. SVG export uses local text processing. The PNG dependency
  check shown redirects errors to `NUL`, which can create a file on Unix.
  [Output](../skills/diagram-design/references/output-spec.md) ·
  [Multiple pages](../skills/diagram-design/references/import-drawio.md#multi-page-files) ·
  [Multiple blocks](../skills/diagram-design/references/import-mermaid.md#multi-block-files) ·
  [Image exports](../skills/diagram-design/references/export.md) ·
  [Registry](../skills/diagram-design/references/export-registry.md)
- A browser opening the HTML or gallery requests the stylesheet from
  `fonts.googleapis.com` and can load font files from `fonts.gstatic.com`.
  The SVG export adds a stylesheet import. The gallery opens local examples
  in an iframe. Its icon page links to Tabler Icons and Simple Icons credits.
  The icon reference asks for a license check before using certain bundled
  logos. Motion-enabled diagrams can run inline playback code. The motion
  checklist calls for browser verification.
  [Template](../skills/diagram-design/assets/template.html) ·
  [SVG export](../skills/diagram-design/references/export.md#svg-export-procedure) ·
  [Gallery](../skills/diagram-design/assets/index.html) ·
  [Icon credits](../skills/diagram-design/assets/icons.html) ·
  [Icon reference](../skills/diagram-design/references/primitive-icons.md) ·
  [Motion](../skills/diagram-design/references/animation.md)
- URL onboarding uses `agent-browser` or a plain fetch for the supplied site
  and related pages. The browser can request the site's resources and save
  local screenshots and HTML. Onboarding previews the style-guide changes
  for approval and asks the user to open the gallery afterwards. Diagnostics
  check Python and Playwright. If PNG dependencies are missing, the user gets
  `pip install playwright` and `playwright install chromium` instructions.
  Those tools choose the download hosts and write to the Python environment
  and browser cache.
  [Onboarding](../skills/diagram-design/references/onboarding.md) ·
  [Diagnostics](../skills/diagram-design/references/doctor.md) ·
  [PNG export](../skills/diagram-design/references/export.md#png-export-procedure)
- Style setup can create `~/.diagram-design/profiles/` with Bash `mkdir`.
  It can snapshot the shipped guide as `default.md` and create or update
  named guides there. Loading, switching, or resetting can replace the
  installed `references/style-guide.md`.
  Profile overwrites during `save` and profile deletion require confirmation.
  An optional `.diagram-design` marker that guides future runs requires
  explicit consent to write or replace.
  [Profile procedures](../skills/diagram-design/references/profiles.md) ·
  [Onboarding approval](../skills/diagram-design/references/onboarding.md#step-4--preview-the-diff)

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
  For a URL result, Node compresses the XML into the link, and the
  Windows/WSL flow saves a temporary `.url` shortcut to open it.
  [Workflow and open commands](../skills/drawio/SKILL.md) ·
  [Mermaid, layout and URL output](../skills/drawio/references/general-diagrams.md)

### Skill creator details

- With subagents, it runs skill and baseline test cases with the test
  prompts and input paths. The tasks can run the skill under test. It can
  write and run checks for assertions. It runs `aggregate_benchmark.py` and
  starts `generate_review.py` in the background with `nohup`. The workflow
  tells the agent to stop the server when review ends. Graders can check
  claims against outside sources. Searches for research or grading can carry
  terms from the task or its outputs. Blind comparison and analysis use
  subagents when requested and write JSON results. The Claude.ai flow tests
  inline.
  [Evaluation workflow](../skills/skill-creator/references/evaluation-workflow.md) ·
  [Research](../skills/skill-creator/SKILL.md#interview-and-research) ·
  [Grader](../skills/skill-creator/agents/grader.md) ·
  [Blind comparison](../skills/skill-creator/agents/comparator.md) ·
  [Analysis](../skills/skill-creator/agents/analyzer.md) ·
  [Environments](../skills/skill-creator/references/environments.md)
- The output viewer serves prompts, outputs, grades, prior feedback and
  benchmarks on `127.0.0.1` and opens `localhost` in the browser. It uses
  `lsof` and sends a termination signal to processes it finds on the
  requested port before binding. The browser posts feedback while the user
  types and on submission. The server saves `feedback.json` in the eval directory.
  In the static-file flow the viewer writes HTML at the supplied path, and
  submitting feedback downloads `feedback.json`. Users can also download
  embedded outputs. The external spreadsheet script runs in the page
  containing the evaluation data and reads workbook data there.
  [Review server](../skills/skill-creator/eval-viewer/generate_review.py) ·
  [Viewer](../skills/skill-creator/eval-viewer/viewer.html)
- Optional description optimization lets the user review queries in a
  temporary HTML page opened with `open` and download `eval_set.json` to
  the browser's download folder. `run_loop.py` uses `run_eval.py`,
  `improve_description.py` and `generate_report.py`. Its Claude subprocesses
  use the local CLI's authentication. Trigger tests pass each query and
  make a candidate skill name and description available in a temporary
  `.claude/commands/` file. Queries can include filenames and user context.
  Rewrite calls pass the full instructions, descriptions, scores, failing
  queries and prior training results. A length retry also sends the proposed
  rewrite.
  [Description workflow](../skills/skill-creator/references/description-optimization.md) ·
  [Trigger evaluation](../skills/skill-creator/scripts/run_eval.py) ·
  [Rewrite calls](../skills/skill-creator/scripts/improve_description.py) ·
  [Optimization loop](../skills/skill-creator/scripts/run_loop.py)
- Creates or copies a skill for editing and writes its `SKILL.md` and
  supporting files. Saves test cases under `evals/` and snapshots, outputs,
  timing, grading and benchmark files in a sibling `<skill-name>-workspace/`.
  Optimization creates `.claude/commands/` under the first directory with
  `.claude/` that it finds walking up from the working directory. This can be
  the home directory. It uses the working directory if it finds no `.claude/`.
  It removes the command files after the queries. By default, it writes and
  opens a live HTML report in the OS temporary directory. It can also write
  JSON results, HTML reports and rewrite transcripts to a supplied results directory.
  The agent applies the selected description to `SKILL.md`. When
  `present_files` is available, packaging
  uses `package_skill.py` and `quick_validate.py` and presents the archive
  to the user. The archive goes in the current directory, which the
  workflow sets to the installed skill-creator directory, or in a supplied
  output directory.
  [Skill files and packaging](../skills/skill-creator/SKILL.md) ·
  [Evaluation files](../skills/skill-creator/references/evaluation-workflow.md) ·
  [Trigger cleanup](../skills/skill-creator/scripts/run_eval.py) ·
  [Reports](../skills/skill-creator/scripts/run_loop.py) ·
  [Transcripts](../skills/skill-creator/scripts/improve_description.py) ·
  [Applying the description](../skills/skill-creator/references/description-optimization.md#step-4--apply-the-result) ·
  [Packager](../skills/skill-creator/scripts/package_skill.py)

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
