---
trigger: glob
description: "Authoring or editing a skill (SKILL.md payload budget, description, references, invocation policy)."
globs: "skills/*/SKILL.md, skills/*/agents/openai.yaml"
---

<!-- Generated from rules/skill-authoring.md by scripts/sync_project_configs.py. Edit the source and re-run the script. -->

# Skill authoring

- Measure the `SKILL.md` body in UTF-8 bytes after the closing `---`
  frontmatter line (`tests/test_skill_payloads.py`). The general maximum is
  24,000 bytes (Antigravity's `--strict` validator rejects larger bodies),
  tightened to 12,000 bytes for `drawio` and 14,000 bytes for
  `diagram-design` and `skill-creator`.
- Put the essential instructions at the top. After compaction Claude Code keeps
  roughly the first 5,000 tokens of each invoked skill and 25,000 tokens across
  all skills, so anything critical buried deep in the body can be dropped.
  `tests/test_skill_payloads.py` also requires every skill body to stay at or
  below the 4,500 estimated-token warning threshold (`ceil(UTF-8 characters / 4)`).
- Frontmatter `name` must equal the folder name; `description` stays concise
  (what it does + when to use it) because every client loads it eagerly. Only
  the two diagram skills (`diagram-design` and `drawio`) enforce a
  320-character description cap in `tests/test_skill_payloads.py` (alongside
  their format-boundary terms).
- Move long tables, catalogs and examples into `references/` (or `scripts/`) and
  link them with relative Markdown links that resolve inside the skill folder.
- `disable-model-invocation: true` in `SKILL.md` and
  `policy.allow_implicit_invocation: false` in `agents/openai.yaml` must agree;
  change both together.
- Repository checks (`tests/test_skill_payloads.py`) are distinct from the
  bundled upstream validator (`skills/skill-creator/scripts/quick_validate.py`),
  which allows only upstream Agent Skills keys (`name`, `description`,
  `license`, `allowed-tools`, `metadata`, `compatibility`). Keep that
  upstream copy byte-identical. `package_skill.py` imports it, so both reject
  `argument-hint` and `disable-model-invocation`, which bundled skills use.
  The repository gates bundled skill frontmatter with `SKILL_FIELDS` in
  `tests/test_skill_payloads.py`, which deliberately omits `allowed-tools`,
  and enforces the body byte, estimated-token, diagram description,
  invocation-policy and local-link checks above. Adding a key to
  `SKILL_FIELDS` requires explicit review.
- Edit only `skills/`; `.claude/skills/`, `.agents/skills/` and `.kiro/skills/`
  are symlinks. Verify with `python3 -m unittest tests.test_skill_payloads`.
- When you add, remove or rename a skill, or change what its description
  says, update its row in the `## Skills` catalog and the count in
  `## What you get` in `README.md`, its rows in `docs/skills.md`, and its
  entry and the count in `docs/references.md`. Update the skill count in the
  list of what the installer tests check in `docs/verification.md`.
  To add or remove a skill, follow the checklist in `CONTRIBUTING.md`.
  When a change affects what a skill runs, fetches, sends or writes, update
  its row and notes under `## What each skill runs, fetches, sends and writes` in
  `docs/skills.md`.
