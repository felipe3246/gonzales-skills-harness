# Documentation consistency and executable examples — specification

**Goal.** A reader following a guide for the revision they installed can predict what changes, what survives a failure and how to verify the result. A skill author following the evaluation guide gets a benchmark and a review page for the runs they actually performed. Future contributors can start with [the project map](../../../AGENTS.md), identify which instructions a change affects and verify them before handing it back.

**Scope approved by the user.** Option A covers every finding from the repository review in one change set. Correct the maintained documentation, repair the distributed examples and scripts where the documented workflow fails, and add regression coverage. All acceptance criteria below are required. A warning about a reproducible defect leaves that criterion open.

**Review baseline.** At `001663b` the review covered 161 tracked Markdown files, including 24 generated copies and seven files in the [frozen archive](../../archive/README.md). Four additional local drafts were checked for links. Preserve those drafts untouched and keep the tracked tree usable without them. The review found four broken fragments in 740 active inline links. The existing 520 tests passed despite the failures described below. These figures identify the starting point for the review. Future checks must derive their inventory from the checkout.

## Decisions and alternatives

| Decision | Alternatives considered | Reason for the choice |
|---|---|---|
| **A.** Correct the guides, tests and affected scripts together. | **B.** Document the workarounds and leave scripts unchanged. **C.** Move the Skill Creator repairs into a separate spec. | B still lets the documented command publish an empty benchmark. C leaves the guide and its consumer on separate completion schedules. |
| Keep one maintained explanation per subject and link to it from shorter entry points. | Merge everything into the README or reorganize the documentation tree. | The existing guides have distinct audiences. Stable paths preserve incoming links and keep the README within 300 lines. |
| Require a documentation impact check in the root `AGENTS.md`. Keep the detailed checks in `rules/docs-parity.md` and exercise reproducible failures in tests. | Put the whole checklist in the project map, rely on file-scoped rules alone or rely on tests alone. | A script can change without anyone opening a guide. Codex uses the root pointers. Automated checks catch broken links and examples, while a reviewer can spot a misleading promise about cleanup or rollback. |
| Keep maintained prose in English and the installer's existing Portuguese interface. | Translate the guides to Portuguese or maintain two complete editions. | Matches the project's vocabulary and avoids a second set of instructions that can drift. |
| Keep the latest release as the installation target. Label changes specific to the checkout. | Switch the install recipe to `main` or show only the last release's catalog. | Readers can distinguish the supported release from work already merged into the branch. |
| Require an explicit request for each publication action. | Infer permission from an expected project workflow. | A request to regenerate files grants no permission to commit or publish them. |
| Mark completed design and research records as historical at their current paths. Condense repeated verification prose. | Delete the records, move them to the frozen archive or keep all repetition. | The records explain the decisions and have incoming links. Current instructions and distinct evidence stay easy to find. |
| Keep the documented single-run directory layout and read existing numbered runs too. | Require everyone to migrate to `run-1/` or support only the flat layout. | Both existing workspaces and the published instructions remain usable. Adding a directory alone loses the prompt in the current viewer. |
| Make small, attributed adaptations to imported files. | Keep them byte-identical with local workarounds or replace the scripts. | The defects occur inside distributed commands and examples. Narrow edits preserve the remaining upstream comparisons. |
| Extend offline checks and verify external URLs on demand. | Manual review alone, generated documentation or network checks on every test run. | Local failures are reproducible. External availability varies and a reachable page alone cannot confirm a client capability. |

## Authority and boundaries

The [README](../../../README.md) owns installation entry points and a short catalog. The [installer guide](../../installer.md) owns installation modes and recovery. The [hooks guide](../../hooks.md) points to the [technical reference](../../../hooks/README.md) for ownership and rollback. The [subagent guide](../../subagents.md) explains each client's files. The [skills guide](../../skills.md) describes invocation, dependencies and side effects. [Contributing](../../../CONTRIBUTING.md) owns procedures. [Verification](../../verification.md) records completed observations with their inputs and limits. [References](../../references.md) owns provenance and notices.

Use executable behavior and its tests to settle claims about file changes. Use the project policy for authorization, vendor documentation for client behavior, and recorded experiments for observations about particular versions. Identify mock replies explicitly. Follow the [documentation rule](../../../rules/docs-parity.md). Do not infer client behavior from files written to a profile.

