# Contributing

This guide explains how to report a problem, send a pull request, add a
skill, review an upstream update, use the project vocabulary, run the checks
and publish a release.

## Issues and pull requests

Report problems or propose changes in
[GitHub Issues](https://github.com/felipe3246/gonzales-skills-harness/issues).
When relevant, include the client and version and describe what you expected
and what happened.

For security reports, follow the private reporting steps in the
[security policy](SECURITY.md).

Submit ready changes through
[Pull requests](https://github.com/felipe3246/gonzales-skills-harness/pulls).
Opening an issue first is optional.

Describe the change in your PR. List the applicable
[project checks](AGENTS.md#verify-before-you-claim-done) you ran or, for a
docs-only PR, the links or commands you checked.

## Where to edit

[AGENTS.md](AGENTS.md#edit-only-the-canonical-sources) is the repository map
for coding agents in Claude Code, Codex, Kiro and Google Antigravity.

| Edit only this source | What it contains |
|---|---|
| `skills/` | One directory per skill, each with a `SKILL.md`. |
| `rules/` | File-scoped rules for this repository. The sync script writes generated copies to `.claude/rules/`, `.agents/rules/` and `.kiro/steering/`. |
| `guidelines/AGENTS.md` | The coding guidelines and `ub-mode` contract. Setup installs them in each client's instruction file in your profile. [Guidelines](docs/guidelines.md) |
| `agents/` | The six subagents (`researcher`, `coding-worker`, `change-reviewer`, `adversarial-reviewer`, `verifier` and `interface-designer`). The sync script writes generated copies to `.claude/agents/`, `.agents/agents/`, `.codex/agents/` and `.kiro/agents/`. Setup installs copies in your profile for each client with `scripts/install_agents.py`. [Subagents](docs/subagents.md) |
| `hooks/` | Hook scripts and their installer, `hooks/install_hooks.py`. [Hooks](docs/hooks.md) |

After changing `agents/` or `rules/`, run `python3 scripts/sync_project_configs.py`
and include the affected generated copies in your PR.
Follow the [documentation parity rule](rules/docs-parity.md) for docs
changes; it says how the documentation is organized.

Working records (specifications, implementation plans, research notes and
archived reviews) stay in local folders that `.gitignore` lists. Keep them
out of commits and out of links in tracked files. `tests/test_docs.py` fails
when a tracked file sits in one of those folders.

## Add a skill

1. Create `skills/<name>/SKILL.md` with a matching `name` and a `description`
   that says what it does and when to use it. For a skill that starts by name
   only, set `disable-model-invocation: true` in `SKILL.md` and add
   `agents/openai.yaml` with `policy.allow_implicit_invocation: false`; change
   both together. [Skill authoring rules](rules/skill-authoring.md)
   For a skill written by someone else, review its full contents first.
   [Review an upstream update](#review-an-upstream-update)
2. Add `<name>` as a symbolic link to `../../skills/<name>` in each of
   `.claude/skills/`, `.agents/skills/` and `.kiro/skills/`. Include all three in your PR.
3. Update the skill count in [What you get](README.md#what-you-get) and add a
   row to the [README catalog](README.md#skills). If the skill starts by name
   only, update the list and count of those skills there too.
4. Add a row to [How a skill starts](docs/skills.md#how-a-skill-starts) and to
   [What each skill needs](docs/skills.md#what-each-skill-needs). Add a row and
   detail notes when needed to
   [What each skill runs, fetches, sends and writes](docs/skills.md#what-each-skill-runs-fetches-sends-and-writes).
   Update the count and record the source and license in
   [Bundled materials](docs/references.md#bundled-materials).
5. Update the fixed skill counts in `tests/test_setup.py` (per client and
   across all four clients) and `tests/test_skill_payloads.py` (project skills).
6. Run the [checks](#run-the-checks). If they report an unlisted URL host,
   review it before adding it to `SKILL_URL_HOSTS` in `tests/test_integrity.py`.
   Update the skill count in the list of what the installer tests check.
   [Automated installer test summary](docs/verification.md#installer)

To remove a skill, undo each step and remove its entries from `SKILL_URL_HOSTS`
and `SKILL_URL_ALLOWLIST`. For a pinned skill, also remove its `SOURCES` entry
and its manifest rows. Installed copies stay in your profile until you
delete their folders. [Update](README.md#update)

## Review an upstream update

Use this review when updating a bundled file from upstream. When adding a
skill written by someone else, read the raw files to the last line. A rendered
preview hides HTML comments. Long runs of blank lines can push text below
the visible end of a file.

The checks compare the bytes of files listed in the manifest with upstream
and scan for patterns. Judging what the text asks an agent to do requires
reading it yourself.

Run `python3 .github/scripts/check_upstream.py --drift` to find candidates
for an update. Run it by hand with network access. The command writes
nothing in the clone and no workflow runs it. It prints the pinned commit
and the head commit of the default branch for each upstream repository,
with changed, added and removed paths for each bundled location. It exits
with 0 when every repository was read, regardless of drift. If any could
not be read, it names each one on standard error and exits with 1.
A repository with a bundled location that matches no regular file at the
pin counts as unreadable.
For a source that `TAGS` lists, check the repository's tags as well, because
the head includes commits no release has.

- The report compares with the head of the default branch only and does not
  list tags or releases.
- A path renamed inside a location appears as removed and added. A path
  moved out of the location appears only as removed.
- An added path is an upstream file this repository has not copied.
- The run downloads ten archives, about 79 MB on 2026-12-14.
- The report compares only the contents of regular files, so it omits
  symbolic links and files with only a mode change.

1. For an update, read the change between the old and new pins for the paths
   this repository bundles. For a pinned source, `SOURCES` gives the upstream
   repository, old pin and bundled upstream path. The new pin is the upstream
   commit you plan to take. The upstream paths of individual files also appear
   in the manifest's last column.
   [Source pins](.github/scripts/check_upstream.py) ·
   [Bundled materials](docs/references.md#bundled-materials) ·
   [Manifest](tests/data/upstream-identical.tsv)

   On GitHub, open `https://github.com/OWNER/REPO/compare/OLD..NEW`.
   The two dots compare the pins directly. If the page hides files or long
   diffs, or does not list a bundled path, run `git diff --text OLD..NEW -- PATH`
   in a clone of the upstream repository. Read every changed line of the
   bundled files.
   In a VirusTotal study, 62% of 6,637 malicious skills carried the entire
   attack in plain-language instructions.
   [VirusTotal study](https://blog.virustotal.com/2026/10/from-automation-to-infection-part-iii.html)
2. Look for six kinds of changes.

   - New or changed commands the skill asks the agent or the user to run.
     Look at every installer and download, and at package launchers such
     as `npx` or `uvx` that run a package without an exact version.
     A change to `drawio/scripts/validate-drawio.sh` or
     `diagram-design/scripts/self_check.py` changes code the Diagram validator
     hook runs after a matching file is written, without an instruction from
     the skill. [Diagram validator](docs/hooks.md#diagram-validator)
   - New hosts and changed URLs. The suite fails when it reads a URL host
     missing from the skill's list in `SKILL_URL_HOSTS`. The scan reads the
     host after `http://`, `https://`, `ws://`, `wss://` or `ftp://` wherever
     those characters appear, including inside a longer scheme. It matches
     those schemes in either case. It counts `/`, a backslash and `\/` as
     separators after the scheme. It also looks for scheme-relative URLs with
     `//` directly after a quote, a backtick, `(` or `=`. Read for bare host
     names, other schemes, URLs with fewer than two separators, and
     scheme-relative URLs in any other position or written with backslashes.
     Check for character references and escapes other than `\/` in the scheme,
     separators or host. Read code that assembles hosts at run time. Check new
     paths on listed hosts. Look closely at unusual punctuation in or just
     after a host. The scan reads common written forms, and a crafted URL
     can still pass. Add a host only after you know why the skill uses it.
     [Integrity tests](tests/test_integrity.py)
   - Text that asks the agent to skip a confirmation, hide output from the
     user, stay quiet about a step, or turn off a check or permission prompt.
   - Writes to files used in later sessions, such as instruction, memory or
     settings files, hook or MCP configuration, and shell profiles.
   - Reads of credentials, keys, environment files or other private data, and
     any step that puts user data into a request, a commit, an issue or a message.
   - Instructions fetched at run time. Look for steps that tell the agent
     to download text and follow it.

3. If a finding has no good reason, keep the old pin or leave the new skill out.
   If the change looks malicious, also report it to the upstream project.
   [Security policy](SECURITY.md)
4. Update the skill's row and detail notes when what it runs, fetches, sends
   or writes changes.
   [What each skill runs, fetches, sends and writes](docs/skills.md#what-each-skill-runs-fetches-sends-and-writes)
5. In the pull request, state which pins you compared, say that you read the
   change, and report what you found for each of the six points. For a new
   skill, give the source revision you reviewed. For a new skill copied from
   a public repository, add the source and commit to `SOURCES` and cite the
   same commit in [Bundled materials](docs/references.md#bundled-materials).
   Stage the new skill files and run `python3 .github/scripts/check_upstream.py --write`.
   After regenerating the manifest, read its diff. Name each file that lost
   its row, and each file of a new skill that has no row, and say why.

For pin and manifest changes, see [Run the checks](#run-the-checks).

Use the same review for upstream text you bring in again for `drawio`,
`reflect`, `ub-mode`, `verification-planning` or `guidelines/AGENTS.md`.
Among these, `SOURCES` lists only the `drawio` schema.
[Bundled materials](docs/references.md#bundled-materials)

## Vocabulary

| Word | Meaning |
|---|---|
| client | One of Claude Code, Codex, Kiro and Google Antigravity. |
| profile | The folders clients read in a user's home directory, including `~/.claude`, `~/.codex`, `~/.agents`, `~/.kiro`, `~/.gemini` and `~/.local/share/gonzales-harness/hooks/`. There is one profile per user, not one per client. The opposite of project. |
| project | A repository open in a client. |
| clone | Your local copy of this repository. |
| part | One of skills, guidelines, subagents, hooks or optional plugins. |
| starts by name / by request | The two ways a skill starts. You call it by name, or the model matches your request to its description. |
| guidelines | The always-on coding principles. Their content is called "principles", never "rules". |
| rule | A file in `rules/` that stays in the project and guides work on this repository. |
| plugin | A third-party package installed by a client's CLI. Kiro calls it a Power. |
| source / generated copy | The file you edit / the file a script writes from it. |
| managed / not managed | A file the installer wrote and recognizes by its marker / any other file. |
| mock API | A local substitute for the model API with prepared responses. |
| test profile | A temporary home directory used as the profile for a test. |

If a harness behaves unexpectedly, open an issue with the client version,
command or steps, expected behavior and actual result. Include a minimal
example when possible. [Report an issue](https://github.com/felipe3246/gonzales-skills-harness/issues)

## Run the checks

Run `python3 -B -m unittest discover -s tests` for the full suite.
Run the suite with `/usr/bin/python3` on macOS to cover Python 3.9.
Python 3.9 has older Unicode data, so its check is stricter for newer
emoji such as `U+1FAE9` followed by `U+FE0F`, which passes on Python 3.15.
The tracked-file checks in `tests/test_integrity.py` need a clone with its
`.git` folder or a linked worktree with its `.git` file. A source export
skips them.
The suite runs Git, uses `git init -b` in its fixtures, and was run with
Git 2.54.0.
The suite depends on Python's `pty` module and POSIX symbolic links, so a
passing run says nothing about Windows (native, Git Bash or WSL); Windows
support has to be stated separately. Run the other
[project checks](AGENTS.md#verify-before-you-claim-done) too.

The workflows run these checks on every pull request and on pushes to
`main`. [Hosted workflow runs](docs/verification.md#hosted-workflow-runs)

- The tests job runs the full suite on macOS and Ubuntu in three legs.
  It uses `macos-latest` with Python `3.x` and `ubuntu-24.04` with Python
  `3.x` and `3.9`. It checks generated configs, Bash syntax, an installer dry
  run in an empty test profile, and a clean working tree including ignored files.
  No leg runs Python 3.9 on macOS, an Intel Mac or macOS 15.
  [Installer requirements](docs/installer.md#requirements)
- The lint job runs ShellCheck, byte-compiles tracked Python with warnings
  as errors, and lints the workflows with actionlint and zizmor.
- The secrets job scans the working tree and Git history with Gitleaks.
- The upstream workflow checks the manifest against the pinned archives
  over the network. It runs weekly and on pull requests that change the
  bundled skills, the manifest, the checker, `docs/references.md` or the
  workflow file. A failed weekly run appears on the **Actions** tab and in
  GitHub's email to whoever last edited the schedule, with no issue opened
  automatically. GitHub disables scheduled workflows in public repositories
  after 60 days without repository activity. To re-enable this one, select
  it on the **Actions** tab and click **Enable workflow**. [GitHub documentation](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows#enabling-a-workflow)

The `require-ci` ruleset requires five GitHub Actions CI checks by name on
`main`: `tests (macos-latest, 3.x)`, `tests (ubuntu-24.04, 3.x)`,
`tests (ubuntu-24.04, 3.9)`, `lint` and `secrets`.
Update the ruleset in the repository settings when you rename a
job or a matrix leg or change the matrix. A missing required check blocks
merges. Code scanning runs from the repository settings through CodeQL
default setup without a workflow file. Push protection rejects a push
containing a detected secret, including one in a test fixture.
[Repository settings](docs/verification.md#repository-settings)

The offline workflow policy checks action pins, triggers, permissions,
inherited secrets and checkout credentials, and zizmor checks for injection
in `run:` steps in the lint job.

If you intentionally adapt a file listed in `tests/data/upstream-identical.tsv`,
delete its row. If that was the source's last row, remove its entry from
`SOURCES` in `.github/scripts/check_upstream.py`. If you update a file from
upstream, update the pin in `.github/scripts/check_upstream.py` and
`docs/references.md`, then run `python3 .github/scripts/check_upstream.py --write`.
This needs network access. Never edit a hash by hand. For a file documented
as an unchanged copy, restore it or update that statement and
`UNCHANGED_COPIES` in `tests/test_integrity.py` together.

If a file fails an integrity check, prefer removing the flagged construct
or dropping the executable bit from a script that should not run. If it
must stay, add or adjust its entry in `tests/test_integrity.py` and explain
why in the pull request.

- `EXECUTABLES` lists executable paths.
- `UNICODE_ALLOWLIST` and `COMMAND_ALLOWLIST` record the path, the code
  point or rule, and the exact count. Both require an upstream manifest row.
- `TRACKED_TOP_LEVEL` and `TRACKED_CONFIG_PATHS` list the allowed root
  entries and paths under the client folders and `.github/`.
- `RESOURCE_HOSTS` lists permitted hosts. Remote scripts also need an
  `integrity` attribute, as do links that preload scripts.
- `SKILL_URL_HOSTS` lists the URL hosts each skill's tracked text files name.
  Write each host in lower case without a port, user name, brackets or
  trailing dot, for example `localhost` or `::1`. Each listed host must
  still be named by that skill.
- `SKILL_URL_ALLOWLIST` records exceptions for unreadable URL hosts by path,
  rule and exact count. Each entry requires an upstream manifest row.
  The count records how many occurrences the exception covers without
  identifying them.
  When a file with an exception changes, read every unreadable URL in it again.
- `IMPORT_EXCEPTIONS` lists import exceptions by path.

The command scan prompts a review of each new occurrence it recognizes,
and a passing scan can still leave other command forms for review.
The markup check requires an `integrity` attribute only for remote scripts
and script preloads. The text scans skip a `.png` file if it starts with the
PNG signature and contains a NUL byte. Open each new or changed image as
part of review.
For the URL forms to check by hand, see
[Review an upstream update](#review-an-upstream-update).
The Python policy is a review aid for direct forms such as imports and calls.

Look up the action tag and its target commit before bumping a pin.

```sh
git ls-remote https://github.com/OWNER/REPO 'refs/tags/TAG' 'refs/tags/TAG^{}'
```

Pin the `^{}` line when it is present. Update the full commit SHA and
the tag in the trailing comment together. A downloaded tool's version
appears twice in its URL in `.github/workflows/ci.yml`. Update both
occurrences and the SHA-256 from the tool's release checksum file together.

Never test a change to `setup.sh`, `hooks/install_hooks.py` or
`scripts/install_agents.py` against your own profile. For a manual installer
check, including a dry run, create a test profile with `mktemp -d`. Run
`pwd -P` inside it to get the physical path for `HOME`: on macOS `/var` and
`/tmp` are symbolic links, and the installers refuse a link above `HOME`.
From the clone root, run the check with only that `HOME` and your `PATH` in
the environment (`env -i`) and with input from `/dev/null`. Remove the test
profile afterward.

## Publish a release

This repository has immutable releases enabled. Before publishing, run
this command and check that it prints `true`.
[Repository settings](docs/verification.md#repository-settings)

```sh
gh api repos/felipe3246/gonzales-skills-harness/immutable-releases --jq .enabled
```

Use `vMAJOR.MINOR.PATCH` tags for final releases only.

- **MAJOR.** People who installed must act after a change such as a skill removal or rename or a new install layout.
- **MINOR.** Additions.
- **PATCH.** Fixes and documentation.

Publishing is irreversible because the tag stays locked to its commit while
the release exists and its name can never be reused.

1. In a clone with this repository as `origin`, fetch tags and print the
   latest release tag on `origin`. Keep `latest` in the same shell for
   the remaining steps.

   ```sh
   git fetch --tags origin &&
   remote_tags=$(git ls-remote --tags --refs --sort=-version:refname origin) &&
   latest=$(printf '%s\n' "$remote_tags" | cut -f 2 | cut -d / -f 3- |
     grep -m 1 -E '^v[0-9]+\.[0-9]+\.[0-9]+$') &&
   printf '%s\n' "$latest"
   ```

   Both Git commands must succeed. If `origin` has no release tag, the block
   prints nothing and exits 1. Set `tag` to `v1.0.0` for the first release.
   For later releases, set `tag` to the new tag and confirm it is one MAJOR,
   MINOR or PATCH step after the printed tag.
2. Confirm that `tag` matches the release format and is available on `origin`.

   ```sh
   test "${tag:?set tag first}" = "$(printf '%s\n' "$tag" |
     grep -E '^v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$')" &&
   git ls-remote --exit-code --tags origin "refs/tags/$tag"
   echo "exit $?"
   ```

   The block must print only `exit 2`. `exit 1` means that `tag` is not a
   release tag such as `v1.2.3`. A printed ref and `exit 0` mean that the
   tag already exists on `origin`.
3. Set `commit` to the full SHA of the commit to release. Confirm that it
   is on `main` and that its required checks passed.

   ```sh
   git fetch origin refs/heads/main &&
   test "${commit:?set commit first}" = "$(git rev-parse --verify --quiet "${commit}^{commit}")" &&
   git merge-base --is-ancestor "$commit" FETCH_HEAD &&
   if [ -n "${latest?run step 1 first}" ]; then
     git merge-base --is-ancestor "refs/tags/$latest" "$commit" &&
     ! git merge-base --is-ancestor "$commit" "refs/tags/$latest"
   fi &&
   gh run list --commit "$commit" --workflow ci.yml -R felipe3246/gonzales-skills-harness
   ```

   The block must exit 0. It fails when `commit` is not a full SHA. For a
   later release, the commit must descend from the latest release commit
   and differ from it. The first release skips that check.
   The run list must show a completed push run on `main` with a `success`
   conclusion. Export `commit` and run the isolated dry run described in step 6.
   Compare the files and dry run with the catalog in `README.md` and the
   guides under `docs/`. Remove unreleased labels for changes this tag will
   ship. If any files need updating, merge the corrections into `main`, set
   `commit` to the new merge SHA and repeat step 3, including the CI check,
   before publishing.
   [Required checks](#run-the-checks) · [List workflow runs](https://cli.github.com/manual/gh_run_list)
4. Write release notes that say what changed and, for a MAJOR release,
   what people who installed must do. Set `notes` to the path to that file
   and publish.

   ```sh
   gh release create "${tag:?set tag first}" --target "${commit:?set commit first}" \
     --title "$tag" --notes-file "${notes:?set notes first}" -R felipe3246/gonzales-skills-harness
   ```

   The command must exit 0.
   [Create a release](https://cli.github.com/manual/gh_release_create)
5. Confirm that the first command prints `$commit` for the tag and that
   the second succeeds.

   ```sh
   git ls-remote origin "refs/tags/${tag:?set tag first}" &&
   gh release verify "$tag" -R felipe3246/gonzales-skills-harness
   ```

   [Verify a release](https://cli.github.com/manual/gh_release_verify)
6. Fetch the published tag with `git fetch origin tag "$tag"`, then run
   `git fetch origin refs/heads/main`. Compare `"$tag"` and the freshly
   fetched `main` (`FETCH_HEAD`). Export each revision with `git archive`
   into its own temporary directory. From each export, run
   `./setup.sh --all --dry-run` in a separate
   [test profile](#run-the-checks). Confirm that no vendor CLI runs and
   that the output matches the skills and subagent roles in that revision.
   Remove the temporary directories.

   Check each revision's guides and catalog under [What you get](README.md#what-you-get)
   and [Subagents](README.md#subagents). On `main`, make sure
   [Install](README.md#install) explains any differences from the published
   tag. Retire stale unreleased labels and obsolete tag links in `README.md`.
   Keep earlier release records in
   [Verification](docs/verification.md#releases) with their original revisions
   and observed counts.

GitHub prevents deletion of the tag and attached files while the release
exists. The attached files cannot be changed. You can still edit the title
and notes. Deleting the release lets you delete the tag. Fix mistakes in the
released files with a new PATCH release. A tag published with an incorrect
higher version can only be superseded by a higher version because clones
that already fetched it keep choosing it.
[Immutable releases](https://docs.github.com/en/code-security/supply-chain-security/understanding-your-software-supply-chain/immutable-releases)

## License contributions

License your original code and curation under the project's
[MIT License](LICENSE). For adapted work, retain required notices. Credit
the original authors, link to the upstream source, and record the applicable
license and terms in [References and credits](docs/references.md).
