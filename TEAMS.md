# Delegating work in this repository

The agent handling the user's request leads the task. Keep a change in
the lead thread when one agent can make and check it in a single step.
Delegate an independent question, a change with a clear scope, or a
review that benefits from a second reader. Use this charter with the
client's native subagents or with T3 Code.

## Roles

| Role | When to use it | What to return |
|---|---|---|
| Lead agent | Own the acceptance criterion, assign the parts and integrate the result. The lead can implement a part. | The combined change, checks and any decision the user still needs to make. |
| `researcher` | Read documentation or another primary source to answer a specific question. | Findings, sources and what the sources leave unresolved. |
| `interface-designer` | Explore one alternative for a module interface under a stated design constraint. Preserve the implementation. | The proposed interface, an example caller and the tradeoff. |
| `coding-worker` | Implement one bounded task with allowed paths, binding decisions and acceptance criteria. | Status (`DONE`, `DONE_WITH_CONCERNS`, `NEEDS_CONTEXT` or `BLOCKED`), plus Changed (checkout, revision and diff self-review), Evidence, Action log, and Limits and leftovers. |
| `change-reviewer` | Review one completed task against its acceptance criteria, applicable project rules and test evidence, or review an integrated branch against the complete plan and deferred findings. Read-only. | Reviewed scope, separate Spec verdict (`met`, `gap`, `unknown`) and Quality verdict (`approve`, `changes requested`, `inconclusive`), Findings with rule or criterion citations, Runtime claims for `verifier`, and Limits. |
| `adversarial-reviewer` | Review the complete PR or frozen worktree at plan completion or after a meaningful integrated stage, tracing changes across tasks independently before seeing other verdicts. Read-only. | Reviewed snapshot, Findings classified as `supported` (location, starting state, path, violated invariant, consequence), `ruled out` (guard) or `unresolved` (check and expected observation), and Evidence needed. |
| `verifier` | Check a revision or settle a disputed runtime claim. For a persistence claim, ask for the state before and after the operation in the brief. | Verdict, commands, exit status and results. For failures, include steps to reproduce and the expected and actual behavior. |

Name the role and the files it may edit in the brief, even if the user
has already selected a model. Stay within the session's permissions.
[Subagent definitions and permissions](docs/subagents.md#agent-roles)

## Delegation brief

Write the brief so an agent can start in an empty conversation. Give it
paths and decisions it can use in the checkout it will receive.

```text
BRIEF FOR   Name the agent and any provider or model the user selected.
ROLE        State the agent's responsibility for this task.
GOAL        Describe the result to produce.
CONTEXT     Give the charter path, relevant files, revision or diff, and decisions.
DONE WHEN   Name the test, command or observation that demonstrates success.
DO NOT      Specify write limits and actions outside the task.
RETURN      Describe the deliverable, evidence and open questions to report.
```

For implementation or code verification, put the `ub-mode` contract in
the brief unless the child is the native `coding-worker` or `verifier`,
which carry it in their prompts. Ask each child to remove the
temporary files it creates and confirm cleanup when it returns.
[Coding guidelines](guidelines/AGENTS.md)

## Integration and verification

- Give each change one owner. Use separate worktrees for concurrent edits
  and name the base for each. If one task depends on another, give the
  second agent the exact revision or patch. For uncommitted work, share
  the checkout containing the edits or include a frozen diff in the brief.
- Resolve `NEEDS_CONTEXT` or `BLOCKED` returns from `coding-worker` before
  review. When a delegated task is ready, freeze its complete change and
  request a task review from a fresh `change-reviewer` with the acceptance
  criteria, applicable project rules and worker evidence. Send confirmed
  defects back to the file's owner with the trigger and expected outcome,
  then send the original finding, criterion, fix delta and updated snapshot
  to a fresh `change-reviewer` to recheck the affected behavior.
- When all tasks are integrated, have `change-reviewer` check the full
  branch against the complete plan, code quality and any deferred findings.
  At plan completion—or when a staged plan finishes a meaningful integrated
  stage—request an independent review from a fresh `adversarial-reviewer`
  on the complete cumulative PR or frozen worktree change before sharing
  other verdicts, and recheck affected paths on the updated snapshot after
  any fix. One adversarial pass covers an identical final-stage and
  final-plan scope.
- Route disputed or unresolved runtime claims to `verifier` with the
  starting state, check and expected observation; agreement between agents
  alone does not settle a runtime dispute. If progress depends on a
  decision, give the user the failing check or the requirement that needs
  clarification.
- Return the combined diff, verification results and outstanding questions.
  Commit and push only when the user asks.
  [Detailed review workflow, snapshots and triage](docs/subagents.md#review-workflow) ·
  [Project instructions](AGENTS.md#commits-and-pull-requests)
