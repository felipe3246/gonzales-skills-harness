# JSON Schemas

*Modified from Anthropic's Skill Creator (`anthropics/skills`, revision `33375500bcea98d610eb30ce10ac4e59b89c390d`) for Gonzales Skills and Harness. The benchmark section reflects the local `iteration-N/benchmark.json` and `benchmark.md` output, including `eval_name`, configuration ordering, baseline delta direction, derived run counts, observation counts and omitted missing measurements.*

This document defines the JSON schemas used by skill-creator.

---

## evals.json

Defines the evals for a skill. Located at `evals/evals.json` within the skill directory.

```json
{
  "skill_name": "example-skill",
  "evals": [
    {
      "id": 1,
      "prompt": "User's example prompt",
      "expected_output": "Description of expected result",
      "files": ["evals/files/sample1.pdf"],
      "expectations": [
        "The output includes X",
        "The skill used script Y"
      ]
    }
  ]
}
```

**Fields:**
- `skill_name`: Name matching the skill's frontmatter
- `evals[].id`: Unique integer identifier
- `evals[].prompt`: The task to execute
- `evals[].expected_output`: Human-readable description of success
- `evals[].files`: Optional list of input file paths (relative to skill root)
- `evals[].expectations`: List of verifiable statements

---

## history.json

Tracks version progression in Improve mode. Located at workspace root.

```json
{
  "started_at": "2026-01-15T10:30:00Z",
  "skill_name": "pdf",
  "current_best": "v2",
  "iterations": [
    {
      "version": "v0",
      "parent": null,
      "expectation_pass_rate": 0.65,
      "grading_result": "baseline",
      "is_current_best": false
    },
    {
      "version": "v1",
      "parent": "v0",
      "expectation_pass_rate": 0.75,
      "grading_result": "won",
      "is_current_best": false
    },
    {
      "version": "v2",
      "parent": "v1",
      "expectation_pass_rate": 0.85,
      "grading_result": "won",
      "is_current_best": true
    }
  ]
}
```

**Fields:**
- `started_at`: ISO timestamp of when improvement started
- `skill_name`: Name of the skill being improved
- `current_best`: Version identifier of the best performer
- `iterations[].version`: Version identifier (v0, v1, ...)
- `iterations[].parent`: Parent version this was derived from
- `iterations[].expectation_pass_rate`: Pass rate from grading
- `iterations[].grading_result`: "baseline", "won", "lost", or "tie"
- `iterations[].is_current_best`: Whether this is the current best version

---

## grading.json

Output from the grader agent. Located at `<run-dir>/grading.json`.

```json
{
  "expectations": [
    {
      "text": "The output includes the name 'John Smith'",
      "passed": true,
      "evidence": "Found in transcript Step 3: 'Extracted names: John Smith, Sarah Johnson'"
    },
    {
      "text": "The spreadsheet has a SUM formula in cell B10",
      "passed": false,
      "evidence": "No spreadsheet was created. The output was a text file."
    }
  ],
  "summary": {
    "passed": 2,
    "failed": 1,
    "total": 3,
    "pass_rate": 0.67
  },
  "execution_metrics": {
    "tool_calls": {
      "Read": 5,
      "Write": 2,
      "Bash": 8
    },
    "total_tool_calls": 15,
    "total_steps": 6,
    "errors_encountered": 0,
    "output_chars": 12450,
    "transcript_chars": 3200
  },
  "timing": {
    "executor_duration_seconds": 165.0,
    "grader_duration_seconds": 26.0,
    "total_duration_seconds": 191.0
  },
  "claims": [
    {
      "claim": "The form has 12 fillable fields",
      "type": "factual",
      "verified": true,
      "evidence": "Counted 12 fields in field_info.json"
    }
  ],
  "user_notes_summary": {
    "uncertainties": ["Used 2023 data, may be stale"],
    "needs_review": [],
    "workarounds": ["Fell back to text overlay for non-fillable fields"]
  },
  "eval_feedback": {
    "suggestions": [
      {
        "assertion": "The output includes the name 'John Smith'",
        "reason": "A hallucinated document that mentions the name would also pass"
      }
    ],
    "overall": "Assertions check presence but not correctness."
  }
}
```

