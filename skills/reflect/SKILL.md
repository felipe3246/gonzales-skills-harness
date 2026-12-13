---
name: reflect
description: Review recent work for repeated friction and propose the smallest steering change, choosing among root or folder instructions, a path-scoped rule, a skill, a subagent, a hook or permission, an output style, an appended system prompt, or no change. Manual only; proposes and waits for approval.
argument-hint: "[workflow or area to focus on]"
disable-model-invocation: true
---

# Reflect

Look back over recent work, find friction that keeps coming back, and propose
the **smallest steering change** that removes it — or no change. Reflect only
proposes. **Nothing is written until the user approves each change.**

Method based on Anthropic's [Steering Claude Code: when to use CLAUDE.md,
skills, hooks, and subagents](https://claude.com/blog/steering-claude-code-skills-hooks-rules-subagents-and-more)
(June 18, 2026), adapted for `AGENTS.md`, Claude Code, Codex, Kiro and
Antigravity.

## Contract

- Run only when the user explicitly selects this skill, for example with
  `/reflect` in Claude Code or `$reflect` in Codex. The user can append a
  workflow or area to focus on. Otherwise, review recent work broadly.
- Evidence first: prefer recent, repeated, user-visible friction over one-off
  incidents. Two or more occurrences with stable inputs, a clear output and a
  clear stopping condition make a strong candidate.
- Inventory what already exists before proposing anything new; extend an
  existing asset instead of creating a near-duplicate.
- Pick the least powerful form that solves the problem. "No change" is a
  successful result when the evidence is weak.
- Propose, then stop. Apply only the changes the user approves, as narrow
  edits that preserve their existing settings. Never change prompts, rules,
  skills, agents, hooks, permissions or configuration silently.

## 1. Gather evidence

In this order, within privacy limits (no unrelated personal files,
credentials, private messages or external accounts unless the user asks):

1. The current conversation and the user's explicit instructions.
2. Project guidance: root and folder `AGENTS.md` (or `CLAUDE.md`), project
   rules, notes, checkpoints and task logs.
3. Existing skills, subagents, hooks, permissions and client settings, in the
   project and in the user scope.
4. Session logs or transcripts the client keeps, when they are safe to read.
5. External documentation only to confirm a third-party behavior a proposal
   depends on.

## 2. Find and score candidates

Look for: the same command sequence across sessions; the same review, setup,
release or debugging request; the same rule re-explained; the same research
repeated; failures caused by a missing instruction, tool or guardrail.

Score each candidate on **frequency**, **cost** (time, context, attention),
**risk** (what inconsistent execution breaks), **stability** (predictable
inputs and output) and **coverage** (an existing asset already handles it).
Recommend a change only when confidence is high.

## 3. Choose the form (seven choices, plus no change)

Choose **No change** (row 8) first for insufficient evidence or a workflow
already covered by an effective mechanism. For a remaining gap, use rows 1–7
to match the required trigger, scope and duration. When several forms fit,
prefer the narrowest scope that delivers the required behavior.

| # | Ask | Form | Holds |
|---|---|---|---|
| 1 | Must it happen every time, or must it never happen? | **Hook** (automation, block) or **permission** rule | Formatters, validators, forbidden commands. Deterministic: runs without the model deciding. Organization-wide enforcement belongs in managed settings. |
| 2 | Is it a fact or convention needed in every session? | **Root `AGENTS.md`** (or `CLAUDE.md`); a folder-level file for conventions of one subdirectory | Build and test commands, layout, team norms. Keep it lean; every line is paid in every session. |
| 3 | Does it apply only to some files that cut across folders? | **Rule with a path scope** (`paths:` / `globs:` / `fileMatch`) | A standard for `setup.sh`, docs or one language. Loads only when a matching file is touched. |
| 4 | Is it a multi-step procedure the user wants to watch and steer? | **Skill** | Release checklists, review processes, runbooks. Description loads up front; the body loads on use. |
| 5 | Is it a side task whose intermediate output nobody will reread? | **Subagent** | Research across many files, verification in a clean context, parallel work. Only the final report returns. |
| 6 | Is it a lasting change of role or posture for whole sessions? | **Output style** | A teaching or non-engineering role. Prefer a built-in style first; a custom style that replaces the default prompt must keep the coding instructions (`keep-coding-instructions: true`) or it drops habits such as running tests. Use sparingly. |
| 7 | Is it an additive instruction for one invocation only? | **Appended system prompt** (`--append-system-prompt`) | Unattended or CI runs, one-off formatting or domain notes. Not persisted; adherence drops as appended instructions pile up or conflict. |
| 8 | Is the workflow already covered, or is the evidence weak, ambiguous or too sensitive to use? | **No change** | Identify the existing coverage or the evidence needed to act. |

Also decide the **scope**: a personal preference goes in the user scope; a
team policy goes in the project.

**Check the target client.** In the repository that ships this skill, consult
the relevant guide in `docs/`, the project rules in `rules/` and the recorded
checks in `docs/verification.md`. In other projects, rely on local evidence
and capabilities observed in the active client, and check its official
documentation when support is uncertain. For example, `gonzales-skills-harness`
uses a pointer in `AGENTS.md` for file-specific guidance in Codex. Output
styles and `--append-system-prompt` are Claude Code options. Keep a one-off
instruction in the task request when the client lacks an equivalent flag.

## 4. Check the five anti-patterns

The examples illustrate choices made in `gonzales-skills-harness`, the
repository that ships this skill. Check the active project for its own evidence.

1. **Automation written as prose.** "Always run X after Y" in instructions
   relies on the model remembering. Example: `skills/drawio` tells the model
   to run `scripts/validate-drawio.sh`; the deterministic version is the
   `PostToolUse` hook `hooks/scripts/validate_diagram_output.py` (installed
   with `hooks/install_hooks.py`).
2. **A prohibition that lives only in a prompt.** "Never do X" can fail under
   pressure, in long sessions or under prompt injection. Example: no AI
   `Co-Authored-By:` trailer and no push to `main` are written in
   `AGENTS.md`; `hooks/scripts/guard_git_policy.py` is what blocks the
   trailer and stops the push once its hook is installed.
3. **A long procedure in the root file.** A runbook in `AGENTS.md` is paid
   for in every session. Example: the harness's root `AGENTS.md` stays a
   short index; procedures live in skills such as `verification-planning`
   and `ub-mode`.
4. **A file-specific rule without a path scope.** Example: the Bash 3.2
   installer rules live in `rules/setup-installer.md` with `globs` for
   `setup.sh` and `tests/test_setup.py`, not in the always-loaded root file
   (Codex, without glob rules, gets a short pointer instead).
5. **A personal preference committed as team policy.** Example: the harness
   ignores `CLAUDE.md` in Git because it holds personal instructions. Its
   installer puts the shared guidelines in each user's own scope.

## 5. Propose, then wait

A named topic or file sets the focus of the review. Apply only changes the
user explicitly asked you to apply. Present any other proposals and wait
for approval.

```text
Findings
- <workflow>: evidence (where, how often), confidence, chosen form and why
  the smaller forms do not fit.

Recommended changes
- <file or setting, scope>: one-line purpose; anti-pattern it avoids.

Skipped
- <candidate>: why it is not worth a change now.

Needs more evidence
- <candidate>: what would make it actionable.

Apply which of the recommended changes?
```

If nothing qualifies, say: "No strong repeated workflow found. I would not
add or change any steering yet."

After the user approves, apply only the approved items, verify them with the
project's own checks, and say which clients need a new session to pick up the
change.

## Guardrails

- Do not manufacture assets to justify the review, and do not create
  overlapping skills, rules or agents.
- Do not add broad instructions that make agents more eager, expensive or
  invasive without a clear benefit.
- Do not overfit to one session unless the user asks for that exact workflow.
- Do not copy private or sensitive material into generated assets.
