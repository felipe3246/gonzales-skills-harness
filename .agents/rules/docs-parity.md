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
- Commit hashes of a run, tested client versions and run logs go only in
  `docs/verification.md`. Every other page uses a state word, plus Pending
  when something is missing, and a link to it.
- Describe support per client: Claude Code, Codex, Kiro and Google Antigravity.
- For every row of the matrix in `docs/verification.md` and every client, say
  which of **discovery** (the client finds the file), **activation** (it
  loads it when expected) and **effect** (observed behavior change) is
  Observed, Installed, Documented or Pending. A cell about a feature the
  client does not have carries a sentence and no state word; a fact read in
  a client's source code carries the file path and no state word.
- Never write Observed without a client session that showed it. Anything that
  needs an authenticated or interactive session stays listed as Pending in
  `docs/verification.md`.
- Name documented limitations explicitly (for example, Codex has no glob-scoped
  rules; Antigravity `globs` is one comma-separated string).
- Keep counts, paths and commands in sync with `setup.sh` and the tests.
- Use the vocabulary in `CONTRIBUTING.md`.
- `docs/archive/` is frozen history: do not update it.
