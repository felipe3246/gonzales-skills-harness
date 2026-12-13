---
trigger: glob
description: "Editing README or docs that describe client support (honest per-client parity)."
globs: "README.md, CONTRIBUTING.md, SECURITY.md, docs/**, hooks/README.md"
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
  When a harness behaves unexpectedly, report the command, expected behavior
  and actual result through the repository's issue tracker.
- Name documented limitations explicitly (for example, Codex has no glob-scoped
  rules; Antigravity `globs` is one comma-separated string).
- Keep counts, paths and commands in sync with `setup.sh` and the tests.
- Use the vocabulary in `CONTRIBUTING.md` and each client's default interface.
- `docs/archive/` is frozen history: do not update it.
