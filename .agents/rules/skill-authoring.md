---
trigger: glob
description: "Authoring or editing a skill (SKILL.md payload budget, description, references, invocation policy)."
globs: "skills/*/SKILL.md, skills/*/agents/openai.yaml"
---

<!-- Generated from rules/skill-authoring.md by scripts/sync_project_configs.py. Edit the source and re-run the script. -->

# Skill authoring

- Keep the `SKILL.md` body (after the closing `---`) at or under 24,000 UTF-8
  bytes; Antigravity's `--strict` validator rejects larger bodies.
- Put the essential instructions at the top. After compaction Claude Code keeps
  roughly the first 5,000 tokens of each invoked skill and 25,000 tokens across
  all skills, so anything critical buried deep in the body can be dropped.
- Frontmatter `name` must equal the folder name; `description` stays concise
  (what it does + when to use it) because every client loads it eagerly.
- Move long tables, catalogs and examples into `references/` (or `scripts/`) and
  link them with relative Markdown links that resolve inside the skill folder.
- `disable-model-invocation: true` in `SKILL.md` and
  `policy.allow_implicit_invocation: false` in `agents/openai.yaml` must agree;
  change both together.
- `skills/skill-creator/scripts/quick_validate.py` allows only the upstream
  Agent Skills keys (`name`, `description`, `license`, `allowed-tools`,
  `metadata`, `compatibility`), while existing skills also use `argument-hint`
  and `disable-model-invocation`. Before introducing any further frontmatter
  keys (such as `hooks`), check and align that validator explicitly.
- Edit only `skills/`; `.claude/skills/`, `.agents/skills/` and `.kiro/skills/`
  are symlinks. Verify with `python3 -m unittest tests.test_skill_payloads`.
- When you add, remove or rename a skill, or change what its description
  says, update its row in the `## Skills` catalog and the count in
  `## What you get` in `README.md`, its rows in `docs/skills.md`, and its
  entry and the count in `docs/references.md`. Update the `15 skills` count
  in the list of what the installer tests check in `docs/verification.md`.
  To add or remove a skill, follow the checklist in `CONTRIBUTING.md`.
