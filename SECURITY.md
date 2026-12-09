# Security policy

This is a personal project.

## Supported branch

The supported branch is `main`. The project has no tagged releases.
Install and update from a clone of `main`.
[Install](README.md#install) · [Update](README.md#update)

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
that removes the skill from `skills/` or returns it to its last reviewed
version. The pull request says why.

When the fix removes a skill, run `git pull` in your clone. Until you do,
`./setup.sh` can reinstall the skill. A client opening that clone as a
project can still load the skill. A skill removed from `skills/` stays in
your profile when you run setup again. Delete that skill's `<name>/` folder
from each client's skills folder where you installed it, such as
`~/.claude/skills/<name>/`.
[Skills folders](README.md#what-a-run-changes-in-your-profile) · [Update](README.md#update)

When the fix restores the last reviewed version, run `git pull` in your
clone and run `./setup.sh` again with the same options to replace the
changed managed copy. [Update](README.md#update)

## Client and upstream issues

Report a problem in a client or upstream project to that project too.
Each client's CLI installs its third-party plugins. [Plugins](docs/plugins.md)

## Checks and review

The project checks and the upstream review are review aids. Verifying what
a skill does takes evidence of its behavior beyond a passing run.
[Run the checks](CONTRIBUTING.md#run-the-checks) ·
[Review an upstream update](CONTRIBUTING.md#review-an-upstream-update) ·
[What each skill runs, fetches, sends and writes](docs/skills.md#what-each-skill-runs-fetches-sends-and-writes)
