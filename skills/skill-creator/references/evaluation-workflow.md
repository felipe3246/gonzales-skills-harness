## Running and evaluating test cases

*Adapted from Anthropic's Skill Creator (`anthropics/skills`, revision `33375500bcea98d610eb30ce10ac4e59b89c390d`) for Gonzales Skills and Harness. This standalone reference updates paths to the grading and analysis instructions, documents the supported workspace layouts, commands, and validation recovery, and notes the limits of the current viewer template.*

This section is one continuous sequence — don't stop partway through. Run the test cases with the procedure below rather than a separate testing skill.

Put results in `<skill-name>-workspace/` as a sibling to the skill directory. Within the workspace, organize results by iteration (`iteration-1/`, `iteration-2/`, and so on). Within each iteration, give each test case an evaluation folder that keeps the `eval-` prefix, such as `eval-0/` or `eval-0-export/`, and store the descriptive `eval_name`, `eval_id`, and `prompt` in `eval_metadata.json` inside that folder. Don't create everything upfront — create folders as you go.

Use the flat single-run layout by default, with `grading.json` and `timing.json` beside `outputs/` in each configuration folder.

```text
iteration-N/
  eval-0-export/
    eval_metadata.json
    with_skill/
      outputs/
      grading.json
      timing.json
    without_skill/       (old_skill when improving an existing skill)
      outputs/
      grading.json
      timing.json
  benchmark.json
  benchmark.md
  feedback.json
```

Use `run-1/`, `run-2/`, and further `run-N/` subfolders inside a configuration folder only when running repetitions of that configuration, placing `outputs/`, `grading.json`, and `timing.json` inside each `run-N/` folder. Both the aggregator and the review viewer also read the legacy `iteration-N/runs/eval-*/` wrapper and custom configuration names. Do not mix flat files (`outputs/` or `grading.json`) with `run-N/` subfolders in the same configuration folder, and do not mix direct `eval-*` folders with a legacy `runs/eval-*` tree in the same iteration. The aggregator rejects mixed layouts. Do not name a configuration folder `delta`, because `run_summary` reserves that name for comparisons. Save `feedback.json` in the iteration folder (`<workspace>/iteration-N/feedback.json`) so later iterations can load it.

Keep auxiliary files separate from the run outputs. When the viewer finds configuration runs, it ignores a separate `outputs/` folder directly under the evaluation. A standalone evaluation with only its own `outputs/` can still be reviewed without a benchmark.

### Step 1: Spawn all runs (with-skill AND baseline) in the same turn

For each test case, spawn two subagents in the same turn — one with the skill, one without. This is important: don't spawn the with-skill runs first and then come back for baselines later. Launch everything at once so it all finishes around the same time.

**With-skill run:**

```
Execute this task:
- Skill path: <path-to-skill>
- Task: <eval prompt>
- Input files: <eval files if any, or "none">
- Save outputs to: <workspace>/iteration-<N>/eval-<ID>/with_skill/outputs/
- Outputs to save: <what the user cares about — e.g., "the .docx file", "the final CSV">
```

**Baseline run** uses the same prompt, and its configuration folder depends on whether you are creating or improving a skill.
- **Creating a new skill** uses no skill at all. Run the same prompt with no skill path and save outputs to `<workspace>/iteration-<N>/eval-<ID>/without_skill/outputs/`.
- **Improving an existing skill** uses the old version. Before editing, snapshot the skill (`cp -r <skill-path> <workspace>/skill-snapshot/`), then point the baseline subagent at the snapshot and save outputs to `<workspace>/iteration-<N>/eval-<ID>/old_skill/outputs/`.

