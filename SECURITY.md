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

When a report about a bundled skill is confirmed, open a pull request to
remove the skill from `skills/` or restore the last reviewed pin. Explain
why in that pull request.

A skill removed from `skills/` stays in your profile when you run setup
again. Delete its folder for each client where you installed it.
[Update](README.md#update) · [Uninstall, step 2](README.md#uninstall)

## Client and upstream issues

Report a problem in a client or upstream project to that project too.
Each client's CLI installs its third-party plugins. [Plugins](docs/plugins.md)

## Checks and review

The project checks and upstream review help you assess a skill. A passing
run leaves the skill's behavior to verify.
[Run the checks](CONTRIBUTING.md#run-the-checks) ·
[Review an upstream update](CONTRIBUTING.md#review-an-upstream-update) ·
[What each skill runs, fetches, sends and writes](docs/skills.md#what-each-skill-runs-fetches-sends-and-writes)
