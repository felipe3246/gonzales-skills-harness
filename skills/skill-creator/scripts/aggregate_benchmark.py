#!/usr/bin/env python3
"""Aggregate individual run results into benchmark.json and benchmark.md.

Run this module from the installed skill-creator directory.

    python -m scripts.aggregate_benchmark <iteration> --skill-name <name>

Example

    python -m scripts.aggregate_benchmark <workspace>/iteration-1 --skill-name my-skill

Supported layouts include flat single-run configurations (default), numbered
repeated runs under run-N/, the legacy runs/eval-*/ wrapper, and custom
configuration names. The summary reserves the name "delta" for comparisons.

Flat workspace layout (single run per configuration)

    iteration-N/
      eval-0/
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

Numbered workspace layout (repeated runs under run-N/)

    iteration-N/
      eval-0/
        eval_metadata.json
        with_skill/
          run-1/
            outputs/
            grading.json
            timing.json
          run-2/
            outputs/
            grading.json
            timing.json
        without_skill/
          run-1/
            outputs/
            grading.json
            timing.json

Legacy wrapper layout

    iteration-N/
      runs/
        eval-0/
          with_skill/
            run-1/
              grading.json
              timing.json
"""

# Modified from Anthropic's Skill Creator (anthropics/skills
# 33375500bcea98d610eb30ce10ac4e59b89c390d) for Gonzales Skills and Harness.
# Read flat and numbered run layouts alongside the legacy runs/ wrapper,
# preserve evaluation names, validate grading summaries and timing files,
# read duration and token counts independently without output_chars fallback,
# order configurations with with_skill before without_skill or old_skill,
# derive run counts and observation counts from actual runs, label delta
# operands explicitly, and keep prior benchmark reports intact on validation failure.

import argparse
from collections import Counter
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path


def calculate_stats(values: list[float]) -> dict:
    """Calculate mean, stddev, min, max for a list of values."""
    if not values:
        return {"mean": 0.0, "stddev": 0.0, "min": 0.0, "max": 0.0}

    n = len(values)
    mean = sum(values) / n

    if n > 1:
        variance = sum((x - mean) ** 2 for x in values) / (n - 1)
        stddev = math.sqrt(variance)
    else:
        stddev = 0.0

    return {
        "mean": round(mean, 4),
        "stddev": round(stddev, 4),
        "min": round(min(values), 4),
        "max": round(max(values), 4)
    }


def run_directories(config: Path) -> list[tuple[int, Path]]:
    numbered = []
    for child in config.glob("run-*"):
        if not child.is_dir():
            continue
        if not re.fullmatch(r"run-[1-9][0-9]*", child.name):
            raise ValueError(f"Invalid run directory {child}")
        numbered.append((int(child.name[4:]), child))
    flat = (config / "grading.json").exists() or (config / "outputs").is_dir()
    if numbered and flat:
        raise ValueError(f"Mixed layouts in {config}")
    return sorted(numbered) if numbered else ([(1, config)] if flat else [])


def _eval_subdirs(parent: Path) -> list[Path]:
    return sorted(p for p in parent.glob("eval-*") if p.is_dir())


def evaluation_dirs(root: Path) -> list[Path]:
    direct = _eval_subdirs(root)
    legacy = _eval_subdirs(root / "runs")
    if direct and legacy:
        raise ValueError(f"Two evaluation trees in {root} and {root / 'runs'}")
    if not (direct or legacy):
        raise ValueError(f"No evaluations in {root}")
    return direct or legacy


def read_eval_metadata(eval_dir: Path, eval_idx: int) -> tuple[int, str]:
    metadata: dict = {}
    metadata_path = eval_dir / "eval_metadata.json"
    if metadata_path.exists():
        try:
            loaded = json.loads(metadata_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                metadata = loaded
        except (json.JSONDecodeError, OSError, UnicodeError):
            pass

    raw_id = metadata.get("eval_id")
    if type(raw_id) is int:
        eval_id = raw_id
    else:
        parts = eval_dir.name.split("-")
        try:
            eval_id = int(parts[1]) if len(parts) > 1 else eval_idx
        except ValueError:
            eval_id = eval_idx

    raw_name = metadata.get("eval_name")
    eval_name = raw_name if isinstance(raw_name, str) and raw_name else eval_dir.name
    return eval_id, eval_name


def _summary_is_valid(summary: dict) -> bool:
    passed, failed, total = (summary[k] for k in ("passed", "failed", "total"))
    rate = summary["pass_rate"]
    if any(type(n) is not int or n < 0 for n in (passed, failed, total)):
        return False
    if passed + failed != total or type(rate) not in (int, float):
        return False
    expected = passed / total if total else 0
    # Allow either rounding of 0.125 to two decimals, including float error at the boundary.
    return 0 <= rate <= 1 and math.isclose(rate, expected, abs_tol=0.005 + math.ulp(1.0))


def read_grade(path: Path) -> dict:
    try:
        grade = json.loads(path.read_text(encoding="utf-8"))
        if not _summary_is_valid(grade["summary"]):
            raise ValueError("inconsistent summary")
        return grade
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"Invalid grading at {path} ({exc})") from exc