Write an `eval_metadata.json` file in each evaluation directory (`eval-0/` or `eval-0-export/`), leaving `assertions` empty for now. Keep the `eval-` prefix on the folder name and put a descriptive `eval_name` inside `eval_metadata.json`. For repeated runs under `run-N/`, the review viewer looks for `eval_metadata.json` in the run directory first, then the configuration directory, then the evaluation directory, stopping at the `eval-*` boundary. If a new iteration changes prompts, write fresh `eval_metadata.json` files in the new iteration rather than assuming they carry over.

```json
{
  "eval_id": 0,
  "eval_name": "descriptive-name-here",
  "prompt": "The user's task prompt",
  "assertions": []
}
```

### Step 2: While runs are in progress, draft assertions

Don't just wait for the runs to finish — you can use this time productively. Draft quantitative assertions for each test case and explain them to the user. If assertions already exist in `evals/evals.json`, review them and explain what they check.

Good assertions are objectively verifiable and have descriptive names — they should read clearly in the benchmark viewer so someone glancing at the results immediately understands what each one checks. Subjective skills (writing style, design quality) are better evaluated qualitatively — don't force assertions onto things that need human judgment.

Update the `eval_metadata.json` files and `evals/evals.json` with the assertions once drafted. Also explain to the user what they'll see in the viewer — both the qualitative outputs and the quantitative benchmark.

### Step 3: As runs complete, capture timing data

When each subagent task completes, you receive a notification containing `total_tokens` and `duration_ms`. Save this data immediately to `timing.json` beside `outputs/` in the run directory.

```json
{
  "total_tokens": 84852,
  "duration_ms": 23332,
  "total_duration_seconds": 23.3
}
```

This is the only opportunity to capture this data — it comes through the task notification and isn't persisted elsewhere. Process each notification as it arrives rather than trying to batch them.

### Step 4: Grade, aggregate, and launch the viewer

Once all runs are done:

1. **Grade each run** — spawn a grader subagent (or grade inline) that reads [agents/grader.md](../agents/grader.md) and evaluates each assertion against the outputs. Save results to `grading.json` beside `outputs/` in each run directory (`<config>/grading.json` for a single run, or `<config>/run-N/grading.json` for repetitions). The `grading.json` expectations array must use the fields `text`, `passed`, and `evidence` (not `name`/`met`/`details` or other variants) — the viewer depends on these exact field names. For assertions that can be checked programmatically, write and run a script rather than eyeballing it — scripts are faster, more reliable, and can be reused across iterations. The review viewer can also display ungraded outputs when `grading.json` is absent, while aggregation requires valid grading for every discovered run.

2. **Aggregate into benchmark** — run the aggregation command from the installed `skill-creator` directory.
   ```bash
   python -m scripts.aggregate_benchmark <workspace>/iteration-N --skill-name <name>
   ```
   This writes `<workspace>/iteration-N/benchmark.json` and `<workspace>/iteration-N/benchmark.md` with pass rate, time, tokens, observation counts, and delta. Configuration order already comes from the aggregator, which places `with_skill` before `without_skill` or `old_skill` and sorts custom configuration names alphabetically after them. The name `delta` is reserved for comparisons. If you generate `benchmark.json` manually, keep that same order and follow [schemas.md](schemas.md).

   Input validation rejects empty workspaces, mixed layouts, the reserved configuration name `delta`, missing or invalid `grading.json` and unreadable or malformed `timing.json`. These errors name the path on stderr and leave both previous reports intact. A write failure can update only one report. After any error, fix the cause, rerun the command and check both reports before using them.

3. **Do an analyst pass** — read the benchmark data and surface patterns the aggregate stats might hide. See [agents/analyzer.md](../agents/analyzer.md) (the "Analyzing Benchmark Results" section) for what to look for, using the actual configuration names, comparison direction, and sample counts recorded in `benchmark.json`.

