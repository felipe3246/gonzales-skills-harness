# Installer

Use these options to choose what `setup.sh` installs and see how it handles
existing files in your profile.

## Requirements

The macOS version and the hosted CI coverage below describe the checked-out
revision. Release `v1.1.1` was also checked on `macos-15-intel` with
Python 3.9.

**Required.**

- macOS 26 or later, or Linux.
- Bash 3.2 or later (macOS `/bin/bash` works).
- **Python 3.9 or later** as `python3` on `PATH` for subagents and hooks.
  With an older version or without `python3`, each enabled part fails for
  each selected client with its own diagnostic. Skills and guidelines still
  install. `--no-agents --no-hooks` needs no Python unless you add `--with-ub-tools`.
  The floor follows the `python3` in Apple's Command Line Tools and is reviewed
  when that version changes.
- For a real run, one lock helper on `PATH`: `python3` (any version), Perl
  with its core `Fcntl` module (shipped with macOS and most Linux
  distributions), or util-linux `flock`. With none of them, a real run stops
  before writing anything. `--dry-run` needs no lock helper.
- The installed hooks call `python3` every time the client runs them.
  If it is missing from the client's `PATH`, the Git guard denies every shell
  command and the write guard denies every write-tool call in this repository,
  stopping unattended runs.
  [When a guard cannot decide](hooks.md#when-a-guard-cannot-decide)

The optional `--with-ub-tools` needs Python 3.11+ with `venv` and pip.
The first installation also needs Git and network access to GitHub and PyPI.
[Setup and recovery](plugins.md#install-the-gate-tools)

**Covered by hosted CI.**

- The `macos-latest` image with `/bin/bash` 3.2 and the current Python. It was
  macOS 26 on arm64 with Python 3.15.2 in run 48285338762 on December 9, 2026.
- Ubuntu 24.04 with the current Python and with Python 3.9.

**Not covered by hosted CI.**

- Python 3.9 on macOS. A local run of the suite with `/usr/bin/python3` covers
  it. [Run the checks](../CONTRIBUTING.md#run-the-checks)
- Intel Macs.
- macOS 15 and earlier.
- Linux distributions other than Ubuntu 24.04.
- Windows (unsupported).

[Hosted workflow runs](verification.md#hosted-workflow-runs)

## Options

| Option | Effect |
|---|---|
| `--all` | Select all four clients. |
| `--claude` | Select Claude Code. |
| `--codex` | Select Codex. |
| `--kiro` | Select Kiro. |
| `--antigravity` | Select Antigravity. |
| `--with-plugins` | Also install the curated plugins for the selected clients without asking. |
| `--no-plugins` | Skip plugins and the question. [Order and failures](#order-and-failures) |
| `--with-ub-tools` | Install `crapper`, `dryer` and `mutator` once per profile. Off by default and independent of the plugin options. |
| `--dry-run` | Preview changes and report configuration problems. [Dry run](#dry-run) |
| `--no-agents` | Skip subagents for this run and leave installed subagents in place. |
| `--no-hooks` | Skip hooks for this run and leave installed hooks in place. |
| `-h`, `--help` | Print usage and exit. |

You can combine client options. Without a client option, setup opens a menu.

1. Claude Code
2. Codex
3. Kiro
4. All clients (`Todas`)
5. Antigravity

Enter several numbers separated by spaces to select several clients. Setup
ignores unknown entries and exits with code 1 if you select no clients.

### Plugin question

With any client selection and neither plugin option set, a real run in a
terminal asks once whether to install plugins. The question is in
Portuguese, like setup's other prompts and messages; `--help` and the lines
printed by the Python installers are in English. Only `y` or `Y`
means yes. Enter or any other answer skips plugins. Without a terminal or
during `--dry-run`, setup skips the question and leaves plugins off by
default.

### Recipes

Run these commands from the clone.

```bash
./setup.sh                             # interactive menu
./setup.sh --all                       # all four clients
./setup.sh --claude --codex            # pick clients via flags
./setup.sh --antigravity --no-plugins  # Antigravity skills, guidelines, subagents, and hooks
./setup.sh --all --with-plugins        # also install the curated plugins, no prompt
./setup.sh --codex --no-plugins --with-ub-tools  # Codex and the shared tools
./setup.sh --all --no-agents           # skip the subagents
./setup.sh --all --no-hooks            # skip the hooks
```

## Order and failures

Setup publishes skills, guidelines, subagents, hooks, optional ub-mode tools and optional plugins
in that order. After a failed step, setup continues with independent steps
and lists failures in the final summary (exit 1). Fix the cause and rerun
the same command.

`--no-plugins` works without vendor CLIs. With `--with-plugins`, each CLI
manages its own registrations and plugins. Setup tries independent installs
after a failure, preserves the CLI's diagnostic, and exits with an error
listing the affected plugins. The installed skills and guidelines remain
available while you resolve the failure and retry.

[Plugin catalog and setup commands](plugins.md)

For both previews and installs, setup reports a client's hook failure under
its own file and a shared script failure once under `Hooks`.
[Which changes survive a failure](#subagent-and-hook-installers)

## What happens to existing files

Skills are installed as profile copies and include their references and
scripts. Setup renders subagents from `agents/` and copies the hook scripts
into the profile, so the installed parts keep working if you move or delete
the clone.

`.installed-from` records the source path of each managed copy. Re-running
setup keeps identical copies, replaces changed ones in full
([Update](../README.md#update)), and converts links from earlier versions
that point to this clone. Other destinations move to a unique
`.bak-<timestamp>` path before the new copy takes their place. The backup
stays in the same skills folder, next to the new copy.

Setup writes to `~/.claude` and `~/.codex`. If `CLAUDE_CONFIG_DIR` or
`CODEX_HOME` points somewhere else, it prints a warning, because that client
will not read these copies.

### Skill copy limitations

- An empty folder without read permission inside a managed skill copy can
  stop setup from updating that copy.
- On macOS, if a file in a managed copy has the immutable `uchg` flag, the dry
  run can report success and the real update can remove part of the copy
  before it fails.
- After that failure, the next run moves what is left to a `.bak-*` folder
  and reinstalls the skill only if the failed removal deleted
  `.installed-from` (an immutable `.installed-from` makes the next run fail
  the same way).
- A system can refuse to rename a folder that has no write
  permission. There, setup cannot move such a folder to a backup when it
  did not install it: the dry run reports the move, and the real run
  reports the failure for that skill and leaves the folder as it was. This
  refusal was observed on macOS 15.7.9 on Intel in a CI leg that no longer
  runs. The suite reproduces the refusal with a substitute `mv`.
  [Hosted workflow runs](verification.md#hosted-workflow-runs)
- If the system refuses to move the prepared copy after setup has made a
  backup, the skill is absent and the previous contents stay intact in
  `<name>.bak-<timestamp>`. Setup reports the failure for that skill without
  naming the backup in the failure line. Run setup again to install the skill.

[Earlier runs](verification.md#earlier-runs)

## Write guarantees

### Profile lock

One real run per profile. Before its first write, setup opens `HOME` on file
descriptor 9 and takes an exclusive `flock()` on that folder through the
first helper that works: `python3`, `perl` or `flock`. All three lock the same
descriptor, so runs exclude each other whichever helper each one uses. The
lock belongs to the physical profile folder, so it holds across `TMPDIR`
values and paths that reach the same folder through a symlink. It writes
nothing and changes no `mtime`. The kernel releases the lock when the last
process holding the descriptor exits. If only the top-level shell receives
SIGTERM, the step already running can finish and the lock can remain held
until its wrapper exits. Send SIGTERM to the setup process group to interrupt
the Python publisher and trigger rollback. A second real run on the same
profile exits before writing anything, and so does a run that cannot take the
lock (no helper, unreadable `HOME`). `--dry-run` takes no lock. [Installer checks](verification.md#installer)

Vendor CLIs and the Python installers start without descriptor 9, so a
background process they leave behind cannot keep the lock. Network file systems may not honor `flock()`.

### Subagent and hook installers

Per-file publication guarantees are separate from recovery across clients.
Both `scripts/install_agents.py` and `hooks/install_hooks.py` validate
every planned target before writing and refuse malformed JSON (for hook
files and `installed.json`), hard links, non-regular files, and symlinks at
a target or in any existing folder above it, including `HOME` itself. Both
also check write and search access to the destination folder in both
`--dry-run` and real runs. A preview cannot predict a later write failure.
Each new or updated file is written to a synced temporary file in the same
folder. After rechecking the destination, the installer publishes the file
atomically with `os.replace` or uses `os.unlink` for a removal. New files
respect the process umask, updates preserve the existing mode, and
unchanged files keep their `mtime`.

Failure boundaries, exit codes and rollback depend on the entry point and
mode.

- **Project generator (`scripts/sync_project_configs.py`).** Validates and
  writes only this repository's project rule and agent projections. Its
  collision checks do not inspect or modify the user's profile.
  [Name collisions](subagents.md#name-collisions)
- **Direct subagent installer (`scripts/install_agents.py`).** Plans every
  selected client together before writing. With `--client all`, a collision
  such as a foreign Kiro file declaring a managed role refuses the entire
  plan with exit code 2 and leaves every selected profile untouched. A
  concurrent target change or publish failure triggers best-effort rollback
  of every target this run touched and exits 2.
- **Subagents through `setup.sh`.** Setup invokes
  `scripts/install_agents.py --client <client>` once per selected client.
  With `--all --no-plugins`, a foreign Kiro file declaring `change-reviewer`
  blocks Kiro's subagent installation. On this revision, setup preserves
  the foreign file, installs the other 18 managed role files and exits 1.
  After you resolve that collision, rerunning the same command installs
  all 24 managed files and exits 0.
- **Direct hook installer (`hooks/install_hooks.py`) in default mode.**
  Plans shared scripts, all selected client files and `installed.json`
  together before writing. A planning refusal exits 2 with nothing written.
  A publish failure or concurrent target change triggers best-effort
  rollback of every target this run touched, newest first, and exits 2.
- **Hook installer with `--per-client`.** Setup makes one call for all
  selected clients, including in a dry run. The installer plans each
  client's hook file independently and skips refused clients before writing.
  On installation it publishes shared scripts once, then the accepted client
  files. A local write failure triggers rollback for that client alone and
  lets the remaining clients finish.
  The direct command exits 2 on any client failure, and `setup.sh` reports
  each refused client and exits 1. If no client succeeds, the shared script
  changes from that run are rolled back too. A failure in the shared script
  step, a finalization error while updating `installed.json` or removing
  shared scripts on uninstall, or a handled termination signal can trigger
  wider best-effort rollback across every target this run touched.
- **Rollback limits and interruptions.** Rollback checks the published
  bytes and file identity before restoring or removing a file. It preserves
  and reports changes it detects. A simultaneous edit between the check
  and the restore can still be lost. An inherited ignored `SIGHUP` stays
  ignored under `nohup`. A handled `SIGINT`,
  `SIGTERM` or `SIGHUP` while publishing removes the active temporary file,
  ignores signals during best-effort rollback, and exits 128 plus the signal
  number. Stopping only the top-level `setup.sh` shell can leave the
  installer running. Killing the installer with `SIGKILL` bypasses rollback
  and can leave partial state. Retry with the same options after
  inspecting the affected files. A retry does not remove hidden temporary
  files left beside a destination by a killed process.
- **Retained registration state (`installed.json`).** `installed.json`
  records accumulated client registrations across runs. On a fresh install, a
  refused client gains no registration. After a successful Claude Code and
  Codex install, breaking Codex's configuration and rerunning in
  `--per-client` mode preserves the broken file, exits 2 (or 1 through
  `setup.sh`), and can leave the prior Codex registration alongside Claude
  Code's entry. Always use the command's exit status and diagnostics to
  assess the latest run.

[Hook installer and rollback](../hooks/README.md#installer) ·
[Subagent files setup does not manage](subagents.md#what-each-client-receives)

### Guidelines block

[How setup edits and publishes the guidelines block](guidelines.md#how-setup-edits-the-file)

## Dry run

```bash
./setup.sh --all --dry-run
```

`--dry-run` checks the selected destinations, reports which files would
change, and prints the requested plugin commands. It makes zero vendor CLI
calls and leaves the profile untouched. It still runs `python3 -I -B`
(no bytecode written) to plan subagents and hooks, with the same checks and
refusals as a real run.

Use `--with-plugins` in a dry run to see the plugin commands without signing in.
With `--with-ub-tools`, the preview lists the pinned revisions, dependencies,
manifest and wrappers. It checks destinations without running Git, pip or
the tools. It cannot test network access or the health of a Python environment.

## Gate tool notice

Setup prints a `ub-mode` gate tool notice
to standard output after `Pronto.` and the other closing lines when at least
one gate has no command on `PATH`. This applies to successful runs, real or
`--dry-run`. The notice is absent when every gate has a command. A preview
checks the current `PATH`, before any planned installation.

| Gate | Command on `PATH` |
| --- | --- |
| Complexity and CRAP | `crapper` |
| Duplication | `dryer` or `jscpd` |
| Mutation | `mutator` |

When all three gates lack a command, setup prints the following notice.

```text
Gates do ub-mode sem ferramenta no PATH: complexidade (crapper), duplicação (dryer ou jscpd), mutação (mutator).
Sem ferramenta, o ub-mode aplica esses gates por revisão, sem medição, salvo se o projeto tiver a sua.
Como instalar: docs/plugins.md#install-the-gate-tools.
```

The first line lists only the gates without a command. A name counts when
`command -v` resolves it to an executable file. The lookup runs no gate
program, makes no network request, installs nothing and keeps the setup exit
status.

[Installation steps](plugins.md#install-the-gate-tools) ·
[Quality gates](../skills/ub-mode/references/quality-gates.md) ·
[Installer verification](verification.md#installer)

- Setup matches a command by name, so an unrelated program with the same name
  satisfies the check.
- Setup reads the `PATH` of the shell that runs it. A client started another
  way can have a different one. Setup cannot see a tool that belongs to a
  project.
- A present tool does not mean a gate runs or fails. `dryer` exits 0 after
  any report. `crapper` exits 0 after a report unless a threshold option is
  passed. In the recorded Python project it exited 2 above `--threshold 1`.
  `crapper`, `dryer` and `mutator` each exited 1 without an analysis report
  when a parser dependency failed to import.
  `jscpd` exits 0 when it finds duplication unless a gate is set (an option
  such as `--threshold` or `--exit-code`, or a `boundaries` rule). Nothing in
  the harness runs the gates.
  [dryer README](https://github.com/unclebob/dryer#what-each-language-compares) ·
  [crapper README](https://github.com/unclebob/crapper#run) ·
  [jscpd exit codes](https://jscpd.dev/reference/exit-codes) ·
  [Gate tool verification](verification.md#plugins)
- The notice prints on every successful run while a gate has no command.
- A subagent that does not load the skill does not receive the action log
  sentence.

## Update and uninstall

Follow the steps in the README:
[Update](../README.md#update) · [Uninstall](../README.md#uninstall)

For a clone whose `origin` is a fork, use
`git fetch --tags https://github.com/felipe3246/gonzales-skills-harness.git`
because fetching the fork's tags can leave the update on an older release
even when the command exits 0.

### Keep edits across releases

Use the rebase below for this update and every later update. The README's
checkout leaves your branch, so running `./setup.sh` after that checkout
installs the release without your committed edits.
[Update](../README.md#update)

If you need to create `my-skill-edits`, choose one command for where your
edits are.

- If your edits are checked out, run `git checkout -b my-skill-edits`.
- If you already ran the README's checkout and left commits on `main`,
  run `git checkout -b my-skill-edits main`.
- If you left a detached commit, set `commit` to the SHA in Git's
  `git branch <new-branch-name> <SHA>` hint and run
  `git checkout -b my-skill-edits "$commit"`. `git reflog` shows the SHA
  again.

If `my-skill-edits` already exists and you are not on it, run
`git checkout my-skill-edits`. If Git refuses because of uncommitted edits,
run `git stash`, repeat the checkout, then run `git stash pop`.

With your branch checked out, stage and commit any uncommitted edits. For
an edit to `diagram-design`, use these commands. Staging the folder includes
files you added. Replace `skills/diagram-design` with every folder you
changed, separated by spaces. `git status` lists them.

```bash
git add skills/diagram-design &&
git commit -m "Keep my skill edits"
```

Fetch tags and rebase your branch onto the latest release. If `origin` is
a fork, use this repository's URL in place of `origin` in the fetch command.

```bash
git fetch --tags origin &&
git rebase "refs/tags/$(git tag --list 'v*' --sort=-version:refname |
  grep -m 1 -E '^v[0-9]+\.[0-9]+\.[0-9]+$')" my-skill-edits
```

If the rebase stops on a conflict, edit and stage each conflicted file
with `git add`, then run `git rebase --continue`. Run `git rebase --abort`
to return to the branch as it was before the rebase. `git rebase --skip`
drops your conflicting commit.

After the rebase succeeds, open a file you edited and confirm that your
change is there. If it is not, the branch started from the wrong place.
Run `git checkout -B my-skill-edits <start>` with the right start from the
list above, then repeat the rebase.

Then run `./setup.sh` again with the same options.

### Legacy glossary migration

This step applies only to projects that used the pre-1.0 `domain-modeling` or
`grill-with-docs` glossary convention. Rename only files created under that
convention, and check that the destination does not already exist before each
rename so any existing target file is preserved.

In each directory where those skills created a `CONTEXT.md`, verify that no
`GLOSSARY.md` exists there before running `git mv CONTEXT.md GLOSSARY.md`. If
a `GLOSSARY.md` already exists, keep it intact and reconcile the entries
manually.

If the project also used a context map under that convention, go to the
directory containing `CONTEXT-MAP.md`. Run
`git mv CONTEXT-MAP.md GLOSSARY-MAP.md` only if `GLOSSARY-MAP.md` is absent.
Keep an existing map intact and reconcile entries manually. Update the map's
links to point to the renamed `GLOSSARY.md` files.
