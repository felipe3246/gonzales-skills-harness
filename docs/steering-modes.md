# Steering modes: output styles, per-run appends, model and effort

`setup.sh` installs skills, global guidelines, subagents and hooks in the
user profile. File-scoped rules live in the project. Two additional choices
control how the agent responds:

- a **persistent posture** that changes how the agent responds in every
  session until you switch it off (an output style in Claude Code);
- a **per-invocation addition**: text appended to one run only, for example
  an unattended CI job (`--append-system-prompt` in Claude Code).

Neither is enforced. The model follows both as instructions. A rule that must
hold every time belongs in a hook or a permission, as in the
[`reflect`](../skills/reflect/SKILL.md) decision tree.

This document records what each client documents and what was observed.
Unless a section says *observed*, the behavior is documented by the vendor
and has not been exercised in a session of this repository.

## Persistent posture: output styles (Claude Code)

An output style replaces or extends Claude Code's system prompt for every
message until you pick another one.
[Output styles](https://code.claude.com/docs/en/output-styles)

- **Prefer the built-ins.** Besides `Default`, Claude Code ships `Proactive`,
  `Concise`, `Explanatory` and `Learning`. Each of the four keeps the
  built-in software engineering instructions and adds its own.
- **Custom styles drop the coding instructions by default.** A Markdown file
  in `~/.claude/output-styles/` (user) or `.claude/output-styles/` (project)
  becomes a style. Without `keep-coding-instructions: true` in its
  frontmatter, it leaves out the section on scoping changes, comments and
  verification. Set it to `true` for any style used while coding. The field
  only matters on the full system prompt; the docs say to set
  `CLAUDE_CODE_SIMPLE_SYSTEM_PROMPT=0` to rely on it on every model.
- **Switching.** `/output-style <name>` (v2.1.269 and later) or `/config`,
  or `"outputStyle": "Explanatory"` in a settings file. The value is
  case-sensitive: `explanatory` silently gives `Default`.
- **Learning style or `/teach`?** `Learning` changes the current session:
  Claude explains its choices and leaves small pieces of code for you to
  write while the task gets done. The [`teach`](../skills/teach/SKILL.md)
  skill is a manual procedure that keeps learning files in the working
  directory across sessions. Use the style for practice inside real work, and
  the skill for a topic you study over several sessions.

`setup.sh` installs no output style and never sets `outputStyle`.

The other three clients document no output-style equivalent. Their
persistent instructions are the layers above: global guidelines, rules or
steering, and custom agents.

| Client | Persistent posture | Notes |
|---|---|---|
| Claude Code | Output style (built-in or custom) | A headless run included the selected custom style's text in the request |
| Codex | A config profile in `$CODEX_HOME/<name>.config.toml` with `developer_instructions`, selected with `-p <name>` | `codex exec -p <name>` included the selected profile's instructions in the request |
| Kiro | A custom agent (`kiro-cli chat --agent <name>`) or manual steering (`inclusion: manual`) | [Headless flags](https://kiro.dev/docs/cli/headless/) · [Steering](https://kiro.dev/docs/steering/) |
| Antigravity | A custom agent (`agy --agent <name>`) | [CLI reference](https://antigravity.google/docs/cli/reference) |

## Per-invocation addition: the unattended append

[`guidelines/unattended-append.md`](../guidelines/unattended-append.md) holds
short rules for a run nobody watches: do not stop to ask, stay inside the
task, never push or publish unasked, stop on a failing check instead of
weakening it, clean up and finish with a report. It complements the
"unattended runs" clause of the always-on guidelines and is **not**
installed. Pass it on each invocation that needs it, from your clone or from
a copy you keep elsewhere.

### Claude Code

```bash
claude -p --append-system-prompt-file guidelines/unattended-append.md "<task>"
```

- `--append-system-prompt` and `--append-system-prompt-file` add text to the
  end of the default system prompt in interactive and non-interactive mode,
  so the built-in coding instructions and your `CLAUDE.md`/`AGENTS.md` stay
  in place. [CLI reference](https://code.claude.com/docs/en/cli-reference)
- Subagents do not inherit that text. In `-p` mode, add
  `--append-subagent-system-prompt-file guidelines/unattended-append.md`
  (v2.1.261 and later; the text form needs v2.1.205). A forked subagent
  reuses the conversation's own prompt instead.
- For a loop such as the `ralph-loop` plugin, start the session that runs
  the loop with the flag; the loop continues in that same session. This
  combination has not been exercised here.
- *Observed in Claude Code 2.1.334:* the local Messages API received the
  complete unattended appendix alongside the installed guidelines and the
  `/reflect` skill. The fixture returned a fixed answer.

### Codex

```bash
codex exec -c developer_instructions="$(cat guidelines/unattended-append.md)" "<task>"
```

- `developer_instructions` is a top-level config key inserted as a
  `developer` role message; `-c key=value` overrides it for one run
  (`codex-rs/config/src/config_toml.rs`). The override **replaces** a
  `developer_instructions` already set in `config.toml` or a profile; it
  does not add to it. `AGENTS.md` files still load as usual.
- Subagents spawned from custom agent files use the `developer_instructions`
  of their own TOML file, applied verbatim
  (`codex-rs/core/src/agent/role.rs`).
- *Observed in Codex CLI 0.173.0:* the local Responses API received the
  complete appendix from `-c developer_instructions`, the installed
  guidelines and the `$reflect` skill. The fixture returned a fixed answer.

### Kiro CLI

The headless reference documents no flag that appends to the system prompt.
Two documented routes reach the same effect:

```bash
# Prepend the rules to the instruction read from stdin.
{ cat guidelines/unattended-append.md; printf '\n%s\n' "<task>"; } |
  kiro-cli chat --v3 --no-interactive

# Or keep them in a custom agent's prompt and select it.
kiro-cli chat --v3 --no-interactive --agent unattended "<task>"
```

The first route puts the rules in the user turn, not the system prompt.
[Headless mode](https://kiro.dev/docs/cli/headless/) — reserved for a manual
check; not exercised here.

### Antigravity CLI

The CLI reference documents no system-prompt append flag either:

```bash
agy -p "$(cat guidelines/unattended-append.md; printf '\n\n%s' "<task>")"
agy -p "<task>" --agent unattended      # a custom agent holding the rules
```

[Headless mode](https://antigravity.google/docs/cli/headless/) — reserved for
a manual check; not exercised here.

## The two dials: model and effort

Model and reasoning effort are independent. The four canonical agents leave
both choices to the client. Claude Code inherits the session settings.
Codex resolves its spawn and agent defaults before falling back to the
parent. Kiro uses its default model. Antigravity documents model inheritance.

| Client | Per run | Per subagent (`agents/*.md` override → native field) |
|---|---|---|
| Claude Code | `--model <alias or id>`, `--effort <level>` | `claude-model` → `model` (default `inherit`), `claude-effort` → `effort` (`low` … `max`; omitted = session level) |
| Codex | `-m <model>`, `-c model_reasoning_effort=<level>` | `codex-model` → `model`, `codex-effort` → `model_reasoning_effort` (omitted = spawn options, then `[agents]` defaults, then the parent) |
| Kiro | `--model <id>`, `--effort <level>` (`--model` wins over the agent's model) | `kiro-model` → `model` (omitted = Kiro's default model; no documented inherit value); no effort field |
| Antigravity | `--model <slug>` (see `agy models`), `--effort <level>` | `antigravity-model` → `model` (`flash` or `pro`; omitted = documented default `inherit`); no effort field |

No override is set in the four canonical agents. To change one, edit the
source in `agents/`, run `python3 scripts/sync_project_configs.py` for the
project copies, and re-run `./setup.sh` for the profile copies.
Sources: [Claude Code subagents](https://code.claude.com/docs/en/sub-agents) ·
[Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents) ·
[Kiro headless](https://kiro.dev/docs/cli/headless/) ·
[Antigravity headless](https://antigravity.google/docs/cli/headless/).

## Verification status

| Client | Observed | Pending |
|---|---|---|
| Claude Code 2.1.334 | With the full system prompt enabled, the `Doing tasks` section appeared with `Default`, `Learning` and a custom style setting `keep-coding-instructions: true`. An otherwise identical custom style omitting that field dropped the section. Both custom styles supplied their own text. A separate run included the complete unattended appendix. | Behavior with a live model |
| Codex CLI 0.173.0 | In a disposable `CODEX_HOME`, separate runs included the instructions selected by `-p` and the complete appendix supplied through `-c`. | Behavior with a live model |
| Kiro CLI | Documentation only | Both routes in a signed-in session (reserved for a manual check) |
| Antigravity CLI | Documentation only | Both routes in a signed-in session (reserved for a manual check) |
