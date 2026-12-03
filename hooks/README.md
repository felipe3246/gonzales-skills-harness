# Deterministic hooks (Phase 2)

Canonical hook scripts for Claude Code, Codex, Kiro and Google Antigravity.
Python 3.9+ standard library only. `setup.sh` does not install them yet; the
Phase 5 work will call `hooks/install_hooks.py`.

| Path | Role |
|---|---|
| `lib/hook_io.py` | Parses each client's stdin (`--client` flag) into one event (`file_paths` list, Codex `apply_patch` included) and renders decisions in each client's own format |
| `scripts/guard_git_policy.py` | `PreToolUse` (shell): blocks AI attribution in `git commit` / `gh pr create`, and asks before (or blocks) a push to the default branch |
| `scripts/guard_canonical_sources.py` | `PreToolUse` (write): project scope only; blocks edits in generated rule projections and in the skill symlink trees |
| `scripts/validate_diagram_output.py` | `PostToolUse` (write): runs `validate-drawio.sh` on `.drawio` files and diagram-design `self_check.py` on HTML that carries the template signature |
| `scripts/precompact_snapshot.py` | `PreCompact` (Claude Code): saves a snapshot to `$TMPDIR/gonzales-harness-precompact/` |
| `scripts/check_scratch_cleanup.py` | `Stop`: warns once if registered scratch files remain |
| `templates/ub-mode-post-edit.json` | Opt-in, per-project quality-gate example; never installed |
| `install_hooks.py` | Installs, updates and removes managed entries (profile or `--project`) |

## Installer

```bash
python3 hooks/install_hooks.py --client all --home "$TMP_HOME" --dry-run
python3 hooks/install_hooks.py --client claude --client codex [--empty-claude-attribution]
python3 hooks/install_hooks.py --client all --uninstall
python3 hooks/install_hooks.py --client all --project .   # this repository's project hooks
```

- Profile scope publishes `lib/` and `scripts/` to
  `~/.local/share/gonzales-harness/hooks/` (`--scripts-dir` overrides it)
  **before** registering them. It then records the registered clients in
  `installed.json` there.
- Managed entries are identified only through schema fields:
  - Claude Code and Codex: the handler `command` path.
  - Antigravity: `gonzales-harness-*` hook keys.
  - Kiro: the dedicated file `gonzales-harness-profile.json`.
- Third-party entries are preserved. An Antigravity or Kiro hook the user
  disabled (`"enabled": false`) stays disabled.
- Refuses with exit code 2 and writes nothing on:
  - malformed JSON or duplicate keys;
  - a symlinked target or parent folder;
  - a hard link or a non-regular file;
  - a target that changed between reading and publishing. Scripts that this
    run created are rolled back in that case.
- Writes are atomic, and unchanged files keep their `mtime`.
- `--dry-run` prints one line per managed file and never the file contents.
- `--empty-claude-attribution` sets `attribution.commit` and `attribution.pr`
  to `""` only where they are missing. It reports, and keeps, values the user
  already set. Uninstall does not touch them.

| Client | Profile file | Project file in this repo |
|---|---|---|
| Claude Code | `~/.claude/settings.json` | `.claude/settings.json` |
| Codex | `~/.codex/hooks.json` | `.codex/hooks.json` |
| Kiro (CLI V3) | `~/.kiro/hooks/gonzales-harness-profile.json` | `.kiro/hooks/gonzales-harness-project.json` |
| Antigravity | `~/.gemini/config/hooks.json` | `.agents/hooks.json` |

The project files register `guard_canonical_sources` and `guard_git_policy`.
The project copy of `guard_git_policy` runs with `--defer-to-profile`: when
`~/.local/share/gonzales-harness/hooks/installed.json` lists the guard for the
same client, the project copy does nothing, so the guard runs once. This
check only works with the default `--scripts-dir`.

## Decisions per client

| Situation | Claude Code | Codex | Kiro | Antigravity |
|---|---|---|---|---|
| Deny | JSON `permissionDecision: "deny"` | exit 2 + stderr | exit 2 + stderr | `{"decision": "deny"}` |
| Push to default branch | `ask` | deny (Codex does not support `ask` yet) | deny (no ask contract) | `ask` |
| `PostToolUse` problem | `{"decision": "block", "reason"}` | `{"decision": "block", "reason"}` | exit 1 + stderr | `{}`; message on stderr only |
| `Stop` reminder | `decision: block`, guarded by `stop_hook_active` | same, guarded by `stop_hook_active` | stdout on exit 0 (added to context) | `decision: continue`, guarded by `continuationActive` |

No environment variable authorizes a push to the default branch. The user
pushes, or approves the push, directly.

## Scratch registry (Stop)

Append every scratch path you create, one absolute path per line, to
`$TMPDIR/gonzales-harness-scratch-<session_id>`. The session id is the
`conversationId` in Antigravity. At `Stop`, the hook lists the paths that
still exist, at most once for the same set of paths.

## Known limitations (documented, not yet verified in real sessions)

- **Verification status:** discovery, activation and the observable effect
  in real Claude Code, Codex, Kiro and Antigravity sessions are still
  pending. Automated tests cover the stdin and stdout contracts documented
  by each vendor, plus the installer, in a temporary `HOME`.
- **Codex:**
  - Hooks run only after review and trust in `/hooks`, and every change to
    a hook definition or script needs a new review.
  - `.codex/hooks.json` loads only in trusted projects.
  - `$CODEX_HOME` is not read; the installer writes to `<home>/.codex`.
- **Kiro:**
  - The docs list no V3 tool IDs, so the matchers use the categories `shell`
    and `write`.
  - Any non-zero exit blocks a `PreToolUse`, including an internal hook
    error, so the guards fail closed on Kiro.
  - No per-OS command field is documented. Commands are POSIX (`python3`,
    `$(git rev-parse …)`), and Windows without a POSIX shell is unsupported.
- **Antigravity:**
  - `PostToolUse` returns `{}`. Nothing promises that its feedback reaches
    the model, so diagram problems are only printed to stderr.
  - The write-tool names in the matcher come from the docs plus earlier
    releases.
- **`guard_git_policy`:**
  - It inspects shell commands only, including `sh -c`, `-C <dir>`,
    heredocs and readable `-F` files.
  - It does not inspect PR tools outside the shell (MCP or harness PR
    tools), `eval`, or scripts that run git internally.
  - Without `refs/remotes/<remote>/HEAD`, the default branch is looked up
    with `git ls-remote` (5 s timeout), with `main` and `master` as the
    fallback.
- **`guard_canonical_sources`:** checks write and edit tools, not shell
  redirections or `sed -i`.
- **`validate_diagram_output`:**
  - Registration happens only here; `SKILL.md` frontmatter declares no
    hook, so the validators never run twice.
  - The HTML signature is a heuristic. The test suite checks it against the
    bundled assets and against ordinary pages.
