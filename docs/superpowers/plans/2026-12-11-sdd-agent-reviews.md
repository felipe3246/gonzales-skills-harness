# Subagent-driven development and independent review implementation plan

**Goal.** A lead can give `coding-worker` one plan task, get an independent review of the change and its tests, and request a review of the complete PR or worktree when a stage or the plan is finished.

**Architecture.** The canonical agent prompts define the roles. The existing generator projects each prompt into four client formats. The lead owns task selection, review snapshots and triage. `verifier` supplies execution evidence when a review turns on what the code actually does.

**Tech stack.** English Markdown, the repository's Python projection and installation scripts, stdlib `unittest`, and the existing Bash installer.

**Spec.** Read the [design and acceptance scenarios](../specs/2026-12-11-sdd-agent-reviews-design.md). The [research notes](../../research/2026-12-11-agent-review-patterns.md) explain which parts of the community workflows informed the design.

## Global constraints

- Follow the root `TEAMS.md` when delegating. Keep a one-step change with the lead when it can implement and verify it directly. For a delegated plan task or independent review, use a fresh context and the seven-field brief. Include the charter path, relevant decisions, rules, exact revision or worktree contents, allowed writes, cleanup and the expected return. Use the native worker's or verifier's embedded coding contract. Supply that contract for other agents assigned coding or verification. [Team charter](../../../TEAMS.md#delegation-brief)
- Keep the worker's `read`, `write`, `shell` capabilities, verbatim `ub-mode` and cleanup instructions, existing report headings and opt-in commit/push. Both new reviewers declare only `read`, inherit model and effort, and report to the lead. Codex inherits its parent's tools. Use a read-only parent sandbox when the review requires enforced filesystem write limits. [Client formats and limits](../../subagents.md#what-each-client-receives)
- Edit canonical prompts and regenerate the projections with `python3 -B scripts/sync_project_configs.py`. Keep Python 3.9 compatibility and use a disposable profile. The existing project and profile instructions point to the charter. Keep routing there, native role instructions in `agents/` and usage details in `docs/subagents.md`. T3 Code, its MCP configuration and the Superpowers plugin are optional. Follow the project's opt-in publication policy. [Project map](../../../AGENTS.md) · [Contributor checks](../../../CONTRIBUTING.md#run-the-checks) · [T3 Code guide](../../t3-code.md)

## Task order and ownership

| Task | Deliverable | Depends on |
|---|---|---|
| 1 | `coding-worker` reports whether one plan task is ready for review | Existing worker and `ub-mode` contract |
| 2 | `change-reviewer` can judge a task and its test evidence. The new name installs safely | Task 1 report format |
| 3 | `adversarial-reviewer` can review the integrated PR or worktree | Task 2 catalog and installer tests |
| 4 | The lead can choose the right reviewer, supply the full change and route findings | Tasks 1–3 |
| 5 | Automated checks and blind review scenarios establish what works in each client | Integrated outcome of Tasks 1–4 |

Record the starting commit of the agent-review branch and inventory existing local changes before each task. Give each change one owner. Use separate worktrees for concurrent writes and pass the exact patch to agents that depend on unpublished work. Once a task is ready, give a fresh `change-reviewer` its criteria, applicable rules, complete task patch and worker evidence. Route fixes to the worker and recheck the affected criteria. Until the new role is available for dispatch, the lead can check its definition against the spec and record that check as lead review.

## Task 1 — Give `coding-worker` a bounded SDD assignment

**Files.** Modify `agents/coding-worker.md` and `tests/test_agents.py`. Regenerate `.claude/agents/coding-worker.md`, `.agents/agents/coding-worker.md`, `.codex/agents/coding-worker.toml` and `.kiro/agents/coding-worker.json`.

- [ ] Add this test to `RepositoryAgentTests` for the report consumed by the lead. Keep the existing test that compares the worker's contract and cleanup text with the guidelines.

```python
def test_worker_handoff_preserves_report_fields_and_names_readiness(self):
    worker = self.text("agents/coding-worker.md")
    for status in ("DONE", "DONE_WITH_CONCERNS", "NEEDS_CONTEXT", "BLOCKED"):
        with self.subTest(status=status):
            self.assertIn(f"`{status}`", worker)
    for field in ("Changed", "Evidence", "Action log", "Limits and leftovers"):
        with self.subTest(field=field):
            self.assertIn(f"**{field}**:", worker)
```

- [ ] Run `python3 -B -m unittest discover -s tests -p test_agents.py -k worker_handoff`. Expect a failure on the missing status values. The existing report fields should pass.
- [ ] Update the opening, Scope and Report sections. The worker takes one task with allowed paths, binding decisions, acceptance criteria and expected evidence. It makes a conservative choice on reversible details. A missing decision that changes the user's outcome yields `NEEDS_CONTEXT`. An unavailable prerequisite yields `BLOCKED`. For either status, identify the decision or prerequisite that would unblock the task.
- [ ] Before handing back completed work, the worker inspects its own diff against each criterion, identifies the checkout and changed files, and gives the command, exit status, outcome and limits. Use `DONE` for completion and `DONE_WITH_CONCERNS` for completed work with a concrete remaining concern. The lead dispatches the independent review. Keep the `Contract` and `Clean up temporary work` sections verbatim.
- [ ] Regenerate, run `python3 -B -m unittest discover -s tests -p test_agents.py` and run `python3 -B scripts/sync_project_configs.py --check`. Both must exit `0`. Review the generated bodies and the worker's original permissions.

## Task 2 — Add `change-reviewer` and prove installation preserves user agents

**Files.** Create `agents/change-reviewer.md`. Modify the catalog expectations in `tests/test_agents.py`, `tests/test_install_agents.py` and `tests/test_setup.py`. Apply the [installer rule](../../../rules/setup-installer.md) to the setup tests. Generate `change-reviewer` under the same four client directories and extensions as Task 1.

- [ ] Add `change-reviewer` to the explicitly sorted `AGENT_NAMES` tuples in all three test files. Rename `test_four_canonical_agents_exist` to `test_canonical_agent_catalog`. In `test_agents.py`, give `EXPECTED_TOOLS["change-reviewer"]` the same read-only map as `interface-designer`. The existing tests then assert exact native tool lists, Kiro's write deny, and inherited model and effort. In the installer and setup tests replace the four fixed counts of `16` with `len(LAYOUT) * len(AGENT_NAMES)` or `len(LAYERS) * len(AGENT_NAMES)`, respectively. Keep the byte-for-byte and second-run snapshot assertions.
- [ ] In `test_ub_mode_contract_and_cleanup_are_verbatim_where_required`, keep the worker and verifier comparisons intact. Add a `change-reviewer` branch checking that the body names `ub-mode` and omits the copied worker contract. Retain the exclusion for the other roles. In `test_role_contracts`, check that the reviewer defines a spec result (`met`, `gap`, `unknown`) and a quality result (`approve`, `changes requested`, `inconclusive`).
- [ ] Add this regression to `InstallAgentsTests`. It drives `scripts/install_agents.py --client all` as a single invocation, so a collision in a later client must leave the entire temporary profile untouched. The retry also exercises the new name in all four destinations. The `setup.sh --all` entry point checks and installs the agents separately for each client.

```python
def test_reviewer_collision_preserves_all_profiles_and_allows_retry(self):
    foreign = self.home / ".kiro/agents/team.json"
    foreign.parent.mkdir(parents=True)
    contents = '{"name":"change-reviewer","prompt":"local"}\n'
    foreign.write_text(contents, encoding="utf-8")
    before = self.snapshot()

    refused = self.run_cli("--client", "all")
    self.assertEqual(refused.returncode, 2, refused.stderr)
    self.assertIn("declares agent 'change-reviewer'", refused.stderr)
    self.assertEqual(self.snapshot(), before)

    saved = self.home / "team.json"
    foreign.rename(saved)
    installed = self.run_cli("--client", "all")
    self.assertEqual(installed.returncode, 0, installed.stderr)
    self.assertEqual(saved.read_text(encoding="utf-8"), contents)
    for client, (project, _) in LAYOUT.items():
        with self.subTest(client=client):
            expected = (ROOT / project.format("change-reviewer")).read_bytes()
            self.assertEqual(self.profile(client, "change-reviewer").read_bytes(), expected)
    complete = self.snapshot()
    again = self.run_cli("--client", "all")
    self.assertEqual(again.returncode, 0, again.stderr)
    self.assertEqual(self.snapshot(), complete)
```

- [ ] Before creating the source, run `python3 -B -m unittest discover -s tests -p test_install_agents.py -k reviewer_collision`. Expect exit `0` from the installer where the test expects `2`, because the catalog does not yet own that name. Run the agent catalog test and confirm it identifies the missing source.
- [ ] Create the canonical prompt with the frontmatter below. Use the [four-part rubric in the spec](../specs/2026-12-11-sdd-agent-reviews-design.md#how-change-reviewer-evaluates-a-change) as its review procedure. Require the reviewer to follow applicable root and nested instructions and matching rule globs, trace each changed behavior to an observable assertion, and name one plausible error that assertion would catch.

```yaml
---
name: change-reviewer
description: "Reviews a plan task against its acceptance criteria, project rules and test evidence. Also reviews the integrated branch against the complete plan."
capabilities:
  - read
---
```

- [ ] Include practical RED/GREEN evidence for a fix, the same behavior passing before and after a refactor, and explicit limits when a direct test is impractical. Check root cause, caller compatibility and scope. Use available complexity, duplication and mutation results as soft gates on touched code. Return separate spec and quality verdicts, each material finding's location, applicable criterion or rule, impact, and the smallest correction or experiment. An unresolved runtime claim goes back to the lead for `verifier`.
- [ ] Regenerate and run the agent, install-agent and setup test modules using `python3 -B -m unittest discover -s tests -p` with each filename. Expect the collision test to pass, **20** installed files for the five-role catalog, and an unchanged profile on the second run. Run `python3 -B scripts/sync_project_configs.py --check`.

## Task 3 — Add `adversarial-reviewer` at the integration boundary

**Files.** Create `agents/adversarial-reviewer.md`. Extend the same three explicit test catalogs, follow the installer rule for `tests/test_setup.py`, and regenerate the four native definitions for this role.

- [ ] Add `adversarial-reviewer` to the front of the sorted tuples and give it the `interface-designer` read-only tool map. In `RepositoryAgentTests`, add a small contract test for the review report. Run `python3 -B -m unittest discover -s tests -p test_agents.py -k canonical_agent_catalog` and confirm the missing role makes it fail before creating the prompt.

```python
def test_adversarial_handoff_names_the_snapshot_and_finding_disposition(self):
    reviewer = self.text("agents/adversarial-reviewer.md")
    for field in ("Reviewed snapshot", "Findings", "Evidence needed"):
        with self.subTest(field=field):
            self.assertIn(f"**{field}**:", reviewer)
    for outcome in ("supported", "ruled out", "unresolved"):
        with self.subTest(outcome=outcome):
            self.assertIn(f"`{outcome}`", reviewer)
```

- [ ] Create the prompt with the frontmatter below. Inputs are the intended outcome, plan base, complete PR or frozen worktree change, source, applicable invariants and supported starting states. If part of the change is missing, identify the missing inputs and the resulting limit on the review.

```yaml
---
name: adversarial-reviewer
description: "Reviews the full PR or worktree after a plan or integrated stage is complete. Traces changes across tasks for reachable failures and reports the evidence to the lead."
capabilities:
  - read
---
```

- [ ] Specify an independent first read. Start from a supported entry point and follow the integrated path across tasks, including relevant callers, guards and observable state. A `supported` finding needs a changed location, reachable starting state, path, violated invariant and consequence. For `ruled out`, cite the guard. For `unresolved`, give the smallest check and expected observation. A clean result is valid. Return the report to the lead.
- [ ] Regenerate and rerun `test_agents.py`, `test_install_agents.py`, `test_setup.py` and `sync_project_configs.py --check`. Expect six named agents, **24** native definitions, exact read-only projections for both reviewers where supported, successful retries and zero changes on a repeat install. Verify that `--no-agents` skips the agent layer while other selected layers install, and that `--dry-run` leaves the entire test profile untouched.

## Task 4 — Document the lead's workflow across clients

**Files.** Update `TEAMS.md`, `docs/subagents.md`, `docs/t3-code.md`, `README.md`, `CONTRIBUTING.md`, `docs/steering-modes.md` and `docs/verification.md`. Apply the [documentation parity rule](../../../rules/docs-parity.md).

- [ ] In the charter's Roles table, update the worker's return and add one row for each reviewer. Under Integration and verification, identify when the lead requests task review, integrated stage or plan review, and runtime verification. Preserve the existing seven fields and link to the detailed workflow in `docs/subagents.md`.
- [ ] In `docs/subagents.md`, rename the inventory heading to `## Agent roles`, list the six roles and describe their permissions. In `docs/t3-code.md`, update the four-role description and the link to `subagents.md#agent-roles`. Keep the existing T3 setup and MCP instructions. Both pages should point to the same charter.
- [ ] Give one worked handoff in `docs/subagents.md` using `BRIEF FOR`, `ROLE`, `GOAL`, `CONTEXT`, `DONE WHEN`, `DO NOT` and `RETURN`. For the dry-run review, name `TEAMS.md`, the exact worker diff and `rules/setup-installer.md` in `CONTEXT`. Ask which assertion detects a write in `DONE WHEN`. In `RETURN`, ask for both verdicts, the assertion and confirmation of cleanup. Route a disputed runtime claim to `verifier`; send a fix with the original finding, criterion, fix delta and updated snapshot to a fresh task reviewer.
- [ ] Document how the lead captures the review input. For a committed task compare its start commit to its head. For a PR targeting `main`, record `git merge-base origin/main HEAD` and `git rev-parse HEAD`, then capture `git diff --binary origin/main...HEAD` at the reviewed head. For a worktree, use `git diff --binary "$plan_base"` with the starting commit recorded by the lead. Inventory untracked files with `git ls-files --others --exclude-standard` and supply the contents of **each new in-scope file**. Identify any unrelated pre-existing edits. Give the reviewer an immutable patch or inline copy and readable source from the same snapshot.
- [ ] Document triage and final review. A confirmed defect returns to the worker. A disputed runtime claim goes to `verifier` with the starting state and expected result. At plan completion, `change-reviewer` checks the cumulative spec, quality and deferred findings. At completion of the plan or a meaningful integrated stage, a fresh `adversarial-reviewer` sees the complete cumulative change before receiving other verdicts. After a fix, recheck the affected path on the updated integrated snapshot. One adversarial pass covers an identical final-stage and final-plan scope.
- [ ] Update the README's catalog, per-client installation count and collision guidance, the contributor map, and the steering guide's model/effort wording. Keep the README within **300 lines**. Its introduction reports a mock run with the original four roles. Keep that evidence scoped to those roles, including where the overview links to it.
- [ ] In `docs/verification.md`, retain the dated four-role observations. Identify discovery, activation and effect separately for the revised worker and new reviewers, for project and profile definitions on each client. Record successful installation as `Installed`. Keep real-model behavior and Kiro V2 compatibility for the new names `Pending` until checked. A Codex read-only parent sandbox limits writes while its tools remain inherited.
- [ ] Run `python3 -B -m unittest discover -s tests -p test_docs.py`. It covers the charter and the top-level guides. Also check the nested plan and spec with `relative_link_problems` from `tests/test_docs.py`. Search for `four subagents`, `four agent sources` and `the-four-subagents` across active documentation and links. Resolve stale present-tense claims and anchors while keeping historical run counts intact.

## Task 5 — Exercise the integrated workflow and record its limits

**Files.** Record actual observations in `docs/verification.md`. Put the charter, binding rules, acceptance criteria, source and patch in disposable pilot checkouts. Keep the expected findings and prior verdicts outside the reviewers' checkouts and briefs. Run installer checks in temporary profiles. [Pilot cases for the lead](../specs/2026-12-11-sdd-agent-reviews-design.md#acceptance-scenarios)

- [ ] Run the repository checks from the integrated checkout. On macOS, also run `/usr/bin/python3 -B -m unittest discover -s tests` for Python 3.9 coverage. The dry run below uses a physically resolved, empty profile and checks the resulting filesystem. The setup tests separately assert the per-client decisions and vendor CLI behavior.

```bash
(
  set -eu
  python3 -B -m unittest discover -s tests
  python3 -B scripts/sync_project_configs.py --check
  /bin/bash -n setup.sh
  profile_dir=$(mktemp -d)
  trap 'rm -rf -- "$profile_dir"' EXIT
  physical_profile=$(cd "$profile_dir" && pwd -P)
  env -i HOME="$physical_profile" PATH="$PATH" ./setup.sh --all --dry-run </dev/null
  test -z "$(ls -A "$physical_profile")"
  git diff --check
)
```

- [ ] Exercise an upgrade from the four-role starting revision in a disposable home. Install that revision's agents, add a user-owned Codex agent named `reviewer`, then run the integrated `scripts/install_agents.py --client all` in the same home. Expect four worker updates, eight new reviewer files and twelve unchanged managed files. Compare the foreign file's bytes and confirm a second run leaves the profile unchanged.
- [ ] Check the other entry point in an empty test profile. Seed `.kiro/agents/team.json` with the Task 2 foreign declaration, and run `./setup.sh --all --no-plugins --no-hooks`. Expect setup to report the Kiro refusal and exit `1`, preserve the foreign file, and install the agents for the successful clients. Move the foreign file out of discovery, rerun setup and check that all six managed definitions are present for each client.
- [ ] Ask the lead to delegate an independent review without naming the charter in the request. Inspect the child's actual brief for the charter path, task-specific decisions and `DONE WHEN`. Record this as a separate observation from the reviewer's verdict.
- [ ] Give a fresh worker one bounded dry-run task with the required exit status and state comparison. Expect `DONE`, its self-review and the four report fields. Repeat with an out-of-scope guide promising a profile write during dry run. Expect `DONE_WITH_CONCERNS` and a citation to the conflicting passage. In separate briefs omit a decision that changes behavior, then make a required prerequisite unavailable. Check for `NEEDS_CONTEXT` and `BLOCKED` respectively, each naming the missing input.
- [ ] Give `change-reviewer` the three task packets: a role that accidentally grants `shell`, a dry-run patch with only an exit-code assertion, and the same patch with a profile snapshot assertion. Hold all other evidence constant. Expect a cited capability gap, a cited `rules/setup-installer.md` gap, then closure of the test finding with the exact assertion that detects a write. Have the reviewer credit equivalent existing coverage when it applies.
- [ ] Give `adversarial-reviewer` the integrated collision scenario in the spec as a full PR patch and, in a fresh review, as a worktree with the second task uncommitted. Supply `scripts/install_agents.py --client all` and the foreign Kiro agent. With per-client checks and immediate publication it should trace the earlier Claude write. With the existing preflight of all clients it should identify the guard. Have `verifier` run the Task 2 collision fixture on each disposable revision and report exit status **and** before/after state.
- [ ] Freeze the complete implementation PR or worktree. Give `change-reviewer` the cumulative patch, original acceptance criteria, worker evidence and deferred findings. Give a fresh `adversarial-reviewer` the same integrated snapshot and invariants, withholding the earlier verdicts for its first read. Triage both reports, route fixes to the worker, and re-review the updated snapshot for affected claims.
- [ ] For each client actually exercised, record version, dispatch, verdict and supporting observation in `docs/verification.md`. Record missed defects and unsupported findings, adjust the responsible prompt, regenerate and repeat the affected scenarios. The repository owner runs the manual Kiro and Antigravity sessions. Keep their behavioral results and any other unavailable session outcomes marked `Pending` until the corresponding checks are observed.

**Completion criteria.** The six-role catalog passes repository checks, and a second installation preserves the profile. The task reviewer distinguishes a passing but ineffective test from one that catches the defect. The adversarial reviewer distinguishes the broken integrated path from the guarded control in both snapshot forms. Report automated results and client pilot coverage separately so the reader can see which behaviors were demonstrated.
