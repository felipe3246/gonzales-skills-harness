# Deterministic hooks (Phase 2)

Canonical hook scripts for Claude Code, Codex, Kiro and Google Antigravity.
Python 3.9+ standard library only. `setup.sh` does not install them yet; the
Phase 5 work will call `hooks/install_hooks.py`.

| Path | Role |
|---|---|
| `lib/hook_io.py` | Parses each client's stdin (`--client` flag) into one event (`file_paths` list, Codex `apply_patch` included) and renders decisions in each client's own format. Also holds the profile layout shared with the installer |
| `scripts/guard_git_policy.py` | `PreToolUse` (shell): blocks AI attribution in commit and PR messages, and stops a push to the default branch, or a push whose destination is unknown |
| `scripts/guard_canonical_sources.py` | `PreToolUse` (write): project scope only; blocks edits in generated rule projections, generated subagent trees and the skill symlink trees |
| `scripts/validate_diagram_output.py` | `PostToolUse` (write): runs `validate-drawio.sh` on `.drawio` files and diagram-design `self_check.py` on HTML that carries the design-system signature |
| `scripts/precompact_snapshot.py` | `PreCompact` (Claude Code): saves a snapshot to `$TMPDIR/gonzales-harness-<uid>/precompact/` |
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

- **Order:** profile scope publishes `lib/` and `scripts/` to
  `~/.local/share/gonzales-harness/hooks/` (`--scripts-dir` overrides it)
  **before** registering them. It then lists the registered clients in
  `installed.json`, which only decides when the published scripts can be
  removed.
- **Ownership:** a managed entry is recognized only through schema fields:
  - Claude Code and Codex: the handler `command` must equal, exactly, a
    command the installer generates (absolute script path under the managed
    scripts folder, `--client <client>`, known hook). Another hook with the
    same script name in another folder, or with extra arguments, belongs to
    someone else and is never touched.
  - Antigravity: `gonzales-harness-*` hook keys.
  - Kiro: the dedicated file `gonzales-harness-profile.json`.
- **Preservation:** third-party entries are kept. An Antigravity or Kiro
  hook the user disabled (`"enabled": false`) stays disabled.
- **Refusals:** the run stops with exit code 2 and writes nothing when it
  finds:
  - malformed JSON or duplicate keys;
  - a symlink in **any** existing folder above a target, including
    everything above `--home` and `--scripts-dir`, or a symlinked target;
  - a hard link or a non-regular file;
  - a target that changed between reading and publishing.
- **Write and check order:** each file is written to a temporary file in
  the same folder and synced; the target's stat and bytes are compared with
  what was read; only then does `os.replace` run.
- **Rollback:** if publishing fails on any target (refusal or `OSError`),
  every target already published in that run is restored, in reverse order.
  New files and the folders created for them are removed; updated scripts
  and earlier clients' configs get their previous bytes back. Nothing is
  left half installed.
- **Unchanged files:** they keep their `mtime`.
- **`--dry-run`:** prints one line per managed file and never the file
  contents.
- **`--empty-claude-attribution`:** sets `attribution.commit` and
  `attribution.pr` to `""` only where they are missing. It reports, and
  keeps, values the user already set. Uninstall does not touch them.

| Client | Profile file | Project file in this repo |
|---|---|---|
| Claude Code | `~/.claude/settings.json` | `.claude/settings.json` |
| Codex | `~/.codex/hooks.json` | `.codex/hooks.json` |
| Kiro (CLI V3) | `~/.kiro/hooks/gonzales-harness-profile.json` | `.kiro/hooks/gonzales-harness-project.json` |
| Antigravity | `~/.gemini/config/hooks.json` | `.agents/hooks.json` |

### Project hooks and the run-once rule

The project files register `guard_canonical_sources` and `guard_git_policy`.
The project copy of `guard_git_policy` runs with `--defer-to-profile`. It
stays silent only when **the live profile config** of the same client
registers the guard, enabled, with the exact generated command, and the
published script exists. `installed.json` is not trusted for this.

| Client | When the project copy defers |
|---|---|
| Claude Code | `~/.claude/settings.json` has the managed handler under `PreToolUse` / `Bash`, and `disableAllHooks` is not `true` |
| Kiro | `gonzales-harness-profile.json` has the guard hook enabled |
| Antigravity | the `gonzales-harness-guard-git-policy` key is present and not `"enabled": false` |
| Codex | **never**: profile hooks only run after a `/hooks` trust review that a hook cannot check, so the project copy always runs. A duplicate run is preferred over no guard at all |

The deferral check reads the default scripts folder only. With a custom
`--scripts-dir`, the project copy keeps running.

## Decisions per client

| Situation | Claude Code | Codex | Kiro | Antigravity |
|---|---|---|---|---|
| Deny | JSON `permissionDecision: "deny"` | exit 2 + stderr | exit 2 + stderr | `{"decision": "deny"}` |
| Push to default branch, or unknown destination | `ask` | deny (Codex does not support `ask` yet) | deny (no `PreToolUse` ask contract documented) | `force_ask` (plain `ask` would honor a cached "Always Allow") |
| `PostToolUse` problem | `{"decision": "block", "reason"}` | `{"decision": "block", "reason"}` | exit 1 + stderr (shown as a warning; the tool already ran) | `{}`; message on stderr only |
| `Stop` reminder | `decision: block`, guarded by `stop_hook_active` | same, guarded by `stop_hook_active` | `{"decision": "block", "reason"}` on exit 0, bounded by the warn-once marker | `decision: continue`, guarded by `continuationActive` |