def _optional_mapping(grade: dict, key: str, path: Path) -> dict:
    value = grade.get(key)
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError(f"Invalid grading at {path} ({key} must be an object)")
    return value


def _read_expectations(grade: dict, path: Path) -> list:
    raw_expectations = grade.get("expectations")
    if raw_expectations is None:
        return []
    if not isinstance(raw_expectations, list) or any(
        not isinstance(exp, dict) for exp in raw_expectations
    ):
        raise ValueError(
            f"Invalid grading at {path} (expectations must be a list of objects)"
        )
    for exp in raw_expectations:
        if "text" not in exp or "passed" not in exp:
            print(
                f"Warning: expectation in {path} missing required fields "
                f"(text, passed, evidence): {exp}"
            )
    return raw_expectations


def _read_notes(grade: dict, path: Path) -> list:
    notes_summary = _optional_mapping(grade, "user_notes_summary", path)
    notes = []
    for key in ("uncertainties", "needs_review", "workarounds"):
        items = notes_summary.get(key)
        if items is None:
            continue
        if not isinstance(items, list):
            raise ValueError(f"Invalid grading at {path} ({key} must be a list)")
        notes.extend(items)
    return notes


def _read_timing(run_dir: Path) -> dict:
    path = run_dir / "timing.json"
    if not (path.exists() or path.is_symlink()):
        return {}
    try:
        timing = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"Invalid timing at {path} ({exc})") from exc
    if not isinstance(timing, dict):
        raise ValueError(f"Invalid timing at {path} (timing must be an object)")
    return timing


def _is_measurement(value) -> bool:
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def measurements(grading: dict, run_dir: Path) -> dict:
    """Read duration and token measurements independently without fabricating zeros."""
    timing = _read_timing(run_dir)
    graded = grading.get("timing")
    duration = graded.get("total_duration_seconds") if isinstance(graded, dict) else None
    if duration is None:
        duration = timing.get("total_duration_seconds")
    raw = {"time_seconds": duration, "tokens": timing.get("total_tokens")}
    return {k: v for k, v in raw.items() if _is_measurement(v)}


def _build_run_result(run_dir: Path, eval_id: int, eval_name: str, run_number: int) -> dict:
    grading_file = run_dir / "grading.json"
    grading = read_grade(grading_file)
    summary = grading["summary"]
    result = {
        "eval_id": eval_id,
        "eval_name": eval_name,
        "run_number": run_number,
        "pass_rate": summary["pass_rate"],
        "passed": summary["passed"],
        "failed": summary["failed"],
        "total": summary["total"],
    }

    _optional_mapping(grading, "timing", grading_file)
    result.update(measurements(grading, run_dir))

    # Extract metrics if available
    metrics = _optional_mapping(grading, "execution_metrics", grading_file)
    result["tool_calls"] = metrics.get("total_tool_calls", 0)
    result["errors"] = metrics.get("errors_encountered", 0)

    # Extract expectations — viewer requires fields: text, passed, evidence
    result["expectations"] = _read_expectations(grading, grading_file)

    # Extract notes from user_notes_summary
    result["notes"] = _read_notes(grading, grading_file)

    return result


