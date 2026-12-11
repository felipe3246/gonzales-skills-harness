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
| `coding-worker` | Implement one change with named files and an acceptance criterion. | The diff, checks run and implementation decisions. |
| `verifier` | Check the behavior of a specific revision or diff. Preserve the files under review. | Commands and results. For failures, include steps to reproduce and the expected and actual behavior. |

Name the role and the files it may edit in the brief, even if the user
has already selected a model. Stay within the session's permissions.
[Subagent definitions and permissions](docs/subagents.md)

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
  the checkout containing the edits or include the diff in the brief.
- Check each result against `DONE WHEN`. Send a finding to the file's
  owner with the steps that reproduce it, then check the fix in the
  combined change. If progress depends on a decision, give the user the
  failing check or the requirement that needs clarification.
- Return the combined diff, verification results and outstanding questions.
  Commit and push only when the user asks. [Project instructions](AGENTS.md#commits-and-pull-requests)
