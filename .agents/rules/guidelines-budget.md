---
trigger: glob
description: "Editing the shared global guidelines (size budget and multi-harness portability)."
globs: "guidelines/AGENTS.md"
---

<!-- Generated from rules/guidelines-budget.md by scripts/sync_project_configs.py. Edit the source and re-run the script. -->

# Global guidelines budget (`guidelines/AGENTS.md`)

- This file is installed into every client's user scope (Claude rules, Codex
  `~/.codex/AGENTS.md`, Kiro steering, Antigravity `~/.gemini/AGENTS.md`), so it
  is paid for in every session of every project.
- Target under 120 lines and far below Codex's 32 KiB `AGENTS.md` limit. Move
  procedures into skills; keep only always-on behavior here.
- Stay client-neutral: no tool names, paths or syntax that only one harness
  understands, unless the line says which client it applies to.
- Kiro documents that it loads nested `AGENTS.md` files anywhere in the
  workspace as always-included steering. Opening this repository in Kiro may
  therefore load this file twice (workspace + `~/.kiro/steering`); keep that in
  mind before growing it, and record real-session findings in `docs/verification.md`.