**Fields:**
- `expectations[]`: Graded expectations with evidence
- `summary`: Aggregate pass/fail counts
- `execution_metrics`: Tool usage and output size (from executor's metrics.json)
- `timing`: Wall clock timing (from timing.json)
- `claims`: Extracted and verified claims from the output
- `user_notes_summary`: Issues flagged by the executor
- `eval_feedback`: (optional) Improvement suggestions for the evals, only present when the grader identifies issues worth raising

---

## metrics.json

Output from the executor agent. Located at `<run-dir>/outputs/metrics.json`.

```json
{
  "tool_calls": {
    "Read": 5,
    "Write": 2,
    "Bash": 8,
    "Edit": 1,
    "Glob": 2,
    "Grep": 0
  },
  "total_tool_calls": 18,
  "total_steps": 6,
  "files_created": ["filled_form.pdf", "field_values.json"],
  "errors_encountered": 0,
  "output_chars": 12450,
  "transcript_chars": 3200
}
```

**Fields:**
- `tool_calls`: Count per tool type
- `total_tool_calls`: Sum of all tool calls
- `total_steps`: Number of major execution steps
- `files_created`: List of output files created
- `errors_encountered`: Number of errors during execution
- `output_chars`: Total character count of output files
- `transcript_chars`: Character count of transcript

---

## timing.json

Wall clock timing for a run. Located at `<run-dir>/timing.json`.

**How to capture:** When a subagent task completes, the task notification includes `total_tokens` and `duration_ms`. Save these immediately — they are not persisted anywhere else and cannot be recovered after the fact.

```json
{
  "total_tokens": 84852,
  "duration_ms": 23332,
  "total_duration_seconds": 23.3,
  "executor_start": "2026-01-15T10:30:00Z",
  "executor_end": "2026-01-15T10:32:45Z",
  "executor_duration_seconds": 165.0,
  "grader_start": "2026-01-15T10:32:46Z",
  "grader_end": "2026-01-15T10:33:12Z",
  "grader_duration_seconds": 26.0
}
```

---

## benchmark.json

Output from running `python -m scripts.aggregate_benchmark <iteration> --skill-name <name>` from the installed `skill-creator` directory. Located at `iteration-N/benchmark.json` alongside `iteration-N/benchmark.md` (or at the path passed to `--output` and its sibling `.md` file).

The example below is actual output from a flat single-run fixture (`eval-0-export/`) comparing `with_skill` against `old_skill`.

```json
{
  "metadata": {
    "skill_name": "sample",
    "skill_path": "<path/to/skill>",
    "executor_model": "<model-name>",
    "analyzer_model": "<model-name>",
    "timestamp": "2026-12-13T14:58:14Z",
    "evals_run": [
      0
    ],
    "runs_per_configuration": 1
  },
  "runs": [
    {
      "eval_id": 0,
      "eval_name": "Export",
      "configuration": "with_skill",
      "run_number": 1,
      "result": {
        "pass_rate": 0.75,
        "passed": 3,
        "failed": 1,
        "total": 4,
        "time_seconds": 4,
        "tokens": 800,
        "tool_calls": 0,
        "errors": 0
      },
      "expectations": [
        {
          "text": "field 0",
          "passed": true,
          "evidence": "report.txt"
        },
        {
          "text": "field 1",
          "passed": true,
          "evidence": "report.txt"
        },
        {
          "text": "field 2",
          "passed": true,
          "evidence": "report.txt"
        },
        {
          "text": "field 3",
          "passed": false,
          "evidence": "report.txt"
        }
      ],
      "notes": []
    },
    {
      "eval_id": 0,
      "eval_name": "Export",
      "configuration": "old_skill",
      "run_number": 1,
      "result": {
        "pass_rate": 0.5,
        "passed": 2,
        "failed": 2,
        "total": 4,
        "time_seconds": 4,
        "tokens": 800,
        "tool_calls": 0,
        "errors": 0
      },
      "expectations": [
        {
          "text": "field 0",
          "passed": true,
          "evidence": "report.txt"
        },
        {
          "text": "field 1",
          "passed": true,
          "evidence": "report.txt"
        },
        {
          "text": "field 2",
          "passed": false,
          "evidence": "report.txt"
        },
        {
          "text": "field 3",
          "passed": false,
          "evidence": "report.txt"
        }
      ],
      "notes": []
    }
  ],
  "run_summary": {
    "with_skill": {
      "pass_rate": {
        "mean": 0.75,
        "stddev": 0.0,
        "min": 0.75,
        "max": 0.75,
        "count": 1
      },
      "time_seconds": {
        "mean": 4.0,
        "stddev": 0.0,
        "min": 4,
        "max": 4,
        "count": 1
      },
      "tokens": {
        "mean": 800.0,
        "stddev": 0.0,
        "min": 800,
        "max": 800,
        "count": 1
      }
    },
    "old_skill": {
      "pass_rate": {
        "mean": 0.5,
        "stddev": 0.0,
        "min": 0.5,
        "max": 0.5,
        "count": 1
      },
      "time_seconds": {
        "mean": 4.0,
        "stddev": 0.0,
        "min": 4,
        "max": 4,
        "count": 1
      },
      "tokens": {
        "mean": 800.0,
        "stddev": 0.0,
        "min": 800,
        "max": 800,
        "count": 1
      }
    },
    "delta": {
      "pass_rate": "+0.25",
      "time_seconds": "+0.0",
      "tokens": "+0"
    }
  },
  "notes": []
}
```

### Fields

- `metadata` holds run-level benchmark metadata.
  - `skill_name` is the name of the skill.
  - `skill_path` is the path to the skill directory.
  - `timestamp` is the UTC ISO-8601 generation timestamp.
  - `evals_run` is the sorted list of numeric evaluation IDs found in the workspace.
  - `runs_per_configuration` is derived from observed runs per evaluation and configuration. When counts are uneven across evaluations or configurations, this field is omitted and actual per-eval counts are appended to `notes` (for example `Eval 0 — with_skill=2, without_skill=1`).
- `runs[]` holds every individual run in display order.
  - `eval_id` is the numeric evaluation identifier from `eval_metadata.json`, falling back to the `eval-N` directory number or index.
  - `eval_name` is the human-readable evaluation name from `eval_metadata.json`, falling back to the evaluation directory name. The viewer uses it as a section header.
  - `configuration` is the configuration directory name. Standard pairs use `with_skill` with `without_skill` (for a new skill) or `old_skill` (for improving an existing skill). Custom configuration names are preserved in alphabetical order after preferred names (`with_skill`, `without_skill`, `old_skill`). The viewer uses this exact field name for grouping.
  - The aggregator skips the auxiliary directories `inputs/` and `outputs/`. It rejects a configuration named `delta` because `run_summary` reserves that key for comparisons. Rename the configuration directory and rerun the command.
  - `run_number` is the integer run number (`1` for a flat single-run configuration directory, or `N` for `run-N/`).
  - `result` is a nested object with `pass_rate`, `passed`, `failed`, `total`, `tool_calls`, and `errors`, plus `time_seconds` and `tokens` when measured. The per-run fields `tool_calls` and `errors` default to zero when their source fields are missing from `execution_metrics`. Neither has a summary count.
  - `time_seconds` comes from `grading.json` (`timing.total_duration_seconds`) and falls back to sibling `timing.json`. `tokens` comes independently from `timing.json` (`total_tokens`) and never falls back to `execution_metrics.output_chars`. Both metrics retain measured zeroes and are omitted when unmeasured.
  - `expectations` is the list of graded assertions from `grading.json`, preserving `text`, `passed`, and `evidence`.
  - `notes` lists uncertainties, review flags, and workarounds from `grading.json`.
- `run_summary` holds aggregate statistics per configuration in display order, followed by an optional `delta` entry.
  - Name the candidate `with_skill` to compare it against a standard baseline. Standard names precede custom names, so a pair named `new_skill` and `old_skill` yields `old_skill` minus `new_skill`.
  - Each configuration object contains `pass_rate`, and includes `time_seconds` and `tokens` only when at least one run measured that metric. Every metric object reports `mean`, `stddev`, `min`, `max`, and `count`, where `count` is the number of observed runs included in those statistics.
  - `delta` subtracts the second displayed configuration from the first (`with_skill` minus `without_skill`, `with_skill` minus `old_skill`, or the first two custom configurations in alphabetical order). A higher `with_skill` pass rate such as `0.75` against `0.50` produces `"+0.25"`. `delta` is omitted when only one configuration is present, and an individual metric is omitted from `delta` if either compared configuration has no measurements for it.
- `notes` holds uneven-count records generated by the aggregator and freeform observations added by the analyzer.

### benchmark.md

The aggregator writes `iteration-N/benchmark.md` from the same benchmark object published to `benchmark.json`. Below is the Markdown report produced from the same flat fixture.

```markdown
# Skill Benchmark: sample

**Model**: <model-name>
**Date**: 2026-12-13T14:58:14Z
**Evals**: 0 (1 run each per configuration)

## Summary

| Metric | With Skill | Old Skill | Delta (With Skill minus Old Skill) |
| --- | --- | --- | --- |
| Pass Rate | 75% ± 0% (n=1) | 50% ± 0% (n=1) | +0.25 |
| Time (s) | 4.0 ± 0.0 (n=1) | 4.0 ± 0.0 (n=1) | +0.0 |
| Tokens | 800 ± 0 (n=1) | 800 ± 0 (n=1) | +0 |
```

Each summary cell formats `mean ± stddev (n=<count>)` and uses `—` when a configuration or delta has no measurement. Every configuration appears as its own column in display order. When at least two configurations exist, the final column header names the two compared operands (`Delta (<First> minus <Second>)`), making the comparison pair explicit even when three or more configurations are present. When only one configuration exists, the `Delta` column is omitted. When run counts vary, the `Evals` line points to the `Notes` section where per-eval counts are listed.

**Important.** The viewer reads these exact field names. Using `config` instead of `configuration`, placing `pass_rate` at the top level instead of inside `result`, or omitting `text`, `passed`, and `evidence` in `expectations` causes the viewer to show missing or zero values. Always match this schema when generating `benchmark.json` manually.

---

## comparison.json

Output from blind comparator. Located at `<grading-dir>/comparison-N.json`.

```json
{
  "winner": "A",
  "reasoning": "Output A provides a complete solution with proper formatting and all required fields. Output B is missing the date field and has formatting inconsistencies.",
  "rubric": {
    "A": {
      "content": {
        "correctness": 5,
        "completeness": 5,
        "accuracy": 4
      },
      "structure": {
        "organization": 4,
        "formatting": 5,
        "usability": 4
      }
    },
    "B": {
      "content": {
        "correctness": 3,
        "completeness": 2,
        "accuracy": 3
      },
      "structure": {
        "organization": 3,
        "formatting": 2,
        "usability": 3
      }
    }
  },
  "output_quality": {
    "A": {
      "score": 9,
      "strengths": ["Complete solution", "Well-formatted", "All fields present"],
      "weaknesses": ["Minor style inconsistency in header"]
    },
    "B": {
      "score": 5,
      "strengths": ["Readable output", "Correct basic structure"],
      "weaknesses": ["Missing date field", "Formatting inconsistencies", "Partial data extraction"]
    }
  },
  "expectation_results": {
    "A": {
      "passed": 4,
      "total": 5,
      "pass_rate": 0.80,
      "details": [
        {"text": "Output includes name", "passed": true}
      ]
    },
    "B": {
      "passed": 3,
      "total": 5,
      "pass_rate": 0.60,
      "details": [
        {"text": "Output includes name", "passed": true}
      ]
    }
  }
}
```

---

## analysis.json

Output from post-hoc analyzer. Located at `<grading-dir>/analysis.json`.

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
    "Included validation script that caught formatting errors"
  ],
  "loser_weaknesses": [
    "Vague instruction 'process the document appropriately' led to inconsistent behavior",
    "No script for validation, agent had to improvise"
  ],
  "instruction_following": {
    "winner": {
      "score": 9,
      "issues": ["Minor: skipped optional logging step"]
    },
    "loser": {
      "score": 6,
      "issues": [
        "Did not use the skill's formatting template",
        "Invented own approach instead of following step 3"
      ]
    }
  },
  "improvement_suggestions": [
    {
      "priority": "high",
      "category": "instructions",
      "suggestion": "Replace 'process the document appropriately' with explicit steps",
      "expected_impact": "Would eliminate ambiguity that caused inconsistent behavior"
    }
  ],
  "transcript_insights": {
    "winner_execution_pattern": "Read skill -> Followed 5-step process -> Used validation script",
    "loser_execution_pattern": "Read skill -> Unclear on approach -> Tried 3 different methods"
  }
}
```