No environment variable authorizes a push to the default branch. The user
pushes, or approves the push, directly.

### How the push destination is resolved (local only, no network)

- **Overrides:** `git -c key=value` options given before `push` apply to
  every query.
- **Remote:** the explicit remote, else `branch.<b>.pushRemote`, else
  `remote.pushDefault`, else `branch.<b>.remote`, else `origin`.
- **Refspecs:** explicit refspecs first, then `remote.<remote>.push`, then
  `push.default`:
  - `nothing`: no branch is pushed.
  - `current`: the current branch.
  - `upstream` or `tracking`: the upstream branch.
  - `simple`: both the current and the upstream branch names are checked.
  - `matching`: every branch (fail safe).
- **Fail safe:** a matching (`:`) or wildcard refspec, `--all`, `--mirror`,
  a detached HEAD without a refspec, and an unknown `push.default` all lead
  to "ask" or "deny".
- **Default branch:** read only from `refs/remotes/<remote>/HEAD`. If it is
  missing, which also covers pushes to a URL, the push is not allowed
  silently. The user can run `git remote set-head <remote> --auto`.
  `git ls-remote` is never called.

## Scratch registry (Stop)

1. Create the private folder: `mkdir -m 700 -p "${TMPDIR:-/tmp}/gonzales-harness-$(id -u)"`.
2. Append every scratch path you create, one absolute path per line, to
   `scratch-<session_id>` inside it. The session id is the `conversationId`
   in Antigravity.
3. At `Stop`, the hook lists the paths that still exist, at most once for
   the same set of paths.

The folder and the registry are ignored, with a note on stderr, when any of
these holds:

- they are symlinks;
- they belong to another user;
- the folder grants group or other permissions.

The "already warned" marker is created with
`O_CREAT | O_EXCL | O_NOFOLLOW`.

## Known limitations (documented, not yet verified in real sessions)

- **Verification status:** discovery, activation and the observable effect
  in real Claude Code, Codex, Kiro and Antigravity sessions are still
  pending. Automated tests cover the stdin and stdout contracts documented
  by each vendor, plus the installer, in a temporary `HOME`.
- **Codex:**
  - Hooks run only after review and trust in `/hooks`, and every change to
    a hook definition or script needs a new review.
  - `.codex/hooks.json` loads only in trusted projects.
  - The installer writes to `<home>/.codex` and does not read
    `$CODEX_HOME`.
- **Kiro (CLI V3):**
  - The hooks recognize the built-in tool names `execute_bash`,
    `execute_pwsh`, `fs_write`, `fs_append`, `str_replace` and
    `delete_file`, plus the `shell` and `write` aliases. The installer
    registers the category matchers `shell` and `write`.
  - `PreToolUse` deny uses exit 2. Kiro's docs disagree about other non-zero
    codes: the actions page says any non-zero exit blocks, the CLI V3
    behavior reported to us is a warning only. So an internal hook error
    (exit 1) may block or only warn.
  - The `Agent Stop` output contract is not documented. The hook uses the
    documented V3 `SubagentStop` shape (`{"decision": "block"}`), and the
    warn-once marker prevents a loop either way.
  - No per-OS command field is documented. Commands are POSIX (`python3`,
    `$(git rev-parse …)`), and Windows without a POSIX shell is unsupported.
- **Antigravity:**
  - `PostToolUse` returns `{}`. Nothing promises that its feedback reaches
    the model, so diagram problems are only printed to stderr.
  - The write-tool names in the matcher come from the docs plus earlier
    releases.
- **`guard_git_policy`:**
  - It reads only the effective message: `git commit -m/--message`,
    `--trailer`, `-F/--file` (a heredoc fed to `-F -` included), and
    `gh pr create --title/--body/--body-file`.
  - It does not inspect PR tools outside the shell (MCP or harness PR
    tools), `eval`, editor-composed messages, or scripts that run git
    internally.
  - Human co-authors are allowed at any domain, `@anthropic.com` and
    `@openai.com` included. AI identities are blocked by product or model
    name and by bot addresses such as `noreply@anthropic.com`,
    `claude@…`, `codex@…` and `…+Copilot@users.noreply.github.com`.
- **`guard_canonical_sources`:** checks write and edit tools, not shell
  redirections or `sed -i`.
- **`validate_diagram_output`:**
  - Validators run only from trusted places: `--skills-dir`, the `skills/`
    folder next to the hook's own `hooks/` folder, and the client's profile
    skill folder. They never run from the workspace being edited, and no
    environment variable can redirect them.
  - Registration happens only here; `SKILL.md` frontmatter declares no
    hook, so the validators never run twice.
  - The HTML signature combines four parts:
    - the Geist Mono Google Fonts link;
    - an inline `<svg>`;
    - the full paper/ink/muted/accent palette;
    - a template mark: brand accent, `eyebrow` class or `data-motion-root`.

    It matches every bundled template and example (the gallery
    `index.html` excepted) and rejects ordinary pages that share only some
    of these tokens.