def load_run_results(benchmark_dir: Path) -> dict:
    """
    Load all run results from a benchmark directory.

    Returns dict keyed by config name (e.g. "with_skill"/"without_skill",
    or "with_skill"/"old_skill"), each containing a list of run results.
    """
    results: dict[str, list] = {}

    for eval_idx, eval_dir in enumerate(evaluation_dirs(benchmark_dir)):
        eval_id, eval_name = read_eval_metadata(eval_dir, eval_idx)
        eval_runs = 0

        # Discover config directories dynamically rather than hardcoding names
        for config_dir in sorted(eval_dir.iterdir()):
            if not config_dir.is_dir() or config_dir.name in {"inputs", "outputs"}:
                continue
            run_dirs = run_directories(config_dir)
            if not run_dirs:
                continue
            if config_dir.name == "delta":
                raise ValueError(f"Reserved configuration name at {config_dir}. Rename the directory.")
            config_results = [
                _build_run_result(run_dir, eval_id, eval_name, run_number)
                for run_number, run_dir in run_dirs
            ]
            results.setdefault(config_dir.name, []).extend(config_results)
            eval_runs += len(config_results)

        if not eval_runs:
            raise ValueError(f"No runs found in {eval_dir}")

    return results


def ordered_results(results: dict) -> dict:
    """Return configuration results in deterministic display order."""
    preferred = ("with_skill", "without_skill", "old_skill")
    keys = [key for key in preferred if key in results]
    keys.extend(sorted(key for key in results if key not in preferred))
    return {key: results[key] for key in keys}


def aggregate_results(results: dict) -> dict:
    """Aggregate run results into per-configuration statistics and optional delta."""
    if "delta" in results:
        raise ValueError("The summary reserves 'delta' for comparisons")
    ordered = ordered_results(results)
    summary = {}
    formats = {"pass_rate": "+.2f", "time_seconds": "+.1f", "tokens": "+.0f"}
    for config, runs in ordered.items():
        stats = {}
        for key in formats:
            values = [r[key] for r in runs if key in r]
            if values:
                stats[key] = dict(calculate_stats(values), count=len(values))
        summary[config] = stats
    if len(summary) >= 2:
        a, b = list(summary.values())[:2]
        summary["delta"] = {
            k: format(a[k]["mean"] - b[k]["mean"], fmt)
            for k, fmt in formats.items()
            if k in a and k in b
        }
    return summary


def _format_run_entry(config: str, result: dict) -> dict:
    return {
        "eval_id": result["eval_id"],
        "eval_name": result["eval_name"],
        "configuration": config,
        "run_number": result["run_number"],
        "result": {
            "pass_rate": result["pass_rate"],
            "passed": result["passed"],
            "failed": result["failed"],
            "total": result["total"],
            **{k: result[k] for k in ("time_seconds", "tokens") if k in result},
            "tool_calls": result.get("tool_calls", 0),
            "errors": result.get("errors", 0),
        },
        "expectations": result["expectations"],
        "notes": result["notes"],
    }


def _apply_run_counts(benchmark: dict, eval_ids: list[int], configs: list[str]) -> None:
    counts = Counter((r["eval_id"], r["configuration"]) for r in benchmark["runs"])
    sizes = {counts[case, config] for case in eval_ids for config in configs}
    if len(sizes) == 1:
        benchmark["metadata"]["runs_per_configuration"] = sizes.pop()
    else:
        for case in eval_ids:
            detail = ", ".join(f"{c}={counts[case, c]}" for c in configs)
            benchmark["notes"].append(f"Eval {case} — {detail}")


def generate_benchmark(benchmark_dir: Path, skill_name: str = "", skill_path: str = "") -> dict:
    """Generate complete benchmark.json data from run results."""
    results = ordered_results(load_run_results(benchmark_dir))
    run_summary = aggregate_results(results)
    runs = [
        _format_run_entry(config, result)
        for config, config_runs in results.items()
        for result in config_runs
    ]
    eval_ids = sorted({r["eval_id"] for r in runs})

    benchmark = {
        "metadata": {
            "skill_name": skill_name or "<skill-name>",
            "skill_path": skill_path or "<path/to/skill>",
            "executor_model": "<model-name>",
            "analyzer_model": "<model-name>",
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "evals_run": eval_ids,
        },
        "runs": runs,
        "run_summary": run_summary,
        "notes": [],  # To be filled by analyzer
    }
    _apply_run_counts(benchmark, eval_ids, list(results))
    return benchmark


def _config_label(config: str) -> str:
    return config.replace("_", " ").title()


def _evals_summary_line(metadata: dict, has_notes: bool) -> str:
    evals = ", ".join(map(str, metadata["evals_run"]))
    runs_per_config = metadata.get("runs_per_configuration")
    if runs_per_config is not None:
        unit = "run" if runs_per_config == 1 else "runs"
        return f"**Evals**: {evals} ({runs_per_config} {unit} each per configuration)"
    detail = (
        "see Notes for counts per configuration"
        if has_notes
        else "run counts vary by configuration"
    )
    return f"**Evals**: {evals} ({detail})"


