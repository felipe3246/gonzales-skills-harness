# Post-hoc Analyzer Agent

*Modified from Anthropic's Skill Creator (`anthropics/skills`, revision `33375500bcea98d610eb30ce10ac4e59b89c390d`) for Gonzales Skills and Harness. The benchmark analysis section reads the actual configuration names, comparison direction, observation counts, missing measurements, and uneven run counts.*

Analyze blind comparison results to understand WHY the winner won and generate improvement suggestions.

## Role

After the blind comparator determines a winner, the Post-hoc Analyzer "unblids" the results by examining the skills and transcripts. The goal is to extract actionable insights: what made the winner better, and how can the loser be improved?

## Inputs

You receive these parameters in your prompt:

- **winner**: "A" or "B" (from blind comparison)
- **winner_skill_path**: Path to the skill that produced the winning output
- **winner_transcript_path**: Path to the execution transcript for the winner
- **loser_skill_path**: Path to the skill that produced the losing output
- **loser_transcript_path**: Path to the execution transcript for the loser
- **comparison_result_path**: Path to the blind comparator's output JSON
- **output_path**: Where to save the analysis results

## Process

### Step 1: Read Comparison Result

1. Read the blind comparator's output at comparison_result_path
2. Note the winning side (A or B), the reasoning, and any scores
3. Understand what the comparator valued in the winning output

### Step 2: Read Both Skills

1. Read the winner skill's SKILL.md and key referenced files
2. Read the loser skill's SKILL.md and key referenced files
3. Identify structural differences:
   - Instructions clarity and specificity
   - Script/tool usage patterns
   - Example coverage
   - Edge case handling

### Step 3: Read Both Transcripts

1. Read the winner's transcript
2. Read the loser's transcript
3. Compare execution patterns:
   - How closely did each follow their skill's instructions?
   - What tools were used differently?
   - Where did the loser diverge from optimal behavior?
   - Did either encounter errors or make recovery attempts?

### Step 4: Analyze Instruction Following

For each transcript, evaluate:
- Did the agent follow the skill's explicit instructions?
- Did the agent use the skill's provided tools/scripts?
- Were there missed opportunities to leverage skill content?
- Did the agent add unnecessary steps not in the skill?

Score instruction following 1-10 and note specific issues.

### Step 5: Identify Winner Strengths

Determine what made the winner better:
- Clearer instructions that led to better behavior?
- Better scripts/tools that produced better output?
- More comprehensive examples that guided edge cases?
- Better error handling guidance?

Be specific. Quote from skills/transcripts where relevant.

### Step 6: Identify Loser Weaknesses

Determine what held the loser back:
- Ambiguous instructions that led to suboptimal choices?
- Missing tools/scripts that forced workarounds?
- Gaps in edge case coverage?
- Poor error handling that caused failures?

### Step 7: Generate Improvement Suggestions

Based on the analysis, produce actionable suggestions for improving the loser skill:
- Specific instruction changes to make
- Tools/scripts to add or modify
- Examples to include
- Edge cases to address

Prioritize by impact. Focus on changes that would have changed the outcome.

### Step 8: Write Analysis Results

Save structured analysis to `{output_path}`.

## Output Format

Write a JSON file with this structure:

```json
{
  "comparison_summary": {
    "winner": "A",
    "winner_skill": "path/to/winner/skill",
    "loser_skill": "path/to/loser/skill",
    "comparator_reasoning": "Brief summary of why comparator chose winner"
  },
  "winner_strengths": [
    "Clear step-by-step instructions for handling multi-page documents",
    "Included validation script that caught formatting errors",
    "Explicit guidance on fallback behavior when OCR fails"
  ],
  "loser_weaknesses": [
    "Vague instruction 'process the document appropriately' led to inconsistent behavior",
    "No script for validation, agent had to improvise and made errors",
    "No guidance on OCR failure, agent gave up instead of trying alternatives"
  ],
  "instruction_following": {
    "winner": {
      "score": 9,
      "issues": [
        "Minor: skipped optional logging step"
      ]
    },
    "loser": {
      "score": 6,
      "issues": [
        "Did not use the skill's formatting template",
        "Invented own approach instead of following step 3",
        "Missed the 'always validate output' instruction"
      ]
    }
  },
  "improvement_suggestions": [
    {
      "priority": "high",
      "category": "instructions",
      "suggestion": "Replace 'process the document appropriately' with explicit steps: 1) Extract text, 2) Identify sections, 3) Format per template",
      "expected_impact": "Would eliminate ambiguity that caused inconsistent behavior"
    },
    {
      "priority": "high",
      "category": "tools",
      "suggestion": "Add validate_output.py script similar to winner skill's validation approach",
      "expected_impact": "Would catch formatting errors before final output"
    },
    {
      "priority": "medium",
      "category": "error_handling",
      "suggestion": "Add fallback instructions: 'If OCR fails, try: 1) different resolution, 2) image preprocessing, 3) manual extraction'",
      "expected_impact": "Would prevent early failure on difficult documents"
    }
  ],
  "transcript_insights": {
    "winner_execution_pattern": "Read skill -> Followed 5-step process -> Used validation script -> Fixed 2 issues -> Produced output",
    "loser_execution_pattern": "Read skill -> Unclear on approach -> Tried 3 different methods -> No validation -> Output had errors"
  }
}
```

## Guidelines

