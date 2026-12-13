---
trigger: glob
description: "Editing docs, project map or team charter, or checking documentation impact of behavior changes."
globs: "README.md, CONTRIBUTING.md, SECURITY.md, AGENTS.md, TEAMS.md, docs/**, hooks/README.md"
---

<!-- Generated from rules/docs-parity.md by scripts/sync_project_configs.py. Edit the source and re-run the script. -->

# Documentation parity

- `README.md` is the front door and stays at or under 300 lines
  (`tests/test_docs.py` checks it).
- Each part (skills, guidelines, subagents, hooks, plugins) has one page in
  `docs/`; `hooks/README.md` is the technical reference for hooks.
- Guides describe how to use each client. Cite vendor documentation for
  client behavior and link to a recorded check when it helps the reader.
- In `docs/verification.md`, record checks that ran, the inputs they used
  and what they measured. An installer test can verify bytes on disk. A
  client request can show which prompt and tools it received. Identify a
  mock API when it supplied the reply.
- Keep verification results in prose or concise command/result lists.
  Omit support badges, manual-validation queues and per-pilot verdict tables.
- Name documented limitations explicitly (for example, Codex has no glob-scoped
  rules; Antigravity `globs` is one comma-separated string).
- Keep counts, paths and commands in sync with `setup.sh` and the tests.
- Use the vocabulary in `CONTRIBUTING.md` and each client's default interface.
- `docs/archive/` is frozen history: do not update it.

## Impact checks

Apply the relevant entries to the change. An internal adjustment with no
effect on published behavior or guidance needs no unrelated documentation
edits.

- **Installer, hooks and agents.** Trace an option, default, path, installed
  role or recovery behavior through the command's help and messages,
  `README.md` and the owning guide. Check the applicable success and failure
  paths in a disposable profile. Distinguish the checked-out revision from
  the supported release.
- **Skills and distributed scripts.** Trace a change in invocation,
  dependency, input layout, output or side effect through the skill, its
  references, the consuming command and `docs/skills.md`. Exercise the
  documented example with a small fixture and inspect the result. Check
  attribution when adapting imported files.
- **Instructions and limits.** Compare a changed policy with `AGENTS.md`,
  `TEAMS.md`, the applicable rule, affected prompts and tests. Use links for
  repeated details. Regenerate affected projections from canonical sources.
- **Renamed or retired material.** Search for incoming paths, heading
  fragments and prose references, including CLI messages. Update callers,
  preserve unique evidence and keep frozen history (`docs/archive/`) intact.
  Record new observations only after running the check. Add a regression test
  for a reproducible failure where practical.

## Reporting unresolved problems

- Fix and verify in-scope failures.
- For a remaining blocker, unexpected harness behavior or a finding outside
  scope, report it to the user first with the affected file or command,
  revision, relevant client version, minimal reproduction, expected and
  actual results, and impact. Identify the specific missing evidence when
  reproduction is inconclusive.
- Opening an issue is optional; publish or send any report externally only
  when the user authorizes it. Direct ordinary reports to `CONTRIBUTING.md`
  (`## Issues and pull requests`) and suspected vulnerabilities, unsafe
  bundled instructions or exposed secrets to `SECURITY.md`
  (`## Report privately`). Redact sensitive inputs and keep details of
  security findings out of public issues and verification records.
