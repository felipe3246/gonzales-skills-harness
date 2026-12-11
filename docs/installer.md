# Installer

Use these options to choose what `setup.sh` installs and see how it handles
existing files in your profile.

## Requirements

- Bash 3.2 or later (macOS `/bin/bash` works).
- **Python 3.9 or later** as `python3` on `PATH` for subagents and hooks.
  With an older version or without `python3`, each enabled part fails for
  each selected client with its own diagnostic. Skills and guidelines still
  install. `--no-agents --no-hooks` needs no Python.
- For a real run, one lock helper on `PATH`: `python3` (any version), Perl
  with its core `Fcntl` module (shipped with macOS and most Linux
  distributions), or util-linux `flock`. With none of them, a real run stops
  before writing anything. `--dry-run` needs no lock helper.
- The installed hooks call `python3` every time the client runs them.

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
printed by the subagent and hook installers are in English. Only `y` or `Y`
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
./setup.sh --all --no-agents           # skip the subagents
./setup.sh --all --no-hooks            # skip the hooks
```

## Order and failures

Setup publishes skills, guidelines, subagents, hooks and optional plugins
in that order. Each part for each client is an
independent step: a failure is listed in the final summary (exit 1) and the
other steps still run, so a re-run after fixing the cause completes the
rest.

`--no-plugins` works without vendor CLIs. With `--with-plugins`, each CLI
manages its own registrations and plugins. Setup tries independent installs
after a failure, preserves the CLI's diagnostic, and exits with an error
listing the affected plugins. The installed skills and guidelines remain
available while you resolve the failure and retry.

[Plugin catalog and setup commands](plugins.md)

Hooks are planned in one `hooks/install_hooks.py --per-client` call for all
selected clients, in both modes. The shared scripts in
`~/.local/share/gonzales-harness/hooks/` are listed and published once,
before any registration. Each client's hook file is planned and published
on its own, so a refused client is reported in the summary under its own
file, and the others go ahead. `installed.json` lists only the clients whose
registration succeeded; no other client depends on them. A refusal of the
shared scripts concerns every client and is reported once, under `Hooks`.
The dry run prints the same per-file lines as the real run, with "would".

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
stays in the same skills folder, next to the new copy. When it is a skill
folder with the same `name`, which of the two Kiro and Antigravity show is a
[pending check](verification.md#pending-checks).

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
- Some macOS versions refuse to rename a folder that has no write
  permission. There, setup cannot move such a folder to a backup when it
  did not install it: the dry run reports the move, and the real run
  reports the failure for that skill and leaves the folder as it was.
  [Hosted workflow runs](verification.md#hosted-workflow-runs)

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
lock (no helper, unreadable `HOME`). `--dry-run` takes no lock. A run with the
real `flock` program is Pending. See [Verification status](verification.md#installer)
and [Pending checks](verification.md#pending-checks). Vendor CLIs and the
Python installers start without descriptor 9, so a background process they
leave behind cannot keep the lock. Network file systems may not honor `flock()`.

### Subagent and hook installers

The subagent and hook installers share one set of guarantees. They read
and validate every target before writing and refuse (nothing written for
that client) a malformed JSON file, a hard link, a non-regular file, or a
symlinked file or folder above it, including `HOME` itself. They publish
each file atomically. New files respect the process umask, updates preserve
the existing mode, and unchanged files keep their `mtime`. They also refuse,
in `--dry-run` too, a change in a folder that is not writable and searchable,
so the dry run and the real run fail on the same files. A target that
changes while they run, or a SIGINT, SIGTERM or handled SIGHUP while they
publish, stops the run, removes that run's temporary file and rolls back
that run's changes. An inherited ignored SIGHUP stays ignored under `nohup`.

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
