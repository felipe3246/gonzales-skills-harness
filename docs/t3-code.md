# Using T3 Code

T3 Code is optional. You can run Claude Code, Codex, Kiro or Antigravity
directly after running `setup.sh`. The installer adds the collection to your
profile for the clients you select. Its guidelines tell agents to consult
`TEAMS.md` before delegating when the project has that file at its root.
[Installer](installer.md) ·
[Guidelines](guidelines.md#what-the-guidelines-say)

If you choose T3 Code, you install it separately and manage shared MCP
servers in its **Settings → Tools**. You decide which servers to register
and supply their credentials. `setup.sh` has no T3 Code installation option
and does not write its settings. [T3 Code tools](https://github.com/pingdotgg/t3code/blob/main/docs/user/tools.md)

The shared MCP settings and interface described below are Documented by T3 Code.
Charter use was Observed in one T3 session with a real model. The lead had
read the plan and included `TEAMS.md` and the task's acceptance criteria in
the review brief.
The guidelines are Installed in all four clients. Standalone native charter
discovery is Pending. [T3 delegation pilots](verification.md#t3-code-blind-role-pilots-and-runtime-verification) · [Pending checks](verification.md#pending-checks)

## Share an MCP server across clients

If you use Context7 in both Claude Code and Codex through T3 Code, register
`context7` once for the environment. Both clients then pick up the same
definition when their next sessions start. If only one project needs a
server, add it at project scope. A project can also disable an inherited
server by name or replace it with a different command or URL under the
same name. [Project overrides](https://github.com/pingdotgg/t3code/blob/main/docs/user/tools.md#per-project)

If you already maintain the same server in several clients, migrate one
client at a time.

1. In **Settings → Tools → Found in your agents**, choose the server and
   click **Add** once. Variable references carry over. Re-enter literal
   keys as **Secret** or sign in again for an OAuth server.
2. Temporarily disable the native entry in one client. Start a fresh
   session for that client in T3 Code, or choose **Restart agent session**
   in the command palette. Ask for an identifiable read, such as looking
   up a library in Context7. Check the tool name and result in the activity
   log. Repeat with each client that will rely on the shared entry.
3. Retire the duplicate entries once those reads succeed. If you also
   launch a client directly from the terminal, keep any native entry
   that standalone session needs. T3 Code loads its registrations alongside
   the client's own configuration. If setup installed the `context7` plugin
   (a Power in Kiro), remove it through the client's CLI and pass `--no-plugins`
   to later `./setup.sh` runs, because a run with plugins tries to install it again.
   [Plugins](plugins.md) · [Import and authentication](https://github.com/pingdotgg/t3code/blob/main/docs/user/tools.md) · [Restart a session](https://github.com/pingdotgg/t3code/blob/main/docs/user/composer.md#commands-and-skills)

Claude Code and Codex receive the environment's enabled servers. Kiro and
Antigravity receive them over ACP. An ACP agent without URL support can
use command-based servers and servers that T3 Code signed in to through
the MCP gateway (**Settings → Labs → MCP gateway**).
If a tool is missing, check the project override, the
**Sign in** notice and the server log for a missing environment variable.
[MCP server support](https://github.com/pingdotgg/t3code/blob/main/docs/user/tools.md#mcp-servers)

One registration can still start several processes. A command-based MCP
server may start a new process for each session. If parallel work slows
the machine, open **Settings → Maintenance → Diagnostics**. Compare running
processes and memory use with the lead agent alone and with its children
active. Disable unused servers for that project. [Diagnostics](https://github.com/pingdotgg/t3code/blob/main/docs/user/diagnostics.md#diagnostics-view)

## Write a project team charter

Create `TEAMS.md` at the repository root. Start with a task your team
repeats. Give each role a reason to be called, a scope it can edit and
something concrete to return. For example, a documentation writer can
own a change under `docs/` and return the revised instructions and the
links they checked. The lead agent owns the acceptance criterion and
checks the combined result.

This repository's charter describes its six subagents (including the two
read-only review roles) and provides a seven-field brief you can adapt. Keep
model selection in the request so the same role can run on any available
model. [Team charter](../TEAMS.md) ·
[Subagent roles](subagents.md#agent-roles)

Put a short pointer in the project's `AGENTS.md` or always-loaded steering
file so people can delegate without pasting the charter into every prompt.

> Before delegating, read `TEAMS.md` at the project root. Include its path
> and the decisions that apply to this task in the child's brief.

In this repository, `AGENTS.md` already contains that pointer. A personal
`CLAUDE.md` at the root can import it with `@AGENTS.md`. The installed
guidelines carry the conditional lookup into the Claude Code rules, the
Codex and Antigravity profile instructions and the Kiro steering file.
[Project instructions](../AGENTS.md#claudemd-coexistence) · [Verification status](verification.md#pending-checks)

## Delegate and review a change

Open **New thread** in the project and check the branch, model and
permission mode. Give the lead agent a result you can verify, as in this
request about the installer.

> Check whether the installer dry run preserves a temporary profile whose
> path contains spaces. If it fails, delegate the fix in its own worktree.
> Apply the fix in this checkout, then have a verifier repeat the check
> on the final diff. Return the command, the before-and-after comparison
> and the diff.

To pick a model for the implementation, type `@` and choose an available
model such as `@opus`. The lead thread keeps its current model. A provider's
native subagent can handle work within that provider. Ask for T3 Code
delegation when you need another provider or an isolated worktree.
[Start a thread](https://github.com/pingdotgg/t3code/blob/main/docs/user/thread-sidebar.md#start-a-thread) · [Subagents and delegation](https://github.com/pingdotgg/t3code/blob/main/docs/user/subagents.md)

A child started with `delegate_task` gets the task brief without the lead
thread's conversation. Specify where it can see the change. A shared
checkout includes local edits. A new worktree starts from the parent's
commit. For an uncommitted fix, send the patch or have the verifier use
the checkout containing it.

```text
BRIEF FOR   verifier, in the shared checkout containing the final diff
ROLE        Verify the change. Follow the ub-mode contract in guidelines/AGENTS.md.
GOAL        Check that the dry run preserves a profile whose path contains spaces.
CONTEXT     Read TEAMS.md, setup.sh and tests/test_setup.py. Follow the temporary
            HOME procedure in CONTRIBUTING.md to run ./setup.sh --all --dry-run.
DONE WHEN   The command exits with 0. The profile's file list and file contents
            are identical before and after the run.
DO NOT      Edit the code under review or use your real profile.
RETURN      Give the command, exit status and comparison. Report any difference.
            Remove your temporary files and confirm cleanup.
```

If the task should continue across turns, send `/goal <criteria>` in
Claude Code, Codex or OpenCode 2.2.5+. Antigravity supports goals when
its runtime offers them. In Kiro, put the criterion in the
initial request. [Goals](https://github.com/pingdotgg/t3code/blob/main/docs/user/composer.md#goals) · [Antigravity goals](https://github.com/pingdotgg/t3code/blob/main/docs/user/providers-antigravity.md#models-planning-and-goals)

Open a child's card or the **Agents** panel to follow its work. You can
message a T3-delegated child directly. Its approval requests also appear
in the parent thread. To steer a native subagent, message the parent.
On web or desktop, `/btw How does the test detect a new file?` opens a
side chat while the lead agent keeps working. `/side` does the same.
[Subagent approvals](https://github.com/pingdotgg/t3code/blob/main/docs/user/subagents.md) · [Side chats](https://github.com/pingdotgg/t3code/blob/main/docs/user/thread-sidebar.md#side-chats)

Review pending edits in **Diff → Uncommitted**, or select **Changes** to
compare the branch with its base. For this example, expand the test call
in the activity log and inspect the file comparison as well as the exit
status. If the comparison shows a file the dry run created, select the
line of the fix in the diff and send the lead agent the file's path and
the expected behavior.
[Diffs](https://github.com/pingdotgg/t3code/blob/main/docs/user/diffs.md) · [Activity log](https://github.com/pingdotgg/t3code/blob/main/docs/user/activity-log.md)
