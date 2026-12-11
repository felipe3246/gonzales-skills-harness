# Security policy

This is a personal project.

## Supported release

The latest release is supported. `main` holds work for the next release.
[Install](README.md#install) · [Update](README.md#update)

This project's releases are immutable.
[Repository settings](docs/verification.md#repository-settings)

An immutable release has an attestation recording its tag, commit SHA and
release assets. Sign in to the GitHub CLI with `gh auth login`. Replace
`TAG` with the release tag to check the attestation.
[GitHub CLI sign-in](https://cli.github.com/manual/gh_auth_login)

```sh
gh release verify TAG -R felipe3246/gonzales-skills-harness
```

The output shows the commit the tag resolves to. Compare it with the output
of `git rev-parse 'TAG^{commit}'` in your clone, using the same tag in place
of `TAG`. Right after the README's checkout, `git rev-parse HEAD` prints
the same commit.
[Immutable releases](https://docs.github.com/en/code-security/supply-chain-security/understanding-your-software-supply-chain/immutable-releases) ·
[Verify a release](https://cli.github.com/manual/gh_release_verify)

## Report privately

Open the repository's **Security and quality** tab.
Use **Report a vulnerability** when GitHub offers it.
[Security and quality](https://github.com/felipe3246/gonzales-skills-harness/security)

If the button is unavailable, open an issue asking only for a private
channel. Keep the details of the problem for that channel.
[GitHub Issues](https://github.com/felipe3246/gonzales-skills-harness/issues)

## What to report

- A vulnerability in `setup.sh`, a hook script or another repository script.
- Malicious or unsafe instructions or code in a bundled skill, subagent,
  guideline or hook, including after an upstream change.
- A secret committed by mistake.

## Confirmed reports about bundled skills

When a report about a bundled skill is confirmed, the fix is a pull request
that removes the skill from `skills/`, returns it to its last reviewed
version, or patches the affected file and adds a change notice. The pull
request says why. The fix ships in a new release.

When the fix removes a skill, update your clone to the new release. Until
you do, `./setup.sh` can reinstall the skill. A client opening that clone
as a project can still load the skill. A skill removed from `skills/` stays
in your profile when you run setup again. Delete that skill's `<name>/`
folder from each client's skills folder where you installed it, such as
`~/.claude/skills/<name>/`.
[Skills folders](README.md#what-a-run-changes-in-your-profile) · [Update](README.md#update)

When the fix restores the last reviewed version or patches a file, update
your clone to the new release and run `./setup.sh` again with the same
options to replace the changed managed copy.
[Update](README.md#update)

## Client and upstream issues

Report a problem in a client or upstream project to that project too.
Each client's CLI installs its third-party plugins. [Plugins](docs/plugins.md)

## Checks and review

The project checks and the upstream review are review aids. Verifying what
a skill does takes evidence of its behavior beyond a passing run.
[Run the checks](CONTRIBUTING.md#run-the-checks) ·
[Review an upstream update](CONTRIBUTING.md#review-an-upstream-update) ·
[What each skill runs, fetches, sends and writes](docs/skills.md#what-each-skill-runs-fetches-sends-and-writes)
