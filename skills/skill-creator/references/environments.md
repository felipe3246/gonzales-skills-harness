# Environment-specific instructions

*Adapted from Anthropic's Skill Creator (`anthropics/skills`, revision `33375500bcea98d610eb30ce10ac4e59b89c390d`) for Gonzales Skills and Harness. This standalone reference adds the Python, PyYAML and writable-destination requirements for packaging, distinguishes the `present_files` delivery condition, and aligns Cowork static review paths and `feedback.json` placement with [evaluation-workflow.md](evaluation-workflow.md).*

Detail for [`../SKILL.md`](../SKILL.md) when you run in Claude.ai or Cowork.

## Claude.ai-specific instructions

In Claude.ai, the core workflow is the same (draft → test → review → improve → repeat), but because Claude.ai doesn't have subagents, some mechanics change. Here's what to adapt:

**Running test cases**: No subagents means no parallel execution. For each test case, read the skill's SKILL.md, then follow its instructions to accomplish the test prompt yourself. Do them one at a time. This is less rigorous than independent subagents (you wrote the skill and you're also running it, so you have full context), but it's a useful sanity check — and the human review step compensates. Skip the baseline runs — just use the skill to complete the task as requested.

**Reviewing results**: If you can't open a browser (e.g., Claude.ai's VM has no display, or you're on a remote server), skip the browser reviewer entirely. Instead, present results directly in the conversation. For each test case, show the prompt and the output. If the output is a file the user needs to see (like a .docx or .xlsx), save it to the filesystem and tell them where it is so they can download and inspect it. Ask for feedback inline: "How does this look? Anything you'd change?"

**Benchmarking**: Skip the quantitative benchmarking — it relies on baseline comparisons which aren't meaningful without subagents. Focus on qualitative feedback from the user.

**The iteration loop**: Same as before — improve the skill, rerun the test cases, ask for feedback — just without the browser reviewer in the middle. You can still organize results into iteration directories on the filesystem if you have one.

**Description optimization**: This section requires the `claude` CLI tool (specifically `claude -p`) which is only available in Claude Code. Skip it if you're on Claude.ai.

**Blind comparison**: Requires subagents. Skip it.

**Packaging.** Running `python -m scripts.package_skill <skill-directory> [output-directory]` from the installed `skill-creator` directory requires Python, PyYAML (imported by `scripts/quick_validate.py`) and a writable destination directory. The skill's Package and Present step runs only when the `present_files` tool is available, though you can run the module directly when those runtime requirements are met and let the user download the resulting `.skill` file.

**Updating an existing skill**: The user might be asking you to update an existing skill, not create a new one. In this case:
- **Preserve the original name.** Note the skill's directory name and `name` frontmatter field -- use them unchanged. E.g., if the installed skill is `research-helper`, output `research-helper.skill` (not `research-helper-v2`).
- **Copy to a writeable location before editing.** The installed skill path may be read-only. Copy to `/tmp/skill-name/`, edit there, and package from the copy.
- **If packaging manually, stage in `/tmp/` first**, then copy to the output directory -- direct writes may fail due to permissions.

---

## Cowork-Specific Instructions

If you're in Cowork, the main things to know are:

- You have subagents, so the main workflow (spawn test cases in parallel, run baselines, grade, etc.) all works. (However, if you run into severe problems with timeouts, it's OK to run the test prompts in series rather than parallel.)
- You don't have a browser or display, so run `python eval-viewer/generate_review.py <workspace>/iteration-N --benchmark <workspace>/iteration-N/benchmark.json --static <workspace>/iteration-N/review.html` from the installed `skill-creator` directory to write a standalone HTML file in the sibling workspace outside the skill folder instead of starting a server. Omit `--previous-workspace` on iteration 1 and pass `--previous-workspace <workspace>/iteration-<N-1>` on later iterations, following [evaluation-workflow.md](evaluation-workflow.md). Then share a link or path so the user can open the HTML in their browser.
- After running tests, generate the eval viewer with `generate_review.py` before you evaluate the outputs or revise the skill yourself. The human's review of the examples drives the next iteration, so it needs to reach them first.
- Without a running server, the viewer's "Submit All Reviews" button downloads `feedback.json` as a file. You may need to request access to the downloaded file first. Copy it into `<workspace>/iteration-N/feedback.json` in the current iteration folder before reading it, so the next iteration can load prior comments through `--previous-workspace`.
- Packaging through `python -m scripts.package_skill <skill-directory> [output-directory]` from the installed `skill-creator` directory requires Python, PyYAML and a writable destination directory. The skill's Package and Present step still checks whether the `present_files` tool is available before delivering the `.skill` file.
- Description optimization (`run_loop.py` / `run_eval.py`) should work in Cowork just fine since it uses `claude -p` via subprocess, not a browser, but please save it until you've fully finished making the skill and the user agrees it's in good shape.
- **Updating an existing skill**: The user might be asking you to update an existing skill, not create a new one. Follow the update guidance in the claude.ai section above.
