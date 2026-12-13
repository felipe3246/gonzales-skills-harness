# Verification

## Reproduce the checks

Run the full suite from the repository root. The installer and hook tests
create disposable profiles and repositories. They compare files, permissions
and modification times, and check the exit status and resulting state when an
operation fails. On macOS, repeat the suite with `/usr/bin/python3` for Python
3.9. [Contributor commands](../CONTRIBUTING.md#run-the-checks)

```bash
python3 -B -m unittest discover -s tests
python3 -B scripts/sync_project_configs.py --check
/bin/bash -n setup.sh
```

At commit `9283db0`, Python 3.15.2 passed all 518 tests. Python 3.9.6
passed 506 and skipped 12. An installer dry run in an empty profile listed
24 agent definitions and left the profile empty. [Installer checks](#installer)

## Recorded runs

### Skills and guidelines

**Headless acceptance at `e2ee96a`.** `setup.sh --claude --codex
--no-plugins` installed into a disposable profile. The exported checkout
was deleted before Claude Code 2.1.334 and Codex CLI 0.173.0 opened an empty
Git project. Both clients sent the full guidelines, explicitly invoked
`reflect` body and unattended appendix to local API fixtures. Both listed
the four profile agents and sent the installed `researcher` prompt in a
child request. Responses were scripted.
[Steering modes](steering-modes.md)

At `963c788`, Claude Code 2.1.334 and Codex CLI 0.173.0 sent the complete
`reflect` body to a local model API when invoked by name. A request that
only matched the description omitted it. After `/compact` in Claude Code,
the next request still contained the complete bodies of the five invoked
skills. Antigravity CLI 1.5.23 validated the 15-skill plugin manifest with
zero warnings or errors. [Installer checks](#installer)

### Subagents

At `71eea18`, headless Claude Code 2.1.334 and Codex CLI 0.173.0 listed
the original four roles in disposable projects. With scripted API replies,
each client started `researcher` and passed its Markdown back to the
parent. Claude Code rejected the verifier's direct `Write` call. Its shell
could still write when allowed by the parent. In Codex the verifier's shell
write succeeded under `workspace-write` and failed under `read-only`.

**Six-role catalog.** `tests/test_agents.py` compares the canonical prompts and
generated definitions for all four clients. For the two reviewers it checks
Claude Code's `Read, Grep, Glob` list, the Kiro `read` tool and file-write deny
rule, Antigravity's `read_file` list and the absence of a per-agent tool list
in Codex. The installer tests compare all 24 installed files byte for byte
with their project definitions. [Agent tests](../tests/test_agents.py) ·
[Profile installation and retry tests](../tests/test_install_agents.py)

At commit `9283db0`, Claude Code 2.1.346 ran
`claude --agent <name> -p "Reply OK."` for `coding-worker`, `change-reviewer`
and `adversarial-reviewer` against a local Messages API fixture. Three runs
used only project definitions. Three more used only the installed profile
definitions in an empty project. All six exited 0 and sent the full selected
role body in the system prompt. Both reviewers' requests included `Read`,
`Grep` and `Glob`, alongside a deferred-tool placeholder. The worker's
requests included `Read`, `Edit`, `Write` and `Bash`. The fixture returned
a fixed answer.

On the same definitions, `kiro-cli agent upgrade --dry-run .kiro/agents`
with Kiro CLI 3.8.2 read all six files, reported zero errors and proposed
zero changes.

#### T3 Code role checks

In T3 Code, a lead that had read the implementation plan sent the charter path,
task decisions, frozen diff and acceptance criteria to a fresh reviewer.
Each child received its role in the brief. Gemini 4 Neon completed the bounded
worker cases and identified missing inputs before editing. Opus 5.5 detected
a dry-run test that asserted only exit status and identified the file-state
assertion in the corrected test. Three reviews of the weaker fixture missed
a separate cleanup bug, and two review sessions invoked the shell.

Fable 5.2 identified a late collision that left earlier clients' files on
disk in the deliberately broken installer fixture. The verifier ran both
installer versions. Both exited 2 and preserved the foreign file. The broken
version left twelve files and two directories. The guarded version left the
profile unchanged. The result held for both the PR and worktree forms of the
same change. The repository's regression test covers the shipped installer.
[Collision regression](../tests/test_install_agents.py)

### Hooks

At `b6adab6`, Claude Code 2.1.334 loaded the project and profile Git guards
in a disposable home. A dry-run commit with an AI attribution trailer
triggered two hook calls and one denial. In Codex CLI 0.173.0, `hooks/list`
listed five hooks. After the profile guard was trusted, it denied the same
commit and sent the reason to the local API fixture.

At `81a4646`, Claude Code 2.1.334 also ran the profile's scratch reminder with a
launcher-created scratch registry. In a headless session, the local mock
received the registered file's path once. The client invoked Stop a second
time and finished the turn.

The next two accounts describe the run at `e2ee96a` in Claude Code 2.1.334
and Codex CLI 0.173.0.

At `e2ee96a`, `setup.sh` installed the profile guards in a temporary home.
In an empty Git project, each client denied a `git commit --dry-run` carrying
an AI trailer. In a second project with both registrations, Claude Code
reported two `PreToolUse:Bash` invocations and delivered one denial. In
Codex, `hooks/list` confirmed trust for both Git guards. A temporary
`python3` launcher recorded each guard's path before executing it, and the
local Responses API received one denial. When only the profile Git guard
was trusted, the same probe recorded only the profile script and received
the same denial.

In a second project with both hook registrations, the same harmless
`git commit --dry-run` produced one denial visible to the model in both
clients. Claude's hook events showed two invocations. A transparent Python
launcher recorded both Codex script paths when both Git guards were trusted.
Trusting only the profile Git guard in the disposable Codex profile produced
one invocation and the same denial.

With both guards trusted, the [Codex headless probe above](#hooks) executed
both and returned one denial to the model for the tested command.

The next two accounts describe the run at `3ba15c3` in Claude Code 2.1.334
and Codex CLI 0.173.0.

At `3ba15c3`, headless Claude Code 2.1.334 and Codex CLI 0.173.0 each ran
the installed profile Git guard once and delivered one denial for the test
commit. Codex used a trusted profile entry.

**Profile-only Git guard at `3ba15c3`.** A fresh disposable installation
used `--project` with `--use-profile-git-guard` for Claude Code and Codex.
Each client retained its project source guard. After the source export was
removed, the launcher recorded one execution of the installed profile Git
guard per client. Each client returned one denial to its local API fixture.
The separate empty-project runs also confirmed the four profile roles and
the complete `researcher`, `reflect` and unattended instructions.
[Project hook configuration](../hooks/README.md#opt-in-leave-the-git-guard-to-the-profile---use-profile-git-guard)

At `714c859`, a fresh installation repeated those checks and then restored
the portable configuration in the same disposable project. With all Codex
hook registrations trusted in each mode, its launcher recorded one Git
guard invocation in profile-only mode and two in portable mode. Claude Code
recorded the same counts. Each run returned one denial to the model fixture.

Tests with disposable profiles and local model fixtures observed the Git
guard in Claude Code and Codex, plus the scratch reminder in Claude Code. In
Codex the guard ran after its `/hooks` trust review.
[Per-client verification](#hooks).

Automated tests (`tests/test_hooks.py`) check the following, in temporary
profiles and repositories:

- the stdin and stdout shapes that each vendor's documentation describes;
- Stop pruning in all four clients: registries and
  snapshot files removed by age, markers removed once the registry is gone,
  the hook's output kept during concurrent runs and cleanup failures, and the
  reminder left for the next Stop when pruning is interrupted;
- PreCompact pruning in Claude Code: the snapshot of a
  removed Git worktree, the just-written snapshot kept, and newer snapshots
  kept when they lack confirmation that the recorded folder existed at
  capture (legacy snapshots, a missing working folder, a repository with a
  trailing newline in its name), plus retention limits, malformed snapshots,
  dangling symlinks, FIFOs, file ownership and directory swaps;
- temporary-file cleanup after the last client is uninstalled from the
  account's default profile: removal of a snapshot,
  registry and warning marker created by the hooks, other entries kept,
  matching stdout plans in real and dry runs, and the guards for other
  profiles, project scope and refused, failed or interrupted uninstalls. The
  cleanup is skipped while a profile hook file still names the hooks (a
  custom scripts directory, or a partial uninstall with a missing manifest)
  or cannot be read. The uninstall completes with stdout closed;
- the installer.

Where the documentation is silent, the tests encode the shape adopted here,
and the [known limitations](../hooks/README.md#known-limitations) of the hooks reference say so.

For Kiro and Antigravity, the files for `--use-profile-git-guard` are checked offline.

The [profile acceptance run](#skills-and-guidelines) checked the installed
instructions in the same session series. The [offline installer checks](#installer)
also cover the hook files and their commands.

### Plugins

In disposable profiles, Kiro CLI 2.37.0 installed the Context7 and Terraform
Powers from the catalog. A second install updated them and left one copy
of each on disk. Antigravity CLI 1.5.13 reinstalled a local plugin fixture
and listed exactly one enabled copy. In the signed-out profile the partner
install returned `unknown marketplace`.

At `9923c3e`, the Codex CLI registered a marketplace, listed its plugins
and removed the marketplace afterward. The commands exercised catalog lookup.

### Steering modes

Headless runs of Claude Code 2.1.334 and Codex CLI 0.173.0 at `e2ee96a`
sent the complete unattended appendix, installed guidelines and explicitly
invoked `reflect` skill to a local API fixture. Separate Codex runs selected
a profile with `-p` and passed the appendix through `-c`.

At `0c0ed1d`, Claude Code kept the `Doing tasks` section with the Default
and Learning styles and with a custom style setting `keep-coding-instructions: true`. Omitting that field dropped the section. Both custom styles supplied
their own text.

### Installer

The setup tests install into disposable profiles with a restricted `PATH`
and fake vendor CLIs. The headless client checks above also redirected `HOME`,
`TMPDIR`, `CLAUDE_CONFIG_DIR`, `CODEX_HOME` and the XDG folders to private
temporary directories.
`tests/test_setup.py` and `tests/test_install_agents.py` check:

- `--all --no-plugins` installs, in each of the four clients, 15 skills, the
  guidelines block, six subagents (24 files total) byte-identical to the
  committed project projections, and the profile hooks. The hook scripts match
  `hooks/`. A second run leaves every file's content, mode and `mtime`
  unchanged. `tests/test_install_agents.py` also checks collision refusal across
  all clients and clean retry for `change-reviewer` and `adversarial-reviewer`,
  and `tests/test_setup.py` checks that `--no-agents` skips only the agent layer
  while skills, guidelines and hooks install.
  `tests/test_setup.py` checks one marker pair in each client's guidelines
  file, the full text of a fixture without a final newline in all four
  destinations, and the full current `guidelines/AGENTS.md` in the Codex
  block. The current source includes the `TEAMS.md` instruction.
- `--dry-run` changes nothing in the profile, writes no `__pycache__` in the
  checkout and calls no vendor CLI, even with `--with-plugins`. It reports
  the same per-file decisions and refusals as a real run.
- `--no-agents --no-hooks` works without `python3`. A missing or pre-3.9
  `python3` is reported for the two layers of each selected client, and
  skills and guidelines still install.
- Third-party entries in `settings.json` and `hooks.json` survive with their
  mode. A corrupt `~/.codex/hooks.json` fails only that step and stays
  byte-identical, and the next run completes once it is fixed.
- A hard-linked hook file and a symlinked `~/.gemini/config` are refused
  with a diagnostic, and nothing is written through the link.
- Setup keeps existing hook temporary files in real and dry runs.
- A run stopped with SIGINT or `kill -9` while installing the Codex
  subagents leaves no temporary file, and the next run converges to the
  state a single run produces. A handled SIGTERM, SIGINT or SIGHUP inside the
  Python publishing step removes that run's temporary file and rolls back.
- While a run, or another process, holds the profile lock, a second real run
  with another `TMPDIR`, through a symlinked path to the same profile,
  exits before writing. Two real runs with different `TMPDIR` values are
  serialized and leave no nested skill copy.
- A foreign `lib/hook_io.py` without `installed.json` blocks only the hook
  layer and keeps its bytes. With a corrupt hook file in one client and an
  unwritable folder in another, `--dry-run` and the real run print the same
  per-file lines, list the shared scripts and `installed.json` once and
  report the same failed clients.
- A guidelines file edited while setup runs is not overwritten.
- From an exported copy of the repository that is deleted after setup, the
  registered commands of each client run from the profile in an empty Git
  project. The Git guard denies an AI co-author trailer and allows
  `git status`, and the diagram validator resolves `validate-drawio.sh` from
  the installed skill copy.
- With the profile installed, this repository's project guard defers to the
  profile copy in Claude Code (one decision), while both copies decide in
  Codex, as documented in `hooks/README.md`.

These are file and command-level checks. They do not show that a client
loads the files in a session.

**Offline acceptance at `323bed8`.** The commit was exported with
`git archive` to a scratch folder. `HOME`, `TMPDIR`, `CLAUDE_CONFIG_DIR`,
`CODEX_HOME` and the XDG folders pointed into one private temporary folder,
with `PATH=/usr/bin:/bin` (Python 3.9.6). From the export:

- `./setup.sh --all --dry-run` exited 0, listed 16 agent files at that
  revision and left the profile empty.
- `./setup.sh --all --no-plugins` exited 0 and installed 60 skill copies, four
  guidelines blocks, 16 agent files and five hook scripts. A second run kept
  every path, mode, size and modification time.
- After the export was deleted, each client's registered command received
  its own payload in an empty Git project. All four guards denied a commit
  with an AI attribution trailer and allowed `git status`. For a broken
  diagram, Claude Code and Codex blocked with a validator report, Kiro
  exited 1, and Antigravity printed the report to stderr.

These runs show that the files are installed and that their commands work
without the clone.

The `python3` and Perl helpers were tested on macOS. The util-linux `flock`
call (`flock -n -E 75 9`) was tested only with a stand-in,
because macOS does not ship it.

At `35082b5`, `./setup.sh --all --no-plugins` ran in an empty test profile
with `env -i`, `HOME` set to the physical profile path, `PATH` set and
stdin from `/dev/null`. It exited 0, printed `+ guidelines: instalado`
for each client and left `.t3` absent. All four files contained the full
`guidelines/AGENTS.md` text, including the `TEAMS.md` instruction.

| Client | Guidelines file relative to the profile |
|---|---|
| Claude Code | `.claude/rules/project-guidelines.md` |
| Codex | `.codex/AGENTS.md` |
| Kiro | `.kiro/steering/project-guidelines.md` |
| Antigravity | `.gemini/AGENTS.md` |

After creating `.t3/userdata/settings.json` and `.t3/userdata/sentinel.txt`,
the same command exited 0 and printed
`= guidelines (já instalado, sem mudanças)` for each client. Both files
stayed byte-identical, and the `.t3` directory listing was unchanged.

**Offline six-role checks on integrated tree `96f80a62` (base `864977d`).**
Ran on macOS with Bash 3.2.57, Python 3.15.2 and `/usr/bin/python3` 3.9.6 in
physically resolved, empty temporary profiles (all removed afterward):

- The projection check, Bash syntax check and whitespace check exited 0.
  The dry run listed 24 subagent definitions and kept the profile empty.
- Upgrading the agent files from `864977d` updated four worker definitions,
  added eight reviewer definitions and left twelve other definitions unchanged.
  All 24 matched the project files. A user-owned Codex agent kept its bytes,
  mode and modification time. A second run left the whole profile unchanged.
- With a user-owned Kiro file declaring `change-reviewer`, `setup.sh --all
  --no-plugins --no-hooks` exited 1. It preserved that file and installed the
  18 agent files for the other three clients. Moving the conflicting file
  out of discovery and repeating setup installed all 24 definitions. The
  next run left the profile unchanged. [Installer regression tests](../tests/test_install_agents.py)

### Project instructions and rules

Claude Code loaded `.claude/rules/docs-parity.md` when reading `README.md`
during development.

### Local workflow checks

At `802f23d`, the steps of the workflows that can run without a hosted
runner ran on macOS in a fresh clone, with `HOME` and `TMPDIR` in a scratch
folder:

- The full suite passed on Python 3.15.2 and on Python 3.9.6, with the three
  expected skips on 3.9.6.
- ShellCheck 0.12.0 ran with `--severity=warning` on `setup.sh` and
  `skills/drawio/scripts/validate-drawio.sh` and reported no warnings.
- Every tracked Python file compiled with warnings as errors on both
  interpreters.
- Gitleaks 8.30.1 found no leaks in the tree or in the Git history.
- `.github/scripts/check_upstream.py` matched the manifest to the pinned
  archives.
- The installer dry run in an empty test profile exited 0 and left the
  profile empty. Afterwards `git status --porcelain --ignored` printed
  nothing.

Actionlint and zizmor are not installed locally.
[Hosted workflow runs](#hosted-workflow-runs)

### Hosted workflow runs

At `0bac05f`, the first run on GitHub-hosted runners (run 48285338762)
passed in the `macos-latest` leg (macOS 26 on arm64, Python 3.15.2), in
both `ubuntu-24.04` legs, in the lint job with ShellCheck, actionlint and
zizmor, in the secrets job and in the upstream workflow.

The `macos-15-intel` leg (macOS 15.7.9, Python 3.9.25) failed in one setup
test. `mv` refused to rename a skill folder with mode `0555` that setup had
not installed: "Permission denied". Setup reported the failure for that
skill and left the folder as it was. The same rename works on macOS 26 and
27 and on Ubuntu 24.04. The test now checks the outcome that the system
allows. [Skill copy limitations](installer.md#skill-copy-limitations)

At `b75edf2`, with that test change, run 48289871672 passed in all four
test legs, in the lint job and in the secrets job, and run 48289871687
passed the upstream check. Both runs were started by the pull request.
The lint log of that run shows:

- ShellCheck 0.9.0 on Ubuntu reported no warnings for both scripts.
- The actionlint download matched its pinned SHA-256 checksum, and
  actionlint reported nothing.
- zizmor 1.33.1 reported no findings on either workflow with its default
  settings, and counted four as suppressed by those settings.

The secrets job stops when the Gitleaks download does not match its pinned
checksum or when a scan finds a leak, and it passed.

The logs of the earlier runs, at `0bac05f` and at `d7f8233` (run
48287350993), show `/bin/bash` 3.2.57 on both macOS runners, no skipped
test in the `macos-latest` leg and three skipped tests in the
`macos-15-intel` leg.

The GitHub API checks on December 11 and 12, 2026 (UTC), showed six CI runs
started by pushes of merge commits to `main`. The push of the merge commit
of pull request #13 started run 48862545098. The push of the merge commit
of pull request #12 started run 48902879169 on December 12 in UTC. The
pushes of the merge commits of pull requests #14 and #15 started runs
48909102374 and 49007109939, respectively. All six passed
`tests (macos-latest, 3.x)`, `tests (macos-15-intel, 3.9)`,
`tests (ubuntu-24.04, 3.x)`, `tests (ubuntu-24.04, 3.9)`, `lint` and `secrets`.
[Run 48319392514 at `b9d82a2`](https://github.com/felipe3246/gonzales-skills-harness/actions/runs/48319392514) ·
[Run 48787382836 at `525fe38`](https://github.com/felipe3246/gonzales-skills-harness/actions/runs/48787382836) ·
[Run 48862545098 at `a12d573`](https://github.com/felipe3246/gonzales-skills-harness/actions/runs/48862545098) ·
[Run 48902879169 at `99a00f5`](https://github.com/felipe3246/gonzales-skills-harness/actions/runs/48902879169) ·
[Run 48909102374 at `90c0d09`](https://github.com/felipe3246/gonzales-skills-harness/actions/runs/48909102374) ·
[Run 49007109939 at `df35402`](https://github.com/felipe3246/gonzales-skills-harness/actions/runs/49007109939)

### Repository settings

The GitHub API reported these settings on December 11, 2026.

- Private vulnerability reporting is enabled.
- Secret scanning and push protection are enabled.
- Immutable releases are enabled (`enabled: true`).
- Code scanning uses CodeQL default setup for `actions` and `python` with
  the default query suite and a weekly schedule. The first analysis completed
  for both languages and raised three `py/bad-tag-filter` alerts. Two flagged
  expressions that match Mermaid arrow syntax in
  `skills/diagram-design/scripts/mermaid_extract.py`. One flagged an
  expression that runs on one table cell in `tests/test_docs.py`. The owner
  dismissed all three as false positives that day. No alert remained open.
  [Run 48787502383 at `525fe38`](https://github.com/felipe3246/gonzales-skills-harness/actions/runs/48787502383)
- The `require-ci` ruleset is active on the default branch and has no
  bypass actor. It requires the six CI checks by name from GitHub Actions.
  [Hosted workflow runs](#hosted-workflow-runs)

### Releases

On December 11, 2026, `v1.0.0` was published with GitHub CLI 2.106.0
using the release procedure. The released commit was `a12d573`, the merge
commit of pull request #13 on `main`. The release had no attached files.
[Publish a release](../CONTRIBUTING.md#publish-a-release)

Before publishing, the settings command printed `true`. Step 1 printed
nothing and exited 1 because `origin` had no release tag. Step 2 printed
only `exit 2`. Step 3 exited 0 and listed CI run 48862545098, a completed
push run on `main` with a `success` conclusion.

The `gh release create` command exited 0. In step 5, `git ls-remote origin
refs/tags/v1.0.0` printed the full SHA of `a12d573` for the tag.
`gh release verify v1.0.0 -R felipe3246/gonzales-skills-harness` exited 0
and printed three lines.

```text
Resolved tag v1.0.0 to sha1:a12d57314e7478307fb32841d746a93d2a203f41
Loaded attestation from GitHub API
✓ Release v1.0.0 verified!
```

After publishing, the GitHub API reported `v1.0.0` as immutable
(`immutable: true`) and as the latest release, and showed the tag ref
pointing directly at `a12d573`. Publishing started no workflow run.

In fresh clones made after publishing, the README's Install commands
checked out `a12d573` in zsh 5.9. `git describe --tags --exact-match`
printed `v1.0.0`. In a clone on `main`, the Update commands in Bash
3.2.57 checked out the same commit.
[Install](../README.md#install) · [Update](../README.md#update)

`git rev-parse 'v1.0.0^{commit}'` printed the same commit as `gh release
verify` in the check described by the security policy. From that checkout,
`./setup.sh --claude --dry-run` in an empty test profile exited 0 and left
the profile empty. [Release policy](../SECURITY.md#supported-release)

On December 12, 2026 (UTC), `v1.1.0` was published at 00:14:43 with
GitHub CLI 2.106.0 using the release procedure. The released commit was
`99a00f5`, the merge commit of pull request #12 on `main`. The release had
no attached files.
[Publish a release](../CONTRIBUTING.md#publish-a-release)

Before publishing, the settings command printed `true`. Step 1 printed
`v1.0.0`, and `v1.1.0` is one MINOR step after it. Step 2 printed only
`exit 2`. Step 3 exited 0 after checking that `99a00f5` descends from and
differs from the `v1.0.0` commit. It listed CI run 48902879169, a
completed push run on `main` with a `success` conclusion.

The `gh release create` command exited 0. In step 5, `git ls-remote origin
refs/tags/v1.1.0` printed the full SHA of `99a00f5` for the tag.
`gh release verify v1.1.0 -R felipe3246/gonzales-skills-harness` exited 0
and printed three lines.

```text
Resolved tag v1.1.0 to sha1:99a00f5c0cba890a62584f6e375c1f74677998a2
Loaded attestation from GitHub API
✓ Release v1.1.0 verified!
```

After publishing, the GitHub API reported `v1.1.0` as immutable
(`immutable: true`) and as the latest release, and showed the tag ref
pointing directly at `99a00f5`. Publishing started no workflow run.

In fresh clones made after publishing, the README's Install commands
checked out `99a00f5` in zsh 5.9. `git describe --tags --exact-match`
printed `v1.1.0`. In a clone at `v1.0.0` (`a12d573`), the Update commands
in Bash 3.2.57 checked out `99a00f5`.
[Install](../README.md#install) · [Update](../README.md#update)

`git rev-parse 'v1.1.0^{commit}'` printed the same commit as `gh release
verify` in the check described by the security policy.
[Release policy](../SECURITY.md#supported-release)

From the clone at `v1.0.0`, `./setup.sh --all --no-plugins` ran in an
empty test profile with `env -i`, `HOME` set to the physical profile path,
`PATH` set and stdin from `/dev/null`. It exited 0. After the Update
commands moved the clone to `v1.1.0`, `./setup.sh --all --no-plugins
--dry-run` exited 0. The SHA-256 of each file in the profile matched before
and after the dry run.

The same command without `--dry-run` then exited 0 and printed
`+ guidelines: atualizado` for each of the four clients. Comparing the
SHA-256 of every file in the profile before and after that run showed that
exactly four files differed. They were the guidelines files
`.claude/rules/project-guidelines.md`, `.codex/AGENTS.md`,
`.kiro/steering/project-guidelines.md` and `.gemini/AGENTS.md`. Each then
contained the `TEAMS.md` instruction. The profile had no `.t3` folder.

On December 12, 2026 (UTC), `v1.1.1` was published at 18:22:52 with
GitHub CLI 2.106.0 using the release procedure. The released commit was
`df35402`, the merge commit of pull request #15 on `main`. The release had
no attached files.
[Publish a release](../CONTRIBUTING.md#publish-a-release)

Before publishing, the settings command printed `true`. Step 1 printed
`v1.1.0`, and `v1.1.1` is one PATCH step after it. Step 2 printed only
`exit 2`. Step 3 exited 0 after checking that `df35402` descends from and
differs from the `v1.1.0` commit. It listed CI run 49007109939, a
completed push run on `main` with a `success` conclusion.

The `gh release create` command exited 0. In step 5, `git ls-remote origin
refs/tags/v1.1.1` printed the full SHA of `df35402` for the tag.
`gh release verify v1.1.1 -R felipe3246/gonzales-skills-harness` exited 0
and printed three lines.

```text
Resolved tag v1.1.1 to sha1:df354026893e7148c959786074d7fcc0edcf9fe2
Loaded attestation from GitHub API
✓ Release v1.1.1 verified!
```

After publishing, the GitHub API reported `v1.1.1` as immutable
(`immutable: true`) and as the latest release, and showed the tag ref
pointing directly at `df35402`. Publishing started no workflow run.

In fresh clones made after publishing, the README's Install commands
checked out `df35402` in zsh 5.9. `git describe --tags --exact-match`
printed `v1.1.1`. In a clone at `v1.1.0` (`99a00f5`), the Update commands
in Bash 3.2.57 checked out `df35402`.
[Install](../README.md#install) · [Update](../README.md#update)

In the clone made with the Install commands, `git rev-parse
'v1.1.1^{commit}'` printed the same commit as `gh release verify` in the
check described by the security policy. From that checkout,
`./setup.sh --claude --dry-run` in an empty test profile exited 0 and left
the profile empty.
[Release policy](../SECURITY.md#supported-release)

From the clone at `v1.1.0`, `./setup.sh --all --no-plugins` ran in an
empty test profile with `env -i`, `HOME` set to the physical profile path,
`PATH` set and stdin from `/dev/null`. It exited 0. After the Update
commands moved the clone to `v1.1.1`, `./setup.sh --all --no-plugins
--dry-run` exited 0. The SHA-256 of each file in the profile matched before
and after the dry run.

The same command without `--dry-run` then exited 0 and printed
`+ skill-creator: atualizado` for each of the four clients. No other line
of its output contained `atualizado`. Comparing the SHA-256 of every file
in the profile before and after that run showed that exactly four files
differed. They were
`.claude/skills/skill-creator/eval-viewer/generate_review.py`,
`.agents/skills/skill-creator/eval-viewer/generate_review.py`,
`.kiro/skills/skill-creator/eval-viewer/generate_review.py` and
`.gemini/config/skills/skill-creator/eval-viewer/generate_review.py`. Each
was then byte-identical to
`skills/skill-creator/eval-viewer/generate_review.py` in the clone at
`v1.1.1`. The profile had no `.t3` folder.

## Earlier runs

The December 1, 2026 implementation plan for Antigravity and Kiro records
these runs from before subagents and hooks. The counts are from that date.

- All 38 tests passed as an unprivileged user on macOS with Bash 3.2.57
  and on Debian 13.6 with Bash 5.2.37. `agy` validated the 14 installed
  copies again with zero warnings or errors.
- A review approved the fix after comparing dry and real runs across 28
  combinations of permissions, content and subfolder placement on the two
  systems. In the macOS permission test, a file with `uchg` survived. The next
  run saved the remainder in `.bak-*` and reinstalled the skill.
- Stub vendor CLIs checked 24 install commands, three marketplace
  registrations and two subcommand probes for `--all --with-plugins`.
  Claude Code 2.1.330 and Codex 0.171.0 each registered and installed a
  local test plugin twice in test profiles, leaving one enabled entry in each
  test catalog.