4. **Launch the viewer** from the installed `skill-creator` directory with both qualitative outputs and quantitative data.

   Local server flow (omit `--previous-workspace` on iteration 1, and pass `--previous-workspace <workspace>/iteration-<N-1>` on iteration 2+).
   ```bash
   nohup python eval-viewer/generate_review.py \
     <workspace>/iteration-N \
     --skill-name "my-skill" \
     --benchmark <workspace>/iteration-N/benchmark.json \
     > /dev/null 2>&1 &
   VIEWER_PID=$!
   ```

   **Cowork / headless / static HTML flow.** When no display is available or you want a standalone page without starting a server, use `--static <output.html>`.

   First iteration without `--previous-workspace`.
   ```bash
   python eval-viewer/generate_review.py <workspace>/iteration-1 \
     --benchmark <workspace>/iteration-1/benchmark.json \
     --static <workspace>/iteration-1/review.html
   ```

   Later iterations with `--previous-workspace` pointing to the previous iteration directory.
   ```bash
   python eval-viewer/generate_review.py <workspace>/iteration-2 \
     --benchmark <workspace>/iteration-2/benchmark.json \
     --previous-workspace <workspace>/iteration-1 \
     --static <workspace>/iteration-2/review.html
   ```

   In the static flow, clicking "Submit All Reviews" downloads `feedback.json`. Copy that file into `<workspace>/iteration-N/feedback.json` so the next iteration can read it with `--previous-workspace`.

5. **Tell the user where to review the results.** Give the local viewer URL or the path to the static HTML file. Explain that the Outputs tab accepts feedback and the Benchmark tab shows the comparison when a benchmark is available. Ask the user to let you know when they finish.

### What the user sees in the viewer

The "Outputs" tab shows one run at a time, ordered with `with_skill` before baseline runs for each evaluation, and keeps the relative run IDs used to match prior feedback and outputs across iterations.
- **Prompt** — the task that was given
- **Output** — the files the skill produced, rendered inline where possible
- **Previous Output** (iteration 2+) — collapsed section showing last iteration's output
- **Formal Grades** (if grading was run) — collapsed section showing assertion pass/fail
- **Feedback** — the local server saves comments as the reviewer types. When reviewing a static file offline, submit the reviews to download them before closing the page.
- **Previous Feedback** (iteration 2+) — their comments from last time, shown below the textbox

The "Benchmark" tab shows the stats summary, per-eval breakdowns, and analyst observations. Keep these limits of the current viewer template (`viewer.html`) in mind.
- The summary table compares only the first two configurations in `run_summary` (whose order already comes from the aggregator, with `with_skill` first and `delta` reserved for comparisons).
- Check `benchmark.json` and `benchmark.md` for all configuration columns when three or more configurations exist, and for per-metric observation counts (`count` in JSON and `n=` in Markdown), which the viewer summary table omits.
- When repetitions are uneven across evaluations or configurations, the viewer header shows `? runs per configuration` and the actual per-evaluation counts appear in the Analysis Notes section.

Navigation is via prev/next buttons or arrow keys. When done, the reviewer clicks "Submit All Reviews" to save `feedback.json` in `<workspace>/iteration-N/` (or download it in `--static` mode).

### Step 5: Read the feedback

When the user tells you they're done, read `<workspace>/iteration-N/feedback.json` (after copying the downloaded file there if you used `--static`). Each `run_id` joins the run's path relative to the iteration directory with `-`, such as `eval-0-with_skill` for flat runs or `eval-0-export-with_skill-run-1` for repeated runs.

```json
{
  "reviews": [
    {"run_id": "eval-0-with_skill", "feedback": "the chart is missing axis labels", "timestamp": "..."},
    {"run_id": "eval-1-with_skill", "feedback": "", "timestamp": "..."},
    {"run_id": "eval-2-with_skill", "feedback": "perfect, love this", "timestamp": "..."}
  ],
  "status": "complete"
}
```

Empty feedback means the user thought it was fine. Focus your improvements on the test cases where the user had specific complaints.

Kill the viewer server when you're done with it:

```bash
kill $VIEWER_PID 2>/dev/null
```
