---
trigger: glob
description: "Changing setup.sh or its tests (Bash 3.2 compatibility, atomic writes, flag semantics, byte preservation)."
globs: "setup.sh, tests/test_setup.py"
---

<!-- Generated from rules/setup-installer.md by scripts/sync_project_configs.py. Edit the source and re-run the script. -->

# Installer (`setup.sh`)

- Must run under macOS `/bin/bash` 3.2.57 with `set -euo pipefail`: no
  `declare -A`, no `mapfile`, no `${var,,}`, and never expand a possibly empty
  array without a guard (`"${arr[@]}"` aborts under `set -u` on Bash 3.2).
- Publish files atomically (`mktemp` in the destination directory + `mv`).
  Preserve user content outside the managed markers byte for byte, keep
  symlinks, permissions and `mtime` when nothing changes, and refuse ambiguous
  destinations (hard links, wrong file type, malformed markers).
- `--dry-run`: zero disk mutations and zero vendor CLI calls; report the real
  per-item decision without dumping personal configuration.
- `--no-plugins`: install all selected local content, skip every catalog CLI.
- User scope gets copies, not symlinks. Validate in a temporary `HOME`, never
  against the real profile.
- When you change an option, a destination path or a printed section name,
  update the options table in `docs/installer.md`, the destinations table in
  `README.md` and the page of the part that cites that path.
- Verify with `/bin/bash -n setup.sh`, `./setup.sh --all --dry-run` in a test
  profile (see `CONTRIBUTING.md`) and `python3 -m unittest tests.test_setup`.