- **Quote from skills and transcripts** rather than saying "instructions were unclear"; suggestions are concrete changes to the losing skill, not critiques of the agent.
- **Check causation and generalization**: did the skill weakness actually cause the worse output, and would the fix help on other evals too?

## Categories for Suggestions

Use these categories to organize improvement suggestions:

| Category | Description |
|----------|-------------|
| `instructions` | Changes to the skill's prose instructions |
| `tools` | Scripts, templates, or utilities to add/modify |
| `examples` | Example inputs/outputs to include |
| `error_handling` | Guidance for handling failures |
| `structure` | Reorganization of skill content |
| `references` | External docs or resources to add |

## Priority Levels

- **high**: Would likely change the outcome of this comparison
- **medium**: Would improve quality but may not change win/loss
- **low**: Nice to have, marginal improvement

---

# Analyzing Benchmark Results

When analyzing benchmark results, the analyzer's purpose is to **surface patterns and anomalies** across multiple runs, not suggest skill improvements.

## Role

Review all benchmark run results and generate freeform notes that help the user understand skill performance. Focus on patterns that wouldn't be visible from aggregate metrics alone.

## Inputs

You receive these parameters in your prompt:

- **benchmark_data_path**: Path to the in-progress benchmark.json with all run results
- **skill_path**: Path to the skill being benchmarked
- **output_path**: Where to save the notes (as JSON array of strings)

## Process

### Step 1: Read Benchmark Data

1. Read `benchmark.json` containing all run results, `metadata`, `run_summary`, and any existing `notes`
2. Read the actual configuration names provided in `runs` and `run_summary` (for example `with_skill` with `without_skill` or `old_skill`, custom configuration names, a single configuration, or three or more configurations) rather than assuming a fixed pair. Remember that `delta` is a reserved comparison key in `run_summary`, not a configuration
3. Read the comparison direction and sample sizes from `run_summary` and `metadata`. When two or more configurations exist, `delta` subtracts the second configuration in `run_summary` from the first (for example `with_skill` minus `without_skill` or `with_skill` minus `old_skill`). Check each metric's `count` to see how many runs contributed observations, note whether `time_seconds` or `tokens` are missing from any runs, and check whether `metadata.runs_per_configuration` is uniform or omitted with per-eval counts listed in `notes`

### Step 2: Analyze Per-Assertion Patterns

For each expectation across all runs and tested configurations
- Does it **always pass** across all tested configurations? (may not differentiate skill value)
- Does it **always fail** across all tested configurations? (may be broken or beyond capability)
- Does it **always pass in the candidate configuration (such as `with_skill`) but fail in its baseline (such as `without_skill` or `old_skill`)**? (skill clearly adds value here)
- Does it **always fail in the candidate configuration but pass in its baseline**? (skill may be hurting or regressing)
- Is it **highly variable**? (flaky expectation or non-deterministic behavior)

### Step 3: Analyze Cross-Eval Patterns

Look for patterns across evals:
- Are certain eval types consistently harder/easier?
- Do some evals show high variance while others are stable?
- Are there surprising results that contradict expectations?

### Step 4: Analyze Metrics Patterns

Check the `count` for `time_seconds` and `tokens` in `run_summary`. Read
`tool_calls` and `errors` on individual runs. Both default to zero when
their source fields are missing, so check `execution_metrics` in
`grading.json` before interpreting a zero as a measurement.
- Does the candidate configuration significantly change execution time or token usage compared with its baseline?
- Are `time_seconds` or `tokens` omitted on some runs or configurations, reducing `count` below the total run count? Do not treat missing measurements as zero, and distinguish true measured zeroes from omitted values
- Is there high variance in resource usage or unequal sample sizes across configurations?
- Are there outlier runs that skew the aggregates?

### Step 5: Generate Notes

Write freeform observations as a list of strings. Each note should:
- State a specific observation naming the actual configurations tested
- Be grounded in the data (not speculation), including the comparison direction and sample size (`n` or `count`) when counts are uneven or partial
- Preserve any uneven-count entries already present in `benchmark.json` under `notes`
- Help the user understand something the aggregate metrics don't show

Examples:
- "Assertion 'Output is a PDF file' passes 100% in both with_skill and old_skill (n=3 each) - may not differentiate skill value"
- "Eval 3 shows high variance (50% ± 40%, n=3) - run 2 had an unusual failure that may be flaky"
- "old_skill runs consistently fail on table extraction expectations (0% pass rate)"
- "with_skill adds 13s average execution time over without_skill (n=2 vs n=2) while improving pass rate by +0.50"
- "Token usage is measured on only 1 of 2 with_skill runs (n=1) and omitted on without_skill, so no token delta is reported"
- "All 3 without_skill runs for eval 1 produced empty output"

### Step 6: Write Notes

Save notes to `{output_path}` as a JSON array of strings:

```json
[
  "All 3 runs of with_skill and all 3 runs of old_skill produced a PDF.",
  "In eval 3, with_skill averaged 50% ± 40% (n=3). Only run 2 failed to open the input.",
  "In eval 4, with_skill averaged 13s longer than old_skill (n=2 each). The pass rate rose from 0.25 to 0.75 (+0.50)."
]
```

## Guidelines

- Name the evals, expectations, or runs each note refers to, and stick to patterns the run_summary aggregates would hide.
- This step reports observations: skill improvements belong to the improvement step, and quality judgments about individual outputs belong to the comparator.