def _format_stat_cell(stats, fmt: str) -> str:
    if stats is None:
        return "—"
    return f"{stats['mean']:{fmt}} ± {stats['stddev']:{fmt}} (n={stats['count']})"


def _summary_rows(run_summary: dict, configs: list[str], labels: list[str]) -> list[str]:
    headers = ["Metric", *labels]
    has_delta = "delta" in run_summary and len(labels) >= 2
    if has_delta:
        headers.append(f"Delta ({labels[0]} minus {labels[1]})")
    rows = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for metric, label, fmt in (
        ("pass_rate", "Pass Rate", ".0%"),
        ("time_seconds", "Time (s)", ".1f"),
        ("tokens", "Tokens", ".0f"),
    ):
        cells = [label, *(_format_stat_cell(run_summary[c].get(metric), fmt) for c in configs)]
        if has_delta:
            cells.append(run_summary["delta"].get(metric, "—"))
        rows.append("| " + " | ".join(cells) + " |")
    return rows


def generate_markdown(benchmark: dict) -> str:
    """Generate human-readable benchmark.md from benchmark data."""
    metadata = benchmark["metadata"]
    run_summary = benchmark["run_summary"]
    configs = [k for k in run_summary if k != "delta"]
    labels = [_config_label(c) for c in configs]
    notes = benchmark.get("notes") or []

    lines = [
        f"# Skill Benchmark: {metadata['skill_name']}",
        "",
        f"**Model**: {metadata['executor_model']}",
        f"**Date**: {metadata['timestamp']}",
        _evals_summary_line(metadata, bool(notes)),
        "",
        "## Summary",
        "",
        *_summary_rows(run_summary, configs, labels),
    ]

    if notes:
        lines.extend(["", "## Notes", ""])
        lines.extend(f"- {note}" for note in notes)

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        prog="python -m scripts.aggregate_benchmark",
        description=(
            "Aggregate benchmark run results into benchmark.json and benchmark.md. "
            "Run from the skill-creator directory. Supports flat eval-*/<config>/, "
            "numbered eval-*/<config>/run-N/, and legacy runs/eval-*/ layouts."
        ),
    )
    parser.add_argument(
        "benchmark_dir",
        type=Path,
        help="Path to the iteration directory (eval-*/<config>/, eval-*/<config>/run-N/, or runs/eval-*/)",
    )
    parser.add_argument(
        "--skill-name",
        default="",
        help="Name of the skill being benchmarked",
    )
    parser.add_argument(
        "--skill-path",
        default="",
        help="Path to the skill being benchmarked",
    )
    parser.add_argument(
        "--output", "-o",
        type=Path,
        help="Output path for benchmark.json (defaults to <benchmark_dir>/benchmark.json and sibling .md)",
    )

    args = parser.parse_args()

    if not args.benchmark_dir.exists():
        parser.error(f"Directory not found: {args.benchmark_dir}")

    try:
        benchmark = generate_benchmark(args.benchmark_dir, args.skill_name, args.skill_path)
        serialized = json.dumps(benchmark, indent=2, allow_nan=False)
        markdown = generate_markdown(benchmark)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))

    # Determine output paths
    output_json = args.output or (args.benchmark_dir / "benchmark.json")
    output_md = output_json.with_suffix(".md")

    try:
        output_json.write_text(serialized, encoding="utf-8")
        print(f"Generated: {output_json}")
        output_md.write_text(markdown, encoding="utf-8")
        print(f"Generated: {output_md}")
    except OSError as exc:
        parser.error(str(exc))

    # Print summary
    run_summary = benchmark["run_summary"]
    configs = [k for k in run_summary if k != "delta"]

    print("\nSummary:")
    for config in configs:
        pr = run_summary[config]["pass_rate"]["mean"]
        print(f"  {_config_label(config)}: {pr*100:.1f}% pass rate")
    if "delta" in run_summary and len(configs) >= 2:
        label_a = _config_label(configs[0])
        label_b = _config_label(configs[1])
        print(f"  Delta ({label_a} minus {label_b}): {run_summary['delta'].get('pass_rate', '—')}")


if __name__ == "__main__":
    main()
