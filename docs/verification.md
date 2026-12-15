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

At `e2ee96a`, `setup.sh` installed the profile guards in a temporary home for
Claude Code 2.1.334 and Codex CLI 0.173.0. In an empty Git project, each
client denied a harmless `git commit --dry-run` carrying an AI trailer. In a
second project with both project and profile registrations, Claude Code hook
events reported two `PreToolUse:Bash` invocations and delivered one denial
visible to the model. In the headless Codex probe, `hooks/list` confirmed
trust for both Git guards, a transparent temporary `python3` launcher recorded
both guard script paths before running them, and the local Responses API
fixture received one denial visible to the model. When only the profile Git
guard was trusted in Codex, the same probe recorded one invocation of the
profile script and returned the same denial.

**Profile-only Git guard at `3ba15c3`.** A fresh disposable installation used
`--project` with `--use-profile-git-guard` for headless Claude Code 2.1.334
and Codex CLI 0.173.0, while each client kept its project source guard. After
the source export was removed, Codex used a trusted profile entry, the
launcher recorded one execution of the installed profile Git guard per client,
and each client returned one denial to its local API fixture for the test
commit. Separate empty-project runs confirmed the four
profile roles and the complete `researcher`, `reflect` and
unattended instructions.
[Project hook configuration](../hooks/README.md#opt-in-leave-the-git-guard-to-the-profile---use-profile-git-guard)

At `714c859`, a fresh installation repeated those checks and then restored
the portable configuration in the same disposable project. With all Codex
hook registrations trusted in each mode, its launcher recorded one Git
guard invocation in profile-only mode and two in portable mode. Claude Code
recorded the same counts. Each run returned one denial to the model fixture.

Tests with disposable profiles and local model fixtures observed the Git
guard in Claude Code and Codex, plus the scratch reminder in Claude Code. In
Codex the guard ran after its `/hooks` trust review.

**Guard failure checks on 2026-12-14.** The `de51200` working tree included
the staged guard and deadline changes and the local launcher update. Checks
used macOS 27.2.1 arm64, Git 2.54.0, Python 3.15.2 and 3.9.6, and
`/bin/sh` and `/bin/bash` (Bash 3.2.57 in both modes). These tests ran
against subprocess fixtures and disposable files.

- `LauncherTest.test_guard_lines_deny_and_other_events_do_not_without_python3`
  ran the generated profile and project commands under both shells with
  `git` and `grep` on `PATH` and `python3` missing. The guards denied in
  all four client formats, and other events returned 127 with empty stdout.
- `LauncherTest.test_script_result_passes_through_and_a_stopped_interpreter_is_one_denial`
  checked real script decisions, empty exit 0, and shims writing to both
  streams and exiting 1, 2 or 126. It checked the per-client behavior,
  a single denial where expected and discarded stdout from failed shims.
- `LauncherTest.test_other_events_keep_the_lines_generated_at_e944e1c`
  compared the nine other-event lines against the recorded digest from
  `e944e1c`.
- `E944e1cUpgradeTest.test_install_replaces_and_uninstall_removes_the_e944e1c_lines`
  compared the older project files byte for byte with the fixtures and
  verified that install replaces and uninstall removes the earlier commands
  in both scopes. Only the Claude Code `PreToolUse` handlers got
  `"onFailure": "block"`.
- `ProfileDeferralTest.test_only_the_current_registration_with_the_failure_key_defers`
  checked that the Claude Code project copy decides when its profile
  registration has the old command or lacks the failure key.
- `HookIoDialectTest.test_profile_command_is_shared_with_the_installer`
  checked profile command text and equality. In `ProjectHooksTest`,
  `test_project_hooks_are_valid_and_point_at_existing_scripts` checked the
  command text and scripts, and
  `test_committed_project_hook_files_match_the_installer` found all four
  regenerated project files unchanged on the next dry run.

`GuardFailureTest` checked invalid JSON and non-string tool names in both
guards. The Git cases also used empty stdin, a JSON array, a missing tool
name, deep command nesting, numeric `cwd`, numeric and missing commands,
and non-object tool input. The write cases also used a missing path and
non-object tool input. Both guards allowed other tools with no input, the
write guard allowed a shell call, the Git guard allowed a write call, and
the Git guard allowed empty strings, lists of words and shell argument lists
as readable commands. The earlier invalid-stdin assertion now lives in
`HookIoDialectTest.test_invalid_stdin_stays_non_blocking_outside_the_guards`,
which checked the three other hooks.

The deadline was also measured at its default 20 seconds
using a `git` shim that never answered. On the same system, the Claude Code
and Codex formats denied after 20.048 s and 20.058 s with Python 3.15.2,
and after 20.112 s and 20.111 s with Python 3.9.6. Claude Code's formatted
decision was JSON on stdout with exit 0, and Codex's was on stderr with
exit 2. The Kiro and Antigravity formats, a named-pipe message file and
open stdin were exercised only with the 1-second deadline in the test wrapper.
`GuardGitPolicyPushTest.test_failed_query_fails_safe` used a `git` stub that
failed one query at a time, the remote's push refspec and then the
default-branch lookup, and saw the failed-query reason in all four clients:
Claude Code and Antigravity asked, and Codex and Kiro denied.

No client session received these denials in these checks. `onFailure` was
checked in the generated files, and its execution in a client remains
unverified. Claude Code versions earlier than 2.1.295 were outside the run.

**Git hook approval checks on 2026-12-14.** In the checkout based on
`264de7b`, the eight new `GuardGitPolicyHookBypassTest` tests passed on
Python 3.15.2 and 3.9.6 with Git 2.54.0 on macOS 27.2.1 arm64. The tests
called the guard handler and ran the script with disposable Git repositories
and client payload fixtures. In a separate script run for a `--no-verify`
commit, the guard returned `ask` for Claude Code and `force_ask` for
Antigravity on stdout with exit 0, and exited 2 with the reason on stderr
for Codex and Kiro. Both full suites ran 597 tests and passed.

A separate runtime verification on 2026-12-14 used macOS 27.2.1 arm64,
Git 2.54.0 and Python 3.15.2 and 3.9.6. It ran Git 103 times with marker
hooks and observed the expected behavior for every table row and plan
decision. It fed 339 command lines through the four client formats using
the guard at `264de7b` and the changed guard, before short option groups in
`git config` were handled (2,712 runs). All 220 lines expected to ask did,
and all 54 unchanged forms kept their decision and reason. The other 65
lines fall under the named limits and were allowed by both guards. In a
further comparison, 119 ordinary lines kept their decision, and five
contrived lines that name `git` as an argument after an assignment or `env`
prefix asked more than at `264de7b`. Across the four formats, 49 malformed
or extreme inputs produced no tracebacks. The slowest ended in the
20-second deadline denial.

None of these checks ran in a client session.

Automated tests (`tests/test_hooks.py`) check the following, in temporary
profiles and repositories:

- the stdin and stdout shapes that each vendor's documentation describes;
- guard denials on unreadable input, exceptions, deadline expiry and
  interpreter failure, the per-client output, launcher upgrades from
  `e944e1c` and deferral to a current Claude Code profile guard;
- Git guard approval decisions for commands that skip Git hooks, with each
  recognized form tested directly and through `env`, `sudo`, assignment
  prefixes, `sh -c` and command substitutions in all four client formats,
  along with forms that keep their existing decisions;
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

**Gate tools in a scratch folder on 2026-12-14.** On macOS 27.2.1
(build `26B131`, `Darwin arm64`), `python3 --version` printed `3.15.2` and
`/usr/bin/python3 --version` printed `3.9.6`. The checkouts were `crapper`
`fdd0c01387e4211c74b23c2cdd11c06d90883838`, `dryer`
`ad371d460854b937039410d2c3889a4da94a753a` and `mutator`
`264dc965fa79b60942018143e7e323b517635a69`. The fixture was a Git project
with two similar Python functions and a test that created `tests-ran`.
The launcher probes used a scratch home, pip cache and project interpreter.
The fixture had no virtual environment of its own, so the coverage runner
used the scratch interpreter as `python3` on `PATH`. For the constrained
launches, `PIP_CONSTRAINT` pointed to a file containing
`tree-sitter-language-pack==1.29.0` while each checkout's `.venv` was rebuilt.

- With `/usr/bin:/bin` on `PATH`, `dryer demo.py` failed to install the
  editable checkout and printed `No module named dryer` (exit 1). It left a
  checkout `.venv` with Python 3.9.6. Running the launcher with 3.15.2 on
  `PATH` reused the stale environment and failed with the same message
  (exit 1). Deleting `.venv` let the launcher build a 3.15.2 environment and
  populate the pip cache. The installed `tree-sitter-language-pack` 2.2.0
  then raised `ImportError: cannot import name 'download'` (exit 1).
- `dryer demo.py` with the checkout on `PATH` and through an executable
  wrapper initially hit that import error (exit 1 each). A symbolic link
  also resolved to an executable file. It created `.venv` beside the link
  and printed `No module named dryer` after pip looked for a Python project
  in the link's folder (exit 1). The link and that environment were removed.
  With the 1.29.0 constraint, the first analysis timed out downloading the
  parser bundle with `Download error: Failed to read download body: timeout:
  global` (exit 1). The next checkout-on-`PATH` invocation and the
  wrapper each reported a duplicate at score `1.00` (exit 0). A fresh
  checkout `.venv` with the cached parser also reported that duplicate.
- `mutator --scan demo.py` from a checkout without neighboring `crapper`
  asked for it to be cloned next to `mutator` (exit 2). With that neighbor,
  `mutator` reached the parser import error (exit 1). A fresh launcher run
  constrained to 1.29.0 listed 16 mutation sites (exit 0).
- With 2.2.0, `dryer`, `crapper --no-coverage` and `mutator --scan demo.py`
  hit the parser import error (exit 1 each). They left neither `tests-ran`
  nor a report. `crapper --threshold 1`, `crapper` and `mutator demo.py`
  each ran the test and wrote `target/coverage/python/lcov.info` before the
  same error (exit 1 each). The project interpreter's `pip list` gained
  `coverage` 7.18.0 at the threshold run and stayed the same through the
  two default runs.
- With all three checkout environments rebuilt, the guide's three
  absolute-path commands ran from the fixture and each exited 0.
  `"$scratch/tools/crapper/crapper" --no-coverage` reported complexity `3`
  and coverage `N/A` for each function and wrote `.metrics/crap.edn`.
  `"$scratch/tools/dryer/dryer"` reported a duplicate and wrote
  `.metrics/dry.edn`. `"$scratch/tools/mutator/mutator" --scan demo.py`
  printed 16 sites and wrote no report. All three left no `tests-ran` or
  `target/`.
- With 1.29.0, `crapper --threshold 1` printed `CRAP threshold exceeded:
  3.0 > 1.0` and exited 2. Default `crapper` reported CRAP `3.0` and 87.5%
  coverage for each function and exited 0. Both wrote `.metrics/crap.edn`
  and the LCOV report and created `tests-ran`. `mutator demo.py` reported
  11 killed and five surviving mutations out of 16 (68.8%, exit 3),
  created `tests-ran` and wrote the LCOV report and
  `.metrics/mutate/demo.edn`. It left an empty `target/mutation-workers/`.
  `pip list` showed no additional packages through those three runs.
- `crapper --use-existing-coverage` wrote its metrics (exit 0) and left
  `tests-ran` absent. `mutator --use-existing-coverage demo.py` wrote its
  snapshot (exit 3) and created `tests-ran`. Both kept the input LCOV file's
  SHA-256. `mutator --no-coverage demo.py` created `tests-ran` and wrote a
  snapshot (exit 3) with no coverage file. With a `pytest.ini` fixture,
  `crapper` installed `pytest` 9.2.0 into the scratch project interpreter,
  ran one passing test and wrote metrics and coverage (exit 0).
- After `python -m pip uninstall -y coverage` in the project interpreter,
  `mutator demo.py` printed `Installing coverage for Python coverage`,
  installed `coverage` 7.18.0 and exited 3.
- For each run in the fixture, `git status --short --untracked-files=all
  --ignored` showed the two staged fixture files and the outputs above.
  Coverage runs also wrote Python bytecode and coverage data. The pytest
  run added `.pytest_cache/`. The scratch home held Apple Python bytecode
  and the parser bundle under `Library/Caches/tree-sitter-language-pack/v1.29.0/`.
  The XDG cache folder was absent.
- With the executable `dryer` symbolic link and the `crapper` and `mutator`
  checkout folders on `PATH`, `./setup.sh --all --dry-run` in a scratch
  profile exited 0 and printed no gate notice.
- The PyPI JSON endpoint for `dryer` returned HTTP 200 with version `1.0a1`
  and summary `coerce and serialize data structures`. The endpoint for
  `mutator` returned HTTP 200 with version `0.0.1` and summary `Mutates the
  value of a however nested dictionary using the callback function.` The
  `crapper` endpoint returned HTTP 404. The `jscpd` installation page and
  MIT license file returned HTTP 200.

The run did not install or run `jscpd` or exercise recovery from a legacy
`mutator` backup. [Gate tool installation](plugins.md#install-the-gate-tools)

**Second run of the guide on 2026-12-14.** Fresh checkouts of the three tools
at the same revisions ran in a separate scratch folder on the same machine, with the
same macOS and Python versions. A separate Git fixture recorded executions
of its unittest suite in `tests-ran`. The fixture had no virtual environment
of its own. The scratch `python3` on `PATH` initially held only pip 26.2.2.

- After cloning and creating the constraint file, the guide's three
  absolute-path commands ran in order and each exited 0. The first launch
  (`crapper --no-coverage`) took 82 s including the download of a
  27,670,133-byte parser bundle, with no timeout. The other checkouts reused
  the bundle in `Library/Caches/tree-sitter-language-pack/v1.29.0/` under the
  scratch home. `crapper` wrote `.metrics/crap.edn`. `dryer` reported a
  duplicate at score `1.00` and wrote `.metrics/dry.edn`.
  `mutator --scan demo.py` listed eight sites and added no files. The three
  commands left `tests-ran` absent and installed nothing into the scratch
  project interpreter.
- Fresh launches without `PIP_CONSTRAINT` installed `tree-sitter-language-pack`
  2.2.0 and all three exited 1 with `ImportError: cannot import name 'download'`.
  Rerunning `dryer` with the constraint reused 2.2.0 and hit the same error
  (exit 1). The launcher skipped pip because `.venv/bin/python` was already
  executable.
- The symbolic link passed the setup lookup expression (exit 0). Its
  launcher created `.venv` beside the link and printed `No module named
  dryer` (exit 1). The checkout on `PATH` and the executable wrapper each
  reported the duplicate (exit 0). `mutator --scan demo.py` without a sibling
  `crapper` asked for that checkout (exit 2).
- A first `dryer demo.py` launch with the constraint and Python 3.9.6 failed
  the editable install, left a 3.9.6 `.venv` and printed `No module named
  dryer` (exit 1). Switching to 3.15.2 on `PATH` reused the environment and
  exited 1 again. Deleting the checkout `.venv` and relaunching with 3.15.2
  produced the duplicate (exit 0).
- Default `crapper` ran the tests and wrote `.metrics/crap.edn`,
  `target/coverage/python/.coverage` and `target/coverage/python/lcov.info`.
  It reported CC `3`, coverage 100% and CRAP `3.0` for both functions (exit 0).
  `crapper --threshold 1` reported `3.0 > 1.0` (exit 2). Default
  `mutator demo.py` ran tests in the project and workers, wrote
  `.metrics/mutate/demo.edn` and left an empty `target/mutation-workers/`.
  It killed five of eight mutants with three survivors (62.5%, exit 3).
- `crapper --use-existing-coverage` reported 100% coverage from the report
  on disk and ran no tests (exit 0). `mutator --use-existing-coverage demo.py`
  ran tests with no coverage command in the log and the LCOV SHA-256
  unchanged (exit 3). `mutator --no-coverage demo.py` ran tests with no
  coverage command and left the `.coverage` and `lcov.info` modification
  times unchanged (exit 3). These three probes had `coverage` already
  installed in the scratch project interpreter.
- At the recorded revision, `crapper`'s `src/crapper/runners.py` selects
  `.venv/bin/python`, then `venv/bin/python`, then the `python3` on `PATH`.
  It looks for the first two in the nearest folder holding `pyproject.toml`,
  `setup.cfg`, `setup.py`, `pytest.ini` or `tox.ini`, otherwise in the project
  root. The fixture had those files only at its root.
  Default `crapper` and `mutator` each installed `coverage` 7.18.0 into the
  scratch interpreter when it was missing. With `pytest.ini`, `crapper`
  installed `pytest` 9.2.0 and ran two passing tests (exit 0). The
  `mutator --no-coverage --verbose demo.py` log showed the `mutator` checkout
  interpreter running tests in the project and the workers.
- The linked companion and `humanizer` repositories, pinned READMEs,
  Tree-sitter Language Pack 2.0.0 release notes and `jscpd` installation,
  exit-code and MIT license pages returned HTTP 200. The READMEs had the
  cited sections, and the release notes confirmed removal of `download`
  and `get_parser`. PyPI returned HTTP 200 for the unrelated `dryer` 1.0a1
  and `mutator` 0.0.1 packages and HTTP 404 for `crapper`.

The second run did not run setup itself, install or run `jscpd`, install
the PyPI lookalikes, run `uml-viewer` or `humanizer`, invoke `ub-mode`,
exercise a parser download timeout and retry, restore a legacy `mutator`
backup, install coverage into a global Python or run `mutator` with test
dependencies outside its chosen interpreter.

### Steering modes

Headless runs of Claude Code 2.1.334 and Codex CLI 0.173.0 at `e2ee96a`
sent the complete unattended appendix, installed guidelines and explicitly
invoked `reflect` skill to a local API fixture. Separate Codex runs selected
a profile with `-p` and passed the appendix through `-c`.

At `0c0ed1d`, Claude Code kept the `Doing tasks` section with the Default
and Learning styles and with a custom style setting `keep-coding-instructions: true`. Omitting that field dropped the section. Both custom styles supplied
their own text.

### Installer

**Optional ub-mode tools, December 15, 2026.** On macOS 27.2.1 arm64 with
Python 3.15.2, the local change on top of `88bf523` ran
`./setup.sh --codex --no-plugins --with-ub-tools` in a disposable home
whose path included spaces and an apostrophe. Git fetched the three
[documented commits](plugins.md#install-the-gate-tools). One virtual
environment contained the three programs, `tree-sitter` 0.27.0 and
`tree-sitter-language-pack` 1.29.0. With the profile's `.local/bin`
first on `PATH`, the three commands resolved to the new wrappers.

- In a temporary Git project containing two similar Python functions,
  `crapper --no-coverage` measured complexity 3 for each, `dryer` reported
  similarity 1.00 and `mutator --scan demo.py` listed four sites. The first
  two wrote `.metrics/crap.edn` and `.metrics/dry.edn`. This check did not
  run coverage or mutation tests.
- Repeating the install reported all four published files unchanged. File
  paths, sizes, modes and modification times under the tool and wrapper
  directories matched the first run. The preview left an empty profile empty.
- A pre-existing `~/.local/bin/dryer` containing `local tool` made both the
  preview and real run exit 1. The file survived, no tool directory appeared
  and the real run still installed the Codex guidelines.
- `tests/test_install_ub_tools.py` simulates Git, venv and pip offline and
  executes the wrappers against a stub interpreter. It checks argument
  forwarding, repeat runs, recovery after failure and refusal of conflicts.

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
- On 2026-12-14, in the working tree based on `209a400`, on macOS 27.2.1
  arm64 with Bash 3.2.57 and Python 3.15.2 and 3.9.6, `tests/test_setup.py`
  checked the gate tool notice on a restricted `PATH`. With no tools, real
  and dry runs printed all three lines after the last closing line, exited 0
  and left stderr empty. The dry run left the profile unchanged. With executable stubs for all
  gates, there was no notice and no stub ran. Either `dryer` or `jscpd` alone
  removed duplication from the notice. A non-executable file, a directory
  and a broken symlink did not satisfy their gates. A failed run printed
  no gate notice.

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

**Documentation consistency checks on December 13, 2026.** The full suites
ran on local tree `d98937c7` (base `001663b`) before this entry was added,
on macOS 27.2.1 with Bash 3.2.57. The tree identifier includes the new
tests and specification. The release comparison used a separate export.

- `python3 -B -m unittest discover -s tests -v` on Python 3.15.2 ran 568 tests,
  passed 565 and skipped 3 (the PyYAML-guarded packaging tests).
  `/usr/bin/python3 -B -m unittest discover -s tests -v` on Python 3.9.6 ran
  568 tests, passed 545 and skipped 23 (the same 3 PyYAML tests, 17 Python
  3.10+ Skill Creator viewer tests, 2 Python 3.11+ `tomllib` tests and 1 Python
  3.10+ `sys.stdlib_module_names` test).
- `PYTHONPATH=tests uv run --offline --no-project --isolated --with PyYAML python -B -m unittest -v test_skill_creator_packaging`
  with uv 0.11.6, Python 3.13.13 and PyYAML 6.0.4 ran 9 tests, passed 8
  (including `.skill` ZIP creation,
  exclusions, default output and validation refusal) and skipped 1 (the
  missing-PyYAML import check).
- `python3 -B scripts/sync_project_configs.py --check`, `/bin/bash -n setup.sh`,
  `shellcheck -S warning setup.sh skills/drawio/scripts/validate-drawio.sh`,
  `git diff --check` and in-memory `-W error` compilation of all 35 tracked and
  new Python files on Python 3.15.2 and Python 3.9.6 exited 0.
- `python3 -B .github/scripts/check_upstream.py` exited 0 and matched 259 files
  in `tests/data/upstream-identical.tsv` (down from 262 at `001663b` after the
  three adapted files).
- In a temporary profile (`env -i`, `HOME` set to its physical path, `PATH`
  set and stdin from `/dev/null`),
  `./setup.sh --all --dry-run` and `./setup.sh --all --dry-run --with-plugins`
  each exited 0, listed 24 new subagent definitions (with 0 and 23 dry-run
  plugin command lines) and left the profile empty. With the same isolation,
  `./setup.sh --all --dry-run` from a `git archive v1.1.1` export exited 0,
  listed 16 subagent definitions and left its profile empty.
- Link checks covered all 130 maintained tracked Markdown files (765 relative
  inline links), the new specification (63) and the ignored local plan (92)
  with zero errors. A clean export of tree `f852d081` with the specification
  and without the local plan also passed all 828 link checks. `README.md`
  measured 297 lines.
- Outside the offline suite, seven new GitHub URLs returned HTTP 200.
  The two repository files matched the cited revisions byte for byte.
  The five pinned Anthropic files contained the expected identifiers or
  headings.
- These checks used disposable profiles, synthetic fixtures and loopback
  server tests. They did not exercise live clients, a browser, hosted CI,
  Gitleaks, actionlint or zizmor.

**Upstream drift on December 14, 2026.** On macOS 27.2.1 (arm64) with Python
3.15.2, `python3 -B .github/scripts/check_upstream.py --drift` ran through a
download counter at `3116496` with the drift change still local. It exited 0,
reported five repositories and downloaded ten archives totaling 78,626,506
bytes (about 79 MB). The run left `git status --short` unchanged. These are
the head commits returned on December 14, 2026. For
`cathrynlavery/diagram-design`, pin `dc1ace47b99a419e42d01a03cb6ace5346efa8ae`
and head `649625125295c9befca4151a6c06838d2f735fd4` had 203 changed, 106
added and 0 removed paths. For `anthropics/skills`, pin
`33375500bcea98d610eb30ce10ac4e59b89c390d` and head
`c82f95bc9d46711013adb11f692bcd915f559ce0` had 0 changed, 0 added and 0
removed paths. For `mattpocock/skills`, pin
`24fe0ef7737efae15c87225755e9f6f5965e4888` (`v1.3.1`) and head
`dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf` had 9 changed, 0 added and 1
removed path. For `anthropics/claude-code`, pin
`dbdd79cebfae5891f5b0fab6f7773ea520d289a7` and head
`2c55fe5e315d38e9e8c85c6858621949471dbddf` had 0 changed, 0 added and 1
removed path. For `jgraph/drawio-mcp`, pin
`eebe7def96409a15511a51fda958f4a620c2300a` and head
`8b465de2f3a619014401651c8821c9935633c661` had 0 changed, 0 added and 0
removed paths.

**Final review fixes on December 14, 2026.** On macOS 27.2.1 (arm64) at
`0bc83f7` with the fixes still local, the full suite ran 615 tests on
Python 3.15.2 (`OK`, 3 skips) and 615 on Python 3.9.6 (`OK`, 25 skips).
On each interpreter, a separate run of the eight `UpstreamDriftTests`
passed using in-memory archives and mocked downloads.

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

On December 14, 2026, after `v1.1.1`, the CI matrix dropped
`macos-15-intel` with Python 3.9, and the suite removed the probe for a
refused rename. One setup test now asserts that the read-only
folder moves to a backup. Two others use a substitute `mv` in the test's
command folder to reproduce the two move refusals on every CI leg. All
three tests passed in local runs in the working tree based on `207bdd4`, on
macOS 27.2.1 arm64 with `/bin/bash` 3.2.57, using Python 3.15.2 and
`/usr/bin/python3` 3.9.6. No CI leg runs Python 3.9 on macOS, an Intel Mac
or macOS 15. The GitHub API reported run 48285338762 as created on
2026-12-09 (UTC). The preceding paragraphs describe the four-leg matrix and
the earlier version of that setup test, which probed for the refusal.

On December 15, 2026 (UTC), pull request #20 started the first CI run of
the three-leg matrix, at `6aa4d8f`. It passed `tests (macos-latest, 3.x)`,
`tests (ubuntu-24.04, 3.x)`, `tests (ubuntu-24.04, 3.9)`, `lint` and
`secrets`. The test logs show 615 tests in each leg, with three skipped in
the two Python 3.x legs and 25 skipped in the Python 3.9 leg. The upstream
check started by the same pull request also passed.
[Run 49453027497 at `6aa4d8f`](https://github.com/felipe3246/gonzales-skills-harness/actions/runs/49453027497) ·
[Upstream run 49453027454](https://github.com/felipe3246/gonzales-skills-harness/actions/runs/49453027454)

On December 15, 2026 (UTC), the push of the merge commit of pull request
#23 started run 49534701268 at `4a61010`, the commit of release `v1.2.0`.
It passed `tests (macos-latest, 3.x)`, `tests (ubuntu-24.04, 3.x)`,
`tests (ubuntu-24.04, 3.9)`, `lint` and `secrets`.
[Run 49534701268 at `4a61010`](https://github.com/felipe3246/gonzales-skills-harness/actions/runs/49534701268)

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
- On December 15, 2026, `tests (macos-15-intel, 3.9)` was removed from the
  `require-ci` ruleset (id 29280920) through the GitHub API, at the owner's
  request. A read after the edit showed the ruleset active on the default
  branch with an empty bypass list. It requires five checks from GitHub
  Actions: `tests (macos-latest, 3.x)`, `tests (ubuntu-24.04, 3.x)`,
  `tests (ubuntu-24.04, 3.9)`, `lint` and `secrets`. Pull request #20 then
  listed those five as its required checks.

### Releases

All four releases were published with GitHub CLI 2.106.0 without attached
files, reported `immutable: true` and a direct tag ref via the GitHub API, and
started no workflow run on publish. In all four checks before publication,
step 2 printed only `exit 2`. Step 3 exited 0 and listed the completed CI
push run on `main` with a `success` conclusion.
[Publish a release](../CONTRIBUTING.md#publish-a-release) ·
[Install](../README.md#install) · [Update](../README.md#update) ·
[Release policy](../SECURITY.md#supported-release) ·
[Original release detail](https://github.com/felipe3246/gonzales-skills-harness/blob/001663babb6bc58c8a9e51f1b801755fce9c809c/docs/verification.md#releases)

**`v1.0.0` (December 11, 2026).** Published from `a12d573` (pull request #13
merge on `main`). Pre-publish checks confirmed immutable releases (`true`),
returned empty output with exit 1 on step 1 because `origin` had no prior
release tag and verified CI run 48862545098. After `gh release create`
exited 0, `git ls-remote` matched the full SHA and `gh release verify` confirmed
`sha1:a12d57314e7478307fb32841d746a93d2a203f41` and its GitHub API
attestation, and the API showed `v1.0.0` as immutable and latest. Post-release
Install commands in zsh 5.9 (`git describe --tags --exact-match` printed
`v1.0.0`) and Update commands from `main` in Bash 3.2.57 both checked out
`a12d573`. `git rev-parse 'v1.0.0^{commit}'` matched the verified SHA, and
`./setup.sh --claude --dry-run` in an empty test profile exited 0 with no
writes. No release-to-release upgrade comparison was recorded for this
first release.

**`v1.1.0` (December 12, 2026, 00:14:43 UTC).** Published from `99a00f5` (pull
request #12 merge on `main`). Pre-publish checks confirmed immutable releases
(`true`), saw `v1.0.0` as the prior tag (one MINOR step before `v1.1.0`),
confirmed `99a00f5` descends from and differs from `v1.0.0` and verified CI
run 48902879169. After `gh release create` exited 0, `git ls-remote` matched the
full SHA and `gh release verify` confirmed
`sha1:99a00f5c0cba890a62584f6e375c1f74677998a2` and its GitHub API
attestation, and the API showed `v1.1.0` as immutable and latest. Post-release
Install commands in zsh 5.9 (`git describe --tags --exact-match` printed
`v1.1.0`), Update commands from `v1.0.0`
(`a12d573`) in Bash 3.2.57 and `git rev-parse 'v1.1.0^{commit}'` all matched
`99a00f5`. In an empty test profile (`env -i`, `HOME` set to the physical
profile path, `PATH` set and stdin from `/dev/null`), installing `v1.0.0`
with `./setup.sh --all --no-plugins` exited 0. After updating to `v1.1.0`,
`./setup.sh --all --no-plugins --dry-run` exited 0 and left every file's
SHA-256 unchanged. Running without `--dry-run` exited 0 and printed
`+ guidelines: atualizado` for all four clients. A before-and-after SHA-256
comparison of every profile file showed changes only to
`.claude/rules/project-guidelines.md`, `.codex/AGENTS.md`,
`.kiro/steering/project-guidelines.md` and `.gemini/AGENTS.md` (each gaining
the `TEAMS.md` instruction). The profile had no `.t3` folder. No separate
empty-profile `--claude --dry-run` was recorded for this release.

**`v1.1.1` (December 12, 2026, 18:22:52 UTC).** Published from `df35402` (pull
request #15 merge on `main`). Pre-publish checks confirmed immutable releases
(`true`), saw `v1.1.0` as the prior tag (one PATCH step before `v1.1.1`),
confirmed `df35402` descends from and differs from `v1.1.0` and verified CI
run 49007109939. After `gh release create` exited 0, `git ls-remote` matched the
full SHA and `gh release verify` confirmed
`sha1:df354026893e7148c959786074d7fcc0edcf9fe2` and its GitHub API
attestation, and the API showed `v1.1.1` as immutable and latest. Post-release
Install commands in zsh 5.9 (`git describe --tags --exact-match` printed
`v1.1.1`), Update commands from `v1.1.0`
(`99a00f5`) in Bash 3.2.57 and `git rev-parse 'v1.1.1^{commit}'` all matched
`df35402`, and `./setup.sh --claude --dry-run` from the Install clone exited 0
leaving an empty test profile unchanged. In an empty test profile (`env -i`,
`HOME` set to the physical profile path, `PATH` set and stdin from `/dev/null`),
installing `v1.1.0` with `./setup.sh --all --no-plugins` exited 0. After
updating to `v1.1.1`, `./setup.sh --all --no-plugins --dry-run` exited 0
and left every file's SHA-256 unchanged. Running without
`--dry-run` exited 0 and printed `+ skill-creator: atualizado` for all four
clients with no other `atualizado` line. A before-and-after SHA-256 comparison
of every profile file showed changes only to the four installed copies
of `skill-creator/eval-viewer/generate_review.py` under `.claude/skills/`,
`.agents/skills/`, `.kiro/skills/` and `.gemini/config/skills/` (each
byte-identical to `skills/skill-creator/eval-viewer/generate_review.py` at
`v1.1.1`). The profile had no `.t3` folder.

**`v1.2.0` (December 15, 2026, 12:06:17 UTC).** Published from `4a61010` (pull
request #23 merge on `main`). Pre-publish checks confirmed immutable releases
(`true`), saw `v1.1.1` as the prior tag (one MINOR step before `v1.2.0`),
confirmed `4a61010` descends from and differs from `v1.1.1` and verified CI
run 49534701268. The first attempt at step 1 stopped on an SSH connection
timeout to `origin` and was repeated. Before publication,
`./setup.sh --all --dry-run` from a `git archive` export of `4a61010` in an
empty test profile exited 0 with empty standard error and left the profile
empty. It listed 15 skills and six subagent roles for each of the four
clients, four hooks for Claude Code and three for each other client. After
`gh release create` exited 0, `git ls-remote` matched the full SHA and
`gh release verify` confirmed
`sha1:4a610104dd7d2e7726973ddc19e36565c6c092c0` and its GitHub API
attestation, and the API showed `v1.2.0` as immutable and latest. Post-release
Install commands in zsh 5.9 (`git describe --tags --exact-match` printed
`v1.2.0`), Update commands from `v1.1.1`
(`df35402`) in Bash 3.2.57 and `git rev-parse 'v1.2.0^{commit}'` all matched
`4a61010`, and `./setup.sh --claude --dry-run` from the Install clone exited 0
leaving an empty test profile unchanged. Exports of the tag and of the
freshly fetched `main`, which were the same commit, printed the same
`./setup.sh --all --dry-run` output in separate empty test profiles. `PATH`
held only `/usr/bin` and `/bin`, which contain no vendor CLI.

In an empty test profile (`env -i`, `HOME` set to the physical profile path,
`TMPDIR` set to a scratch folder, `PATH` set and stdin from `/dev/null`),
installing `v1.1.1` with `./setup.sh --all --no-plugins` exited 0. After
updating the same clone to `v1.2.0`, `./setup.sh --all --no-plugins --dry-run`
exited 0 and left every file's SHA-256 unchanged. Running without `--dry-run`
exited 0 with empty standard error. For all four clients it printed
`atualizado` for `diagram-design`, `reflect`, `skill-creator`, `ub-mode` and
the guidelines, `create (subagent)` for `change-reviewer` and
`adversarial-reviewer`, and `update (subagent)` for `coding-worker` and
`verifier`. It printed `update` for three hook scripts and for the four
client hook files. A before-and-after SHA-256 comparison of every profile
file showed eight files added (the reviewer files), none removed and 71
changed: 13 in each client's skill copies (8 in `skill-creator`, 2 in
`ub-mode`, 2 in `diagram-design`, 1 in `reflect`), the four guidelines files,
the eight `coding-worker` and `verifier` files, `lib/hook_io.py`,
`guard_git_policy.py`, `guard_canonical_sources.py` and the four client hook
files. Setup created no `.bak-*` folder. A second run exited 0 and left
every SHA-256 unchanged. These runs used macOS 27.2.1 arm64, Git 2.54.0 and
`/usr/bin/python3` 3.9.6. No client session was run, so the new Codex
`/hooks` review that the release notes describe was not observed.

## Earlier runs

An implementation plan for Antigravity and Kiro dated December 1, 2026
recorded these runs from before subagents and hooks. That plan is a working
record and is no longer part of the repository tree. The counts are from
that date.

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
