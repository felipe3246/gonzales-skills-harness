---
trigger: glob
description: "Editing README or docs that describe client support (honest per-client parity)."
globs: "README.md, docs/**"
---

<!-- Generated from rules/docs-parity.md by scripts/sync_project_configs.py. Edit the source and re-run the script. -->

# Documentation parity

- Describe support per client: Claude Code, Codex, Kiro and Google Antigravity.
- For every layer (root instructions, rules, skills, agents, hooks) separate
  three claims in `docs/verification.md`: **discovery** (the client finds the
  file), **activation** (it loads it when expected) and **verified effect**
  (observed behavior change).
- Never mark a layer as supported without observable evidence. Anything that
  needs an authenticated or interactive session stays listed as Pending in
  `docs/verification.md`.
- Name documented limitations explicitly (for example, Codex has no glob-scoped
  rules; Antigravity `globs` is one comma-separated string).
- Keep counts, paths and commands in sync with `setup.sh` and the tests.