Keep all 15 skills, six roles on the reviewed branch, four clients, plugin choices, invocation policies and installation defaults. Preserve the existing installer and hook cleanup algorithms. No new service, scheduled job, dependency for the standard test suite, tag or release is part of this work.

## Prevent the same discrepancies in future changes

Updating the repository's root [AGENTS.md](../../../AGENTS.md) is a required deliverable. Keep its role as a short index. Retain its canonical source map, generated-file protections, delegation instructions, client caveats, isolated profile checks and publication limits. Keep repository-specific procedures out of the [global guidelines](../../../guidelines/AGENTS.md) installed into other projects.

### What the existing instructions miss

| Existing guidance | Gap exposed by the review | Required change |
|---|---|---|
| [Root-file rules](../../../AGENTS.md#root-file-rules-pointers-for-clients-without-glob-rules) route guide edits to the documentation rule. | Changing an installer, hook, agent, prompt or bundled script can leave its guide untouched. The rule also omits the root map and team charter. | Require the impact check below even when the change starts in code. Add `AGENTS.md` and `TEAMS.md` to the documentation rule's globs and corresponding root pointer. Keep the other document paths covered. |
| The root points skill authors to `SKILL.md` and lists the general size limit. | The [authoring rule](../../../rules/skill-authoring.md) also applies to `skills/*/agents/openai.yaml` and the tests enforce tighter budgets. | List both patterns in the root pointer. Link to the canonical rule for all limits. Keep the existing upstream and disclosure checks for other skill files. |
| [Verification instructions](../../../AGENTS.md#verify-before-you-claim-done) list commands and profile isolation. | The suite passed while links were broken and the documented workflow produced an empty report. | Require evidence for the changed example or claim. A successful exit alone cannot establish the contents of an output or the state left after a failure. |
| [Generated files](../../../AGENTS.md#never-edit-generated-or-linked-trees) says to commit projections. [Publication policy](../../../AGENTS.md#commits-and-pull-requests) requires a request. | A routine sync appears to authorize a commit. | Require regeneration and verification every time the sources change. Include projections in a commit only when requested. |
| The contribution and security guides describe reporting separately. | The project map gives agents no route for a discrepancy they cannot resolve. | Link directly to the two reporting paths below and require a concise description of any unresolved finding in the handoff. |

### Instructions to place in the project map

Use a short instruction near the rule pointers and a completion check under the existing verification heading. The following wording captures the required behavior.

> Before changing user-visible behavior or project policy, read the documentation parity rule, even if the proposed edit touches only code. Identify the guides, examples, help text and related instructions that describe the behavior. Check the source and the intended revision when the change starts in a guide.
>
> Before handoff, update affected references together, check incoming links to renamed or retired content, and verify the documented workflow against its observable result. Report what you checked and any unresolved discrepancy. Follow the contribution guide for ordinary problems and the private security policy for sensitive reports.

The root currently names all four canonical rules in code spans, which the link checker skips. Use relative Markdown links for the [installer](../../../rules/setup-installer.md), [documentation](../../../rules/docs-parity.md), [skill authoring](../../../rules/skill-authoring.md) and [guidelines budget](../../../rules/guidelines-budget.md) rules and for both reporting routes. Keep each rule's file patterns beside its link. Preserve existing heading anchors. Keep examples and changing limits in the owning guides or rules.

### Detailed checks in the documentation rule

Extend the existing rule with a short list of affected sources and checks. Apply the relevant entries to the change. A change with no effect on published behavior or guidance needs no unrelated documentation edits.

- **Installer, hooks and agents.** Trace an option, default, path, installed role or recovery behavior through the command's help and messages, the README and the owning guide. Check the applicable success and failure paths in a disposable profile. Distinguish the checked-out revision from the supported release.
- **Skills and distributed scripts.** Trace a change in invocation, dependency, input layout, output or side effect through the skill, its references, the consuming command and the skills guide. Exercise the documented example with a small fixture and inspect the result. Check attribution when adapting imported files.
- **Instructions and limits.** Compare a changed policy with the project map, team charter, applicable rule, affected prompts and tests. Use links for repeated details. Regenerate affected projections from canonical sources.
- **Renamed or retired material.** Search for incoming paths, heading fragments and prose references, including CLI messages. Update callers, preserve unique evidence and keep frozen history intact. Record new observations only after running the check. Add a regression test for a reproducible failure where practical.

### Reporting unresolved problems

For an in-scope failure, correct it and verify the correction. For a remaining blocker or a finding outside scope, give the user the affected file or command, revision, relevant client version, minimal reproduction, expected and actual results, and impact. Identify the specific missing evidence when reproduction is inconclusive.

Point ordinary reports to [Issues and pull requests](../../../CONTRIBUTING.md#issues-and-pull-requests) and suspected vulnerabilities, unsafe bundled instructions or exposed secrets to [Report privately](../../../SECURITY.md#report-privately). Redact sensitive inputs. Keep details of security findings out of public issues and verification records. Opening an issue is optional. Sending a report externally requires user authorization.

## Installation, recovery and authorization

### Safe hook removal

Replace the blanket manual deletion advice in both uninstall instructions. Distinguish the shared installed scripts under `~/.local/share/gonzales-harness/hooks` from temporary files under `${TMPDIR:-/tmp}/gonzales-harness-<uid>/`. Sessions using the same account and temporary directory can share the latter across clients and profiles. Stop sessions using those files before cleanup, including a final uninstall. Eligible hook files can be removed at any age.

Explain when automatic cleanup applies. The final successful uninstall must use the account's home and default scripts directory. Remaining registrations for the relevant hooks or unreadable profile hook files prevent cleanup. Only eligible hook files in the current temporary directory are removed. The folder can disappear once empty. Other entries and unsafe paths stay in place.

For a partial, refused or interrupted uninstall, an alternate profile, a custom `--scripts-dir` or a different temporary directory, identify the actual registration and storage location first. Retry with the matching settings where applicable. If manual cleanup is necessary, verify ownership, disuse and the specific disposable hook files. Leave unknown entries, links and data used by other sessions alone. Remove a directory only when verified empty. Explain that `--no-hooks` leaves installed hooks in place. Link the short guide to this procedure.

### Failure boundaries and collisions

Replace the single rollback promise with the behavior of each entry point. Keep guarantees about individual file publication separate from recovery across clients.

| Entry point | Required explanation and observable check |
|---|---|
| [Project generator](../../../scripts/sync_project_configs.py) | Its collision checks apply to project projections. Its scope excludes the user's profile. |
| [Agent installer](../../../scripts/install_agents.py) with `--client all` | Validate the selected plan before publishing. A conflicting Kiro role refuses the plan with exit 2 and leaves the other profiles unwritten in a fresh fixture. |
| [Setup](../../../setup.sh) with `--all --no-plugins` | Agent installation runs per client. A foreign Kiro `change-reviewer` leaves the other 18 managed role files on the reviewed revision and setup exits 1. Resolve only the fixture collision and retry. All 24 managed files converge. |
| [Hook installer](../../../hooks/install_hooks.py) in default mode | Plan the selection together. A publication failure triggers best-effort rollback. Preserve and report files edited after publication. Explain the limits of recovery on interruption. |
| Hook installer with `--per-client` | Setup makes one shared call. A client refusal or local publish failure permits other clients to succeed. The direct command exits 2 on a client failure. Undo shared changes if none succeeds. Shared failures, finalization errors and handled interruptions can trigger wider rollback. |

Document the profile installer's checks of managed destinations and foreign files declaring a managed name in the selected profile. Preserve unrelated files. Explain the limits for unmanaged Codex `config.toml` agent declarations, command-line overrides and managed policy. Qualify the existing “Not checked” sentence by entry point.

Describe `installed.json` as retained registration state. On a fresh install, a refused client gains no registration. After a successful Claude Code and Codex install, break the Codex configuration in the fixture and repeat in per-client mode. The previous Codex registration can remain alongside Claude Code's entry. Use the command's messages and exit status to assess that attempt. Align both the installer guide and hook reference.

### Commit and push policy

Align the [project map](../../../AGENTS.md), [team charter](../../../TEAMS.md), [installed guidelines](../../../guidelines/AGENTS.md), [ub-mode](../../../skills/ub-mode/SKILL.md), skills guide and provenance notes. Regenerate projections after editing canonical rules or agents. Include them with the source changes when a commit is requested. Commit only on explicit request. Push requires explicit authorization covering the push, including explicit permission for the default branch. Preserve the separate tag and release policy. Check the descriptions of both commands run and files written. Keep the installed guidelines client-neutral and within their existing budget.

## Revision, installer text and skill guidance

1. **Release and checkout.** At review time `v1.1.1` (`df35402`) shipped four roles per client. The reviewed `main` had six, including `change-reviewer` and `adversarial-reviewer`. Label the catalog by revision and link to the [release's own guide](https://github.com/felipe3246/gonzales-skills-harness/blob/v1.1.1/docs/subagents.md). Explain the difference beside the latest-tag recipe. Keep the [support policy](../../../SECURITY.md) and update instructions consistent. Add a [release check](../../../CONTRIBUTING.md#publish-a-release) to compare the selected tag, its guide and its dry run against the branch and retire an unreleased label once shipped. The observed 16 and 24 projections belong to those revisions only.
2. **Installer messages.** Use `gonzales-skills-harness` in the script header and interactive menu. Include Antigravity's agents and hooks alongside skills and guidelines in `--help`. Direct the Portuguese plugin messages to [catalog installation](../../plugins.md#install-the-catalog-plugins) and [suggestions](../../plugins.md#suggested-not-installed). Humanizer remains optional. Exercise the menu, help and both summary branches without invoking vendor CLIs. Preserve [installer constraints](../../../rules/setup-installer.md).
3. **Reflection.** Replace the removed support-matrix pointer in [reflect](../../../skills/reflect/SKILL.md) with the relevant client guidance, project rules and recorded checks. In another project, use its observed capabilities and official client references. The installed skill must work without this clone and remain manually invoked.
4. **Authoring budgets.** Align the [authoring rule](../../../rules/skill-authoring.md) with [payload tests](../../../tests/test_skill_payloads.py). Count UTF-8 body bytes after frontmatter. The maximum is 24,000, tightened to 12,000 for `drawio` and 14,000 for `diagram-design` and `skill-creator`. Only the two diagram skills have a 320-character description cap. The suite also checks the 4,500 estimated-token warning threshold. Distinguish repository checks from the bundled validator. Regenerate the rule projections through the generator and verify them.
5. **Diagram links.** Repair the quadrant link in [diagram-design](../../../skills/diagram-design/SKILL.md) to `#consultant-special-22-scenario-matrix`. In [onboarding](../../../skills/diagram-design/references/onboarding.md), use `#-url`, `#-skill` and `#-folder`. Exercise the actual headings containing `2×2` and the section sign. Keep the heading text and the skill's payload budget intact.

## Skill Creator workflow

### One workspace from execution through review

Use the [evaluation workflow](../../../skills/skill-creator/references/evaluation-workflow.md), [grader](../../../skills/skill-creator/agents/grader.md), [schemas](../../../skills/skill-creator/references/schemas.md), [aggregator](../../../skills/skill-creator/scripts/aggregate_benchmark.py) and [review generator](../../../skills/skill-creator/eval-viewer/generate_review.py) as one contract. The documented command currently exits successfully with an empty `runs` array for a flat workspace. Inserting `run-1` makes the aggregator see the runs but the viewer loses the evaluation prompt.

~~~text
iteration-N/
  eval-0/
    eval_metadata.json
    with_skill/
      outputs/
      grading.json
      timing.json
    without_skill/       (old_skill when improving an existing skill)
      outputs/
      grading.json
      timing.json
  benchmark.json
  benchmark.md
~~~

Keep the `eval-` prefix and store the descriptive `eval_name`, prompt and ID in `eval_metadata.json`. Allow a descriptive suffix on the directory. Each configuration directory is a single run by default. For repeated runs, put the same files and `outputs/` under each `run-N/`. Keep compatibility with the existing `runs/eval-*/` wrapper and custom configuration names. Preserve the expectation fields `text`, `passed` and `evidence`.

- Read each run once. Assign run number 1 to a flat run. Ignore auxiliary directories such as inputs. Reject competing flat and numbered data for the same configuration or competing root and legacy trees with a diagnostic identifying the conflict.
- Before replacing either report, reject an empty workspace or a discovered run with missing, malformed or unusable grading. A run with outputs but no grade counts as incomplete. Require a grading summary with numeric pass rate in the range 0 to 1 and consistent pass, fail and total counts. A failed validation returns a nonzero status naming the affected path and preserves prior reports. The viewer can still review ungraded outputs independently.
- Resolve metadata from the run, then enclosing configuration, then its evaluation directory, stopping at that boundary. Preserve existing run IDs and match prior feedback and outputs for the same layout. Keep the benchmark and the review page associated with the same iteration.
- Carry the evaluation ID and descriptive name into each benchmark run. Keep `configuration`, `run_number` and the nested `result` fields in the schema and examples. For the documented pair, show `with_skill` first. Subtract `without_skill` for a new skill or `old_skill` for an improvement. A candidate pass rate of 0.75 against 0.50 must yield `+0.25` for either baseline. Use that order in JSON, Markdown and the viewer. Preserve other named configurations and label comparison operands explicitly. Omit a comparative delta when there is no baseline.
- Derive `runs_per_configuration` from observed repetitions per evaluation and configuration. For unequal counts, omit the uniform number and enumerate actual counts in the report. Preserve the run list so readers can reproduce those counts. Avoid the current constant of three.
- Read duration and token counts independently. A grading duration of 4 seconds, `timing.json.total_tokens` of 800 and `execution_metrics.output_chars` of 120 must yield 4 seconds and 800 tokens. Keep measured zeroes. Use the sibling timing record when grading lacks duration. Omit missing values from individual runs, disclose how many observations contributed to each statistic and omit a metric's delta if either side has no measurements. Never substitute output characters for tokens.

### Commands and prerequisites

Run the module commands from the installed `skill-creator` directory. Align help, docstrings, examples and the [environment guide](../../../skills/skill-creator/references/environments.md) with these entry points.

- `python -m scripts.aggregate_benchmark <iteration> --skill-name <name>` writes both reports in that iteration.
- `python eval-viewer/generate_review.py <iteration> --benchmark <iteration>/benchmark.json --previous-workspace <previous-iteration> --static <output.html>` takes a directory for earlier feedback. Omit the previous workspace on the first iteration. Remove the obsolete `--previous-feedback` example.
- `python -m scripts.package_skill <skill-directory> [output-directory]` replaces the stale `utils/` examples in the [packager](../../../skills/skill-creator/scripts/package_skill.py). Packaging imports the [validator](../../../skills/skill-creator/scripts/quick_validate.py) and needs PyYAML plus a writable destination. Distinguish that runtime dependency from the `present_files` condition for the skill's delivery step. Update the skills guide's dependency and write descriptions.

### Imported materials

Follow the [upstream review procedure](../../../CONTRIBUTING.md#review-an-upstream-update). Record the source revision, local adaptations and applicable change notices. Remove only newly adapted files from the [byte-identical manifest](../../../tests/data/upstream-identical.tsv). The affected entries are onboarding, the aggregator and the packager. Keep unrelated hashes, license files, the viewer template and the validator intact. Preserve the viewer's embedded-data escaping and request checks. Reconcile the individual notice list and its count in both places in the references guide after editing the imported materials.

## Retire obsolete guidance without losing evidence

- Mark the [completed review design](2026-12-11-sdd-agent-reviews-design.md) and [supporting research](../../research/2026-12-11-agent-review-patterns.md) as historical records of the delivered change. Link readers to the charter, subagent guide and recorded checks. Preserve the decisions, citations and paths. Leave the seven frozen files and their eight flagged historical references untouched. Check links from maintained pages into the archive.
- Consolidate the repeated Git guard observations for `e2ee96a` and `3ba15c3`. Remove redundant self-links. Preserve distinct fixture conditions, versions, outcomes and limitations. Condense the [release records](../../verification.md#releases) to dates, revisions, actual checks, CI and attestation evidence, and exceptions. Link once to the publication procedure and retain access to the [original detail](https://github.com/felipe3246/gonzales-skills-harness/blob/001663babb6bc58c8a9e51f1b801755fce9c809c/docs/verification.md#releases). Preserve older counts and test totals with their original revisions. Add only checks that actually ran.
- Move pre-1.0 `CONTEXT.md` and `CONTEXT-MAP.md` migration instructions from the normal skills workflow into a legacy migration section in the installer guide. Keep a short pointer at the old heading. Only rename files created under the old glossary convention. Preserve the per-directory rename to `GLOSSARY.md`, the optional rename to `GLOSSARY-MAP.md` and the map link updates. Check for an existing destination before any rename.
- Check the shipped inventory and remove the unrelated standalone Anthropic catalog section covering `claude-api`, `docx`, `pdf`, `pptx` and `xlsx`. Retain all credits, license notices, pins and unresolved terms relevant to bundled or recommended material.

## Acceptance evidence

| Area | Evidence required for completion |
|---|---|
| Project instructions | Compare the root rule index with the paths and globs read by the [existing rule parser](../../../scripts/sync_project_configs.py). A missing link or pattern must identify the rule and the omitted path. Cover `AGENTS.md`, `TEAMS.md` and `skills/*/agents/openai.yaml`. Rewording the descriptions must still pass. Verify both reporting links, regenerate projections and run the sync check. |
| Prevention in practice | Walk through a change only to hook cleanup, an invocation change only in `agents/openai.yaml`, a change only to the benchmark reader and a renamed heading. Starting at the root map, identify the affected guides and checks for each. Demonstrate that the documented example catches an empty benchmark and that a missing anchor fails the link check. Confirm an unrelated internal edit requires no documentation churn. |
| Documentation coverage | Extend [documentation tests](../../../tests/test_docs.py) beyond the top-level guides to maintained tracked Markdown, including nested research, specs, rules, prompts, skills and references. Exercise heading fragments, duplicate headings, punctuation and code examples. A deliberately broken fragment must report its source and target. Retain skill path-containment checks. Exclude generated copies, linked trees, local drafts and frozen sources. Check generated content separately. Require zero broken active internal links. |
| Guide parity | Review each affected entry point against its owner above. Check release labels against the two revisions, CLI messages against real help and dry runs, the authorization rule across instructions, and authoring limits against the tested constants. Verify the README line limit and that pointers resolve in a clean checkout. Check changed external references on demand and report any inconclusive result separately. |
| Ownership and recovery | Reuse or extend [hook](../../../tests/test_hooks.py), [agent installation](../../../tests/test_install_agents.py) and [setup](../../../tests/test_setup.py) fixtures. Cover partial and final uninstall, alternate homes and script paths, unreadable files, foreign data, retained registrations, rollback after later edits, collisions and successful retry. Inspect file contents and exit codes. Simulate default-home eligibility inside the fixture. |
| Evaluation | Build temporary flat, numbered and legacy workspaces. Run the documented commands and inspect both reports and the static viewer's embedded data. Assert two runs for a single pair, correct prompt, outputs, previous feedback, baseline direction, counts, time and tokens. Cover both baselines, uneven repetitions, missing and zero measurements, empty and mixed layouts and invalid grading. Failure must preserve existing reports. Keep [viewer safety tests](../../../tests/test_skill_creator_viewer.py) passing. |
| Packaging | Check the usage text and imports. Run the module against a small valid fixture in an environment with PyYAML and inspect the resulting `.skill` archive. Keep the standard-library suite runnable without PyYAML. Exercise viewer help and static generation without a browser, real evaluations or a live server. |
| Historical material | Follow the retained links and compare the condensed records with the reviewed revision. Account for every distinct result, migration safeguard and applicable notice. Verify the frozen archive and pre-existing local drafts have no edits. |

Run the [repository checks](../../../CONTRIBUTING.md#run-the-checks) on the resulting checkout. Include `python3 -B -m unittest discover -s tests`, `python3 -B scripts/sync_project_configs.py --check`, `/bin/bash -n setup.sh` and `./setup.sh --all --dry-run` in a disposable test profile. Exercise the plugin preview there too. Run `python3 -B .github/scripts/check_upstream.py` for the modified distributions and account for the manifest delta. Never target a real user profile. Remove temporary fixtures after verification.

The implementation report must connect each finding to its correction and evidence, distinguish executed checks from unverified claims and identify any remaining failure. A passing pre-existing suite alone cannot close the review.
