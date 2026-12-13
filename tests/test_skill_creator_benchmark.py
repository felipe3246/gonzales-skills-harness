"""Check Skill Creator benchmark aggregation across layouts and invalid inputs."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills/skill-creator"


def load_aggregator():
    spec = importlib.util.spec_from_file_location(
        "aggregate_benchmark", SKILL / "scripts/aggregate_benchmark.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_review():
    if __package__:
        from .test_skill_creator_viewer import load_review as _load_review
    else:
        from test_skill_creator_viewer import load_review as _load_review
    return _load_review()


def extract_embedded_data(page: Path) -> dict:
    text = page.read_text(encoding="utf-8")
    literal = text.partition("const EMBEDDED_DATA = ")[2].splitlines()[0]
    return json.loads(literal.removesuffix(";"))


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "iteration-2"
        self.root.mkdir()

    def seed(self, config, passed=3, number=None, legacy=False, root=None):
        parent = root or self.root
        case = (parent / "runs" if legacy else parent) / "eval-0-export"
        run = case / config
        if number is not None:
            run = run / f"run-{number}"
        (run / "outputs").mkdir(parents=True)
        (run / "outputs/report.txt").write_text("sample", encoding="utf-8")
        metadata = {"eval_id": 0, "eval_name": "Export", "prompt": "Export rows"}
        (case / "eval_metadata.json").write_text(
            json.dumps(metadata), encoding="utf-8"
        )
        grade = {
            "summary": {
                "passed": passed,
                "failed": 4 - passed,
                "total": 4,
                "pass_rate": passed / 4,
            },
            "expectations": [
                {
                    "text": f"field {i}",
                    "passed": i < passed,
                    "evidence": "report.txt",
                }
                for i in range(4)
            ],
            "timing": {"total_duration_seconds": 4},
            "execution_metrics": {"output_chars": 120},
        }
        (run / "grading.json").write_text(json.dumps(grade), encoding="utf-8")
        (run / "timing.json").write_text(
            json.dumps({"total_tokens": 800, "total_duration_seconds": 6}),
            encoding="utf-8",
        )
        return run

    def aggregate(self, *args, root=None):
        return subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "scripts.aggregate_benchmark",
                str(root or self.root),
                "--skill-name",
                "sample",
                *args,
            ],
            cwd=SKILL,
            text=True,
            capture_output=True,
            timeout=15,
        )

    def report(self, root=None):
        target = root or self.root
        result = self.aggregate(root=target)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads((target / "benchmark.json").read_text(encoding="utf-8"))

    def assert_rejected(self, fragment, *args, output_json=None):
        target_json = output_json or (self.root / "benchmark.json")
        paths = [target_json, target_json.with_suffix(".md")]
        for path in paths:
            path.write_bytes(b"previous")
        result = self.aggregate(*args)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(fragment, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        for path in paths:
            self.assertEqual(path.read_bytes(), b"previous")

    def test_flat_pair(self):
        self.seed("with_skill")
        self.seed("without_skill", 2)
        for auxiliary in ("inputs", "outputs"):
            (self.root / "eval-0-export" / auxiliary / "run-data").mkdir(parents=True)
        (self.root / "eval-0-export/notes.txt").write_text("ignore", encoding="utf-8")

        data = self.report()
        runs = data["runs"]
        self.assertEqual(
            [(r["configuration"], r["run_number"]) for r in runs],
            [("with_skill", 1), ("without_skill", 1)],
        )
        self.assertEqual([r["eval_id"] for r in runs], [0, 0])
        self.assertEqual([r["eval_name"] for r in runs], ["Export", "Export"])
        self.assertEqual(runs[0]["result"]["passed"], 3)
        self.assertEqual(runs[0]["result"]["failed"], 1)
        self.assertEqual(runs[0]["result"]["total"], 4)
        self.assertEqual(runs[0]["result"]["pass_rate"], 0.75)
        self.assertEqual(runs[1]["result"]["passed"], 2)
        self.assertEqual(runs[1]["result"]["failed"], 2)
        self.assertEqual(runs[1]["result"]["total"], 4)
        self.assertEqual(runs[1]["result"]["pass_rate"], 0.5)
        self.assertEqual(runs[0]["expectations"][0]["evidence"], "report.txt")
        self.assertEqual(data["metadata"]["evals_run"], [0])

        markdown = (self.root / "benchmark.md").read_text(encoding="utf-8")
        self.assertIn("# Skill Benchmark: sample", markdown)
        self.assertIn(
            "| Metric | With Skill | Without Skill | Delta (With Skill minus Without Skill) |",
            markdown,
        )
        self.assertIn("| Pass Rate | 75% ± 0% (n=1) | 50% ± 0% (n=1) | +0.25 |", markdown)

    def test_legacy_custom_runs(self):
        for number in (10, 2):
            self.seed("control", number=number, legacy=True)

        data = self.report()
        self.assertEqual([r["run_number"] for r in data["runs"]], [2, 10])
        self.assertEqual({r["configuration"] for r in data["runs"]}, {"control"})
        self.assertEqual([r["eval_id"] for r in data["runs"]], [0, 0])
        self.assertEqual([r["eval_name"] for r in data["runs"]], ["Export", "Export"])

        markdown = (self.root / "benchmark.md").read_text(encoding="utf-8")
        self.assertIn("# Skill Benchmark: sample", markdown)
        self.assertIn("| Metric | Control |", markdown)

    def test_incomplete_and_invalid(self):
        self.assert_rejected(str(self.root))
        self.seed("with_skill")
        grade = self.seed("without_skill") / "grading.json"
        grade.unlink()
        self.assert_rejected(str(grade))
        invalid_payloads = (
            "{",
            "[]",
            "{}",
            '{"summary":{"pass_rate":2}}',
            '{"summary":{"passed":3,"failed":2,"total":4,"pass_rate":0.75}}',
            '{"summary":{"passed":true,"failed":0,"total":1,"pass_rate":1}}',
            '{"summary":{"passed":-1,"failed":2,"total":1,"pass_rate":0}}',
            '{"summary":{"passed":1,"failed":1,"total":2,"pass_rate":0.6}}',
            '{"summary":{"passed":1,"failed":0,"total":1,"pass_rate":NaN}}',
            '{"summary":null}',
            '{"summary":{"passed":1,"failed":0,"total":1,"pass_rate":1},"timing":"bad"}',
            '{"summary":{"passed":1,"failed":0,"total":1,"pass_rate":1},"expectations":"bad"}',
            '{"summary":{"passed":1,"failed":0,"total":1,"pass_rate":1},"user_notes_summary":{"uncertainties":"bad"}}',
        )
        for bad in invalid_payloads:
            with self.subTest(payload=bad):
                grade.write_text(bad, encoding="utf-8")
                self.assert_rejected(str(grade))

    def test_empty_eval_and_invalid_run_dirs(self):
        empty_eval = self.root / "eval-0-empty"
        (empty_eval / "inputs").mkdir(parents=True)
        (empty_eval / "eval_metadata.json").write_text(
            json.dumps({"eval_id": 0, "eval_name": "Empty"}), encoding="utf-8"
        )
        self.assert_rejected(str(empty_eval))

        for bad_name in ("run-0", "run-01", "run-abc"):
            with self.subTest(bad_name=bad_name):
                bad_dir = empty_eval / "with_skill" / bad_name
                bad_dir.mkdir(parents=True)
                self.assert_rejected(str(bad_dir))
                bad_dir.rmdir()

    def test_ambiguous_config(self):
        folder = self.seed("with_skill")
        self.seed("with_skill", number=1)
        self.assert_rejected(str(folder))

    def test_ambiguous_roots(self):
        self.seed("with_skill")
        self.seed("without_skill", number=1, legacy=True)
        self.assert_rejected(f"Two evaluation trees in {self.root} and {self.root / 'runs'}")

    def test_reserved_configuration_cannot_overwrite_comparison(self):
        self.seed("with_skill")
        folder = self.seed("delta", 2)
        self.assert_rejected(f"Reserved configuration name at {folder}")
        with self.assertRaisesRegex(ValueError, "delta"):
            load_aggregator().aggregate_results({"delta": [{"pass_rate": 0.5}]})

    def test_grader_rate_halfway_between_hundredths(self):
        grade = self.seed("with_skill") / "grading.json"
        for passed, rate in ((1, 0.12), (1, 0.13), (5, 0.62), (5, 0.63)):
            with self.subTest(passed=passed, rate=rate):
                summary = {"passed": passed, "failed": 8 - passed, "total": 8, "pass_rate": rate}
                grade.write_text(json.dumps({"summary": summary}), encoding="utf-8")
                self.assertEqual(self.report()["runs"][0]["result"]["pass_rate"], rate)

    def test_rounded_grader_rate_eval_fallbacks_and_custom_output(self):
        # Grader docs publish 0.67 for 2/3 passed assertions.
        zero_case = self.root / "eval-5-zero"
        run_zero = zero_case / "with_skill"
        (run_zero / "outputs").mkdir(parents=True)
        (zero_case / "eval_metadata.json").write_text(
            json.dumps({"eval_id": 0, "eval_name": "Zero ID"}), encoding="utf-8"
        )
        (run_zero / "grading.json").write_text(
            json.dumps(
                {
                    "summary": {
                        "passed": 2,
                        "failed": 1,
                        "total": 3,
                        "pass_rate": 0.67,
                    },
                    "expectations": [
                        {"text": "a", "passed": True, "evidence": "ok"},
                        {"text": "b", "passed": True, "evidence": "ok"},
                        {"text": "c", "passed": False, "evidence": "missing"},
                    ],
                    "execution_metrics": {
                        "total_tool_calls": 5,
                        "errors_encountered": 1,
                        "output_chars": 90,
                    },
                    "user_notes_summary": {
                        "uncertainties": ["stale fixture"],
                        "needs_review": ["check totals"],
                        "workarounds": ["used fallback"],
                    },
                }
            ),
            encoding="utf-8",
        )

        # Missing eval_metadata.json falls back to eval-ID and folder name.
        numeric_case = self.root / "eval-7-fallback"
        run_num = numeric_case / "with_skill"
        run_num.mkdir(parents=True)
        (run_num / "grading.json").write_text(
            json.dumps(
                {
                    "summary": {
                        "passed": 0,
                        "failed": 0,
                        "total": 0,
                        "pass_rate": 0,
                    },
                }
            ),
            encoding="utf-8",
        )

        # Non-numeric eval folder without metadata falls back to enumeration index.
        named_case = self.root / "eval-custom"
        run_named = named_case / "with_skill"
        run_named.mkdir(parents=True)
        (run_named / "grading.json").write_text(
            json.dumps(
                {
                    "summary": {
                        "passed": 1,
                        "failed": 0,
                        "total": 1,
                        "pass_rate": 1.0,
                    },
                }
            ),
            encoding="utf-8",
        )

        custom_json = self.base / "custom-report.json"
        result = self.aggregate("--output", str(custom_json))
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(custom_json.read_text(encoding="utf-8"))
        self.assertTrue(custom_json.with_suffix(".md").is_file())

        # Sorted eval folders: eval-5-zero (idx 0), eval-7-fallback (idx 1), eval-custom (idx 2).
        observed = [
            (r["eval_id"], r["eval_name"], r["result"]["pass_rate"])
            for r in data["runs"]
        ]
        self.assertEqual(
            observed,
            [
                (0, "Zero ID", 0.67),
                (7, "eval-7-fallback", 0),
                (2, "eval-custom", 1.0),
            ],
        )
        self.assertEqual(data["runs"][0]["result"]["tool_calls"], 5)
        self.assertEqual(data["runs"][0]["result"]["errors"], 1)
        self.assertEqual(
            data["runs"][0]["notes"],
            ["stale fixture", "check totals", "used fallback"],
        )

        # Failure also preserves custom --output files.
        bad_grade = run_named / "grading.json"
        bad_grade.write_text("{", encoding="utf-8")
        self.assert_rejected(
            str(bad_grade),
            "--output",
            str(custom_json),
            output_json=custom_json,
        )

    def test_python_api_contract(self):
        aggregator = load_aggregator()
        self.seed("with_skill")
        self.seed("without_skill", 2)

        loaded = aggregator.load_run_results(self.root)
        self.assertEqual(sorted(loaded.keys()), ["with_skill", "without_skill"])
        self.assertEqual(len(loaded["with_skill"]), 1)
        self.assertEqual(loaded["with_skill"][0]["eval_id"], 0)
        self.assertEqual(loaded["with_skill"][0]["eval_name"], "Export")
        self.assertEqual(loaded["with_skill"][0]["run_number"], 1)
        self.assertEqual(loaded["with_skill"][0]["pass_rate"], 0.75)

        benchmark = aggregator.generate_benchmark(
            self.root, skill_name="sample", skill_path="/example/sample"
        )
        self.assertEqual(benchmark["metadata"]["skill_name"], "sample")
        self.assertEqual(benchmark["metadata"]["skill_path"], "/example/sample")
        self.assertEqual(len(benchmark["runs"]), 2)
        self.assertEqual(benchmark["runs"][0]["eval_name"], "Export")

        grade = self.root / "eval-0-export/without_skill/grading.json"
        grade.write_text("{}", encoding="utf-8")
        with self.assertRaises(ValueError) as caught:
            aggregator.load_run_results(self.root)
        self.assertIn(str(grade), str(caught.exception))

    def test_improvement_direction_and_measurements(self):
        self.seed("old_skill", 2)
        self.seed("with_skill")
        data = self.report()
        self.assertEqual(data["metadata"]["runs_per_configuration"], 1)
        self.assertEqual(
            [r["configuration"] for r in data["runs"]],
            ["with_skill", "old_skill"],
        )
        self.assertEqual(data["run_summary"]["delta"]["pass_rate"], "+0.25")
        self.assertEqual(data["runs"][0]["result"]["tokens"], 800)
        self.assertEqual(data["runs"][0]["result"]["time_seconds"], 4)
        md = (self.root / "benchmark.md").read_text(encoding="utf-8")
        self.assertLess(md.index("With Skill"), md.index("Old Skill"))
        for text in ("+0.25", "800", "75%"):
            self.assertIn(text, md)

    def test_uneven_runs_preserve_zero_and_unknown(self):
        first = self.seed("with_skill", number=1)
        second = self.seed("with_skill", number=2)
        control = self.seed("without_skill", 2, number=1)
        for run in (first, second, control):
            grade = run / "grading.json"
            doc = json.loads(grade.read_text(encoding="utf-8"))
            del doc["timing"]
            grade.write_text(json.dumps(doc), encoding="utf-8")
            (run / "timing.json").unlink()
        (first / "timing.json").write_text(
            '{"total_tokens":0,"total_duration_seconds":0}', encoding="utf-8"
        )
        data = self.report()
        self.assertNotIn("runs_per_configuration", data["metadata"])
        summary = data["run_summary"]
        self.assertEqual(summary["delta"]["pass_rate"], "+0.25")
        for key in ("tokens", "time_seconds"):
            self.assertEqual(summary["with_skill"][key]["count"], 1)
            self.assertEqual(summary["with_skill"][key]["mean"], 0)
            self.assertNotIn(key, data["runs"][1]["result"])
            self.assertNotIn(key, summary["without_skill"])
            self.assertNotIn(key, summary["delta"])
        md = (self.root / "benchmark.md").read_text(encoding="utf-8")
        self.assertIn("(see Notes for counts per configuration)", md)
        self.assertIn("with_skill=2", md)
        self.assertIn("without_skill=1", md)

    def test_missing_baseline_counts_as_zero_runs(self):
        candidate = self.seed("with_skill")
        self.seed("without_skill", 2)
        second = self.root / "eval-1/with_skill"
        second.mkdir(parents=True)
        (second / "grading.json").write_bytes((candidate / "grading.json").read_bytes())
        data = self.report()
        self.assertNotIn("runs_per_configuration", data["metadata"])
        self.assertIn("Eval 1 — with_skill=1, without_skill=0", data["notes"])

    def test_single_config_and_custom_destination(self):
        self.seed("with_skill")
        result = self.aggregate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("Delta", result.stdout)
        data = json.loads((self.root / "benchmark.json").read_text(encoding="utf-8"))
        self.assertNotIn("delta", data["run_summary"])
        md = (self.root / "benchmark.md").read_text(encoding="utf-8")
        self.assertNotIn("Delta", md)
        target = self.root / "other.json"
        self.assertEqual(self.aggregate("--output", str(target)).returncode, 0)
        self.assertEqual(len(json.loads(target.read_text(encoding="utf-8"))["runs"]), 1)
        self.assertTrue(target.with_suffix(".md").is_file())

    def test_old_skill_comparison_direction_and_labels(self):
        self.seed("old_skill", 2)
        self.seed("with_skill", 3)
        result = self.aggregate()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads((self.root / "benchmark.json").read_text(encoding="utf-8"))
        summary = data["run_summary"]
        md = (self.root / "benchmark.md").read_text(encoding="utf-8")

        with self.subTest("config order"):
            self.assertEqual(list(summary.keys()), ["with_skill", "old_skill", "delta"])
        with self.subTest("positive delta against old_skill"):
            self.assertEqual(summary["delta"]["pass_rate"], "+0.25")
            self.assertEqual(summary["delta"]["time_seconds"], "+0.0")
            self.assertEqual(summary["delta"]["tokens"], "+0")
        with self.subTest("markdown operand labels and counts"):
            self.assertIn(
                "| Metric | With Skill | Old Skill | Delta (With Skill minus Old Skill) |",
                md,
            )
            self.assertIn("| Pass Rate | 75% ± 0% (n=1) | 50% ± 0% (n=1) | +0.25 |", md)
            self.assertIn("| Time (s) | 4.0 ± 0.0 (n=1) | 4.0 ± 0.0 (n=1) | +0.0 |", md)
            self.assertIn("| Tokens | 800 ± 0 (n=1) | 800 ± 0 (n=1) | +0 |", md)
            self.assertIn("(1 run each per configuration)", md)
        with self.subTest("stdout order and operand labels"):
            self.assertLess(result.stdout.index("With Skill"), result.stdout.index("Old Skill"))
            self.assertIn("Delta (With Skill minus Old Skill)", result.stdout)

    def test_independent_measurements_and_zero_vs_missing(self):
        with self.subTest("tokens come from timing.json, not output_chars"):
            root = self.base / "case-independent"
            self.seed("with_skill", root=root)
            run_result = self.report(root=root)["runs"][0]["result"]
            self.assertEqual(run_result["time_seconds"], 4)
            self.assertEqual(run_result["tokens"], 800)

        with self.subTest("sibling timing supplies duration when grading lacks it"):
            root = self.base / "case-sibling-duration"
            run = self.seed("with_skill", root=root)
            grade_path = run / "grading.json"
            grade = json.loads(grade_path.read_text(encoding="utf-8"))
            del grade["timing"]
            grade_path.write_text(json.dumps(grade), encoding="utf-8")
            (run / "timing.json").write_text(
                json.dumps({"total_duration_seconds": 12.5, "total_tokens": 1500}),
                encoding="utf-8",
            )
            run_result = self.report(root=root)["runs"][0]["result"]
            self.assertEqual(run_result["time_seconds"], 12.5)
            self.assertEqual(run_result["tokens"], 1500)

        with self.subTest("measured zero in grading is kept over sibling duration"):
            root = self.base / "case-zero-grading"
            run = self.seed("with_skill", root=root)
            grade_path = run / "grading.json"
            grade = json.loads(grade_path.read_text(encoding="utf-8"))
            grade["timing"] = {"total_duration_seconds": 0}
            grade_path.write_text(json.dumps(grade), encoding="utf-8")
            (run / "timing.json").write_text(
                json.dumps({"total_duration_seconds": 9, "total_tokens": 400}),
                encoding="utf-8",
            )
            run_result = self.report(root=root)["runs"][0]["result"]
            self.assertEqual(run_result["time_seconds"], 0)
            self.assertEqual(run_result["tokens"], 400)

        with self.subTest("missing timing omits metrics instead of fabricating zeros or output_chars"):
            root = self.base / "case-missing"
            run = self.seed("with_skill", root=root)
            grade_path = run / "grading.json"
            grade = json.loads(grade_path.read_text(encoding="utf-8"))
            del grade["timing"]
            grade["execution_metrics"]["output_chars"] = 999
            grade_path.write_text(json.dumps(grade), encoding="utf-8")
            (run / "timing.json").unlink()
            data = self.report(root=root)
            self.assertNotIn("time_seconds", data["runs"][0]["result"])
            self.assertNotIn("tokens", data["runs"][0]["result"])
            self.assertNotIn("time_seconds", data["run_summary"]["with_skill"])
            self.assertNotIn("tokens", data["run_summary"]["with_skill"])
            md = (root / "benchmark.md").read_text(encoding="utf-8")
            self.assertIn("| Time (s) | — |", md)
            self.assertIn("| Tokens | — |", md)

        with self.subTest("partial metrics keep valid side and omit missing delta"):
            root = self.base / "case-partial"
            w1 = self.seed("with_skill", 3, number=1, root=root)
            w2 = self.seed("with_skill", 3, number=2, root=root)
            b1 = self.seed("without_skill", 2, number=1, root=root)
            for run in (w1, w2, b1):
                grade_path = run / "grading.json"
                doc = json.loads(grade_path.read_text(encoding="utf-8"))
                del doc["timing"]
                grade_path.write_text(json.dumps(doc), encoding="utf-8")
                (run / "timing.json").unlink()
            (w1 / "timing.json").write_text(
                json.dumps({"total_duration_seconds": 0, "total_tokens": 0}),
                encoding="utf-8",
            )
            (b1 / "timing.json").write_text(
                json.dumps({"total_duration_seconds": 5}),
                encoding="utf-8",
            )
            data = self.report(root=root)
            summary = data["run_summary"]
            self.assertEqual(summary["delta"], {"pass_rate": "+0.25", "time_seconds": "-5.0"})
            self.assertEqual(summary["with_skill"]["tokens"]["count"], 1)
            self.assertEqual(summary["with_skill"]["tokens"]["mean"], 0)
            self.assertNotIn("tokens", summary["without_skill"])
            md = (root / "benchmark.md").read_text(encoding="utf-8")
            self.assertIn("| Time (s) | 0.0 ± 0.0 (n=1) | 5.0 ± 0.0 (n=1) | -5.0 |", md)
            self.assertIn("| Tokens | 0 ± 0 (n=1) | — | — |", md)

        with self.subTest("non-numeric, negative, boolean, or non-finite timing fields are ignored"):
            root = self.base / "case-nonfinite"
            run = self.seed("with_skill", root=root)
            grade_path = run / "grading.json"
            grade = json.loads(grade_path.read_text(encoding="utf-8"))
            del grade["timing"]
            grade_path.write_text(json.dumps(grade), encoding="utf-8")
            for payload in (
                '{"total_tokens": true, "total_duration_seconds": -3}',
                '{"total_tokens": "800", "total_duration_seconds": NaN}',
                '{"total_tokens": Infinity, "total_duration_seconds": false}',
            ):
                (run / "timing.json").write_text(payload, encoding="utf-8")
                data = self.report(root=root)
                self.assertNotIn("time_seconds", data["runs"][0]["result"])
                self.assertNotIn("tokens", data["runs"][0]["result"])

    def test_multi_eval_statistics_and_without_skill_delta(self):
        # Independent hand-calculated expectations across two evals:
        # with_skill: pass_rate [0.75, 1.0] -> mean 0.875, sample stddev 0.1768
        #             time [4, 8] -> mean 6.0, sample stddev 2.8284
        #             tokens [800, 1200] -> mean 1000.0, sample stddev 282.8427
        # without_skill: pass_rate [0.5, 0.5] -> mean 0.5, stddev 0.0
        #                time [10, 10] -> mean 10.0, stddev 0.0
        #                tokens [500, 500] -> mean 500.0, stddev 0.0
        # delta (with_skill minus without_skill): +0.38, -4.0, +500
        specs = (
            ("eval-0-export", 0, "Export", "with_skill", 3, 4, 800),
            ("eval-0-export", 0, "Export", "without_skill", 2, 10, 500),
            ("eval-1-import", 1, "Import", "with_skill", 4, 8, 1200),
            ("eval-1-import", 1, "Import", "without_skill", 2, 10, 500),
        )
        for dirname, eval_id, eval_name, config, passed, seconds, tokens in specs:
            case = self.root / dirname
            run = case / config
            (run / "outputs").mkdir(parents=True)
            (case / "eval_metadata.json").write_text(
                json.dumps({"eval_id": eval_id, "eval_name": eval_name, "prompt": eval_name}),
                encoding="utf-8",
            )
            grade = {
                "summary": {
                    "passed": passed,
                    "failed": 4 - passed,
                    "total": 4,
                    "pass_rate": passed / 4,
                },
                "timing": {"total_duration_seconds": seconds},
                "execution_metrics": {"output_chars": 50},
            }
            (run / "grading.json").write_text(json.dumps(grade), encoding="utf-8")
            (run / "timing.json").write_text(
                json.dumps({"total_tokens": tokens, "total_duration_seconds": 999}),
                encoding="utf-8",
            )

        data = self.report()
        self.assertEqual(data["metadata"]["evals_run"], [0, 1])
        self.assertEqual(data["metadata"]["runs_per_configuration"], 1)
        summary = data["run_summary"]
        self.assertEqual(
            summary["with_skill"]["pass_rate"],
            {"mean": 0.875, "stddev": 0.1768, "min": 0.75, "max": 1.0, "count": 2},
        )
        self.assertEqual(
            summary["with_skill"]["time_seconds"],
            {"mean": 6.0, "stddev": 2.8284, "min": 4, "max": 8, "count": 2},
        )
        self.assertEqual(
            summary["with_skill"]["tokens"],
            {"mean": 1000.0, "stddev": 282.8427, "min": 800, "max": 1200, "count": 2},
        )
        self.assertEqual(
            summary["delta"],
            {"pass_rate": "+0.38", "time_seconds": "-4.0", "tokens": "+500"},
        )
        md = (self.root / "benchmark.md").read_text(encoding="utf-8")
        self.assertIn("| Pass Rate | 88% ± 18% (n=2) | 50% ± 0% (n=2) | +0.38 |", md)
        self.assertIn("| Time (s) | 6.0 ± 2.8 (n=2) | 10.0 ± 0.0 (n=2) | -4.0 |", md)
        self.assertIn("| Tokens | 1000 ± 283 (n=2) | 500 ± 0 (n=2) | +500 |", md)

    def test_custom_and_multiple_configurations(self):
        with self.subTest("custom configuration pair keeps deterministic order and labels operands"):
            root = self.base / "custom-pair"
            self.seed("beta", 3, root=root)
            self.seed("alpha", 2, root=root)
            data = self.report(root=root)
            self.assertEqual([r["configuration"] for r in data["runs"]], ["alpha", "beta"])
            self.assertEqual(list(data["run_summary"].keys()), ["alpha", "beta", "delta"])
            self.assertEqual(data["run_summary"]["delta"]["pass_rate"], "-0.25")
            md = (root / "benchmark.md").read_text(encoding="utf-8")
            self.assertIn("| Metric | Alpha | Beta | Delta (Alpha minus Beta) |", md)
            self.assertIn("| Pass Rate | 50% ± 0% (n=1) | 75% ± 0% (n=1) | -0.25 |", md)

        with self.subTest("three configurations preserve all columns and name the compared pair"):
            root = self.base / "three-configs"
            self.seed("custom_extra", 1, root=root)
            self.seed("old_skill", 2, root=root)
            self.seed("with_skill", 3, root=root)
            data = self.report(root=root)
            self.assertEqual(
                [r["configuration"] for r in data["runs"]],
                ["with_skill", "old_skill", "custom_extra"],
            )
            self.assertEqual(
                list(data["run_summary"].keys()),
                ["with_skill", "old_skill", "custom_extra", "delta"],
            )
            self.assertEqual(data["run_summary"]["delta"]["pass_rate"], "+0.25")
            md = (root / "benchmark.md").read_text(encoding="utf-8")
            self.assertIn(
                "| Metric | With Skill | Old Skill | Custom Extra | Delta (With Skill minus Old Skill) |",
                md,
            )
            self.assertIn(
                "| Pass Rate | 75% ± 0% (n=1) | 50% ± 0% (n=1) | 25% ± 0% (n=1) | +0.25 |",
                md,
            )

        with self.subTest("all three preferred names order with_skill, without_skill, old_skill"):
            root = self.base / "all-preferred"
            self.seed("old_skill", 1, root=root)
            self.seed("without_skill", 2, root=root)
            self.seed("with_skill", 3, root=root)
            data = self.report(root=root)
            self.assertEqual(
                list(data["run_summary"].keys()),
                ["with_skill", "without_skill", "old_skill", "delta"],
            )
            self.assertEqual(data["run_summary"]["delta"]["pass_rate"], "+0.25")
            md = (root / "benchmark.md").read_text(encoding="utf-8")
            self.assertIn(
                "| Metric | With Skill | Without Skill | Old Skill | Delta (With Skill minus Without Skill) |",
                md,
            )

    def test_invalid_timing_rejected_without_overwriting_reports(self):
        self.seed("with_skill")
        timing_path = self.seed("without_skill", 2) / "timing.json"

        for bad_text in ("{", "[]", "null", "42", '"text"'):
            with self.subTest(payload=bad_text):
                timing_path.write_text(bad_text, encoding="utf-8")
                self.assert_rejected(str(timing_path))

        with self.subTest(payload="invalid utf-8"):
            timing_path.write_bytes(b"\xff\xfe")
            self.assert_rejected(str(timing_path))

        with self.subTest(payload="broken symlink timing.json"):
            timing_path.unlink()
            timing_path.symlink_to(self.base / "missing-timing.json")
            self.assert_rejected(str(timing_path))

        with self.subTest(payload="directory timing.json"):
            timing_path.unlink()
            timing_path.mkdir()
            self.assert_rejected(str(timing_path))

    def test_python_api_ordering_and_cli_help(self):
        aggregator = load_aggregator()
        unordered = {
            "old_skill": [{"pass_rate": 0.5, "time_seconds": 6, "tokens": 500}],
            "with_skill": [{"pass_rate": 0.75, "time_seconds": 4, "tokens": 800}],
        }
        summary = aggregator.aggregate_results(unordered)
        self.assertEqual(list(summary.keys()), ["with_skill", "old_skill", "delta"])
        self.assertEqual(summary["delta"]["pass_rate"], "+0.25")
        self.assertEqual(summary["with_skill"]["pass_rate"]["count"], 1)

        self.seed("old_skill", 2)
        self.seed("with_skill", 3)
        data = self.report()
        disk_md = (self.root / "benchmark.md").read_text(encoding="utf-8")
        self.assertEqual(aggregator.generate_markdown(data), disk_md)

        help_run = subprocess.run(
            [sys.executable, "-B", "-m", "scripts.aggregate_benchmark", "--help"],
            cwd=SKILL, text=True, capture_output=True, timeout=15,
        )
        self.assertEqual(help_run.returncode, 0, help_run.stderr)
        for expected in ("python -m scripts.aggregate_benchmark", "run-N", "runs/"):
            self.assertIn(expected, help_run.stdout)

    def run_static_review(self, workspace, page, *args):
        return subprocess.run(
            [
                sys.executable,
                "-B",
                "eval-viewer/generate_review.py",
                str(workspace),
                *args,
                "--static",
                str(page),
            ],
            cwd=SKILL,
            text=True,
            capture_output=True,
            timeout=15,
        )

    @unittest.skipIf(sys.version_info < (3, 10), "Viewer requires Python 3.10+")
    def test_static_review_across_iterations(self):
        for number, legacy in ((None, False), (1, False), (1, True)):
            with self.subTest(number=number, legacy=legacy):
                group = self.base / f"review-{number}-{legacy}"
                self.root = group / "iteration-2"
                prior = group / "iteration-1"
                previous = self.seed("with_skill", number=number, legacy=legacy, root=prior)
                (previous / "outputs/report.txt").write_text("before", encoding="utf-8")
                run = self.seed("with_skill", number=number, legacy=legacy)
                self.seed("old_skill", 2, number=number, legacy=legacy)
                rid = "-".join(run.relative_to(self.root).parts)
                feedback = {"reviews": [{"run_id": rid, "feedback": "Keep the header"}]}
                (prior / "feedback.json").write_text(json.dumps(feedback), encoding="utf-8")
                benchmark = self.report()
                page = group / "review.html"
                proc = self.run_static_review(
                    self.root,
                    page,
                    "--benchmark",
                    str(self.root / "benchmark.json"),
                    "--previous-workspace",
                    str(prior),
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                data = extract_embedded_data(page)
                self.assertEqual(len(data["runs"]), 2)
                current = next(r for r in data["runs"] if r["id"] == rid)
                self.assertEqual((current["eval_id"], current["prompt"]), (0, "Export rows"))
                self.assertIsNotNone(current["grading"])
                self.assertEqual(current["grading"]["summary"]["passed"], 3)
                self.assertEqual(current["outputs"][0]["content"], "sample")
                self.assertEqual(data["previous_feedback"][rid], "Keep the header")
                self.assertEqual(data["previous_outputs"][rid][0]["content"], "before")
                self.assertEqual(data["benchmark"], benchmark)
                self.assertEqual(data["runs"][0]["id"], rid)

    @unittest.skipIf(sys.version_info < (3, 10), "Viewer requires Python 3.10+")
    def test_ungraded_review_prefers_nearest_metadata(self):
        review = load_review()
        run = self.seed("with_skill", number=1)
        (run / "grading.json").unlink()
        (run.parent / "eval_metadata.json").write_text(
            '{"eval_id":0,"prompt":"Config"}', encoding="utf-8"
        )
        self.assertEqual(review.build_run(self.root, run)["prompt"], "Config")
        (run / "eval_metadata.json").write_text(
            '{"eval_id":0,"prompt":"Run"}', encoding="utf-8"
        )
        data = review.build_run(self.root, run)
        self.assertEqual(data["prompt"], "Run")
        self.assertIsNone(data["grading"])

    @unittest.skipIf(sys.version_info < (3, 10), "Viewer requires Python 3.10+")
    def test_review_static_preserves_ids_order_and_previous_feedback(self):
        layouts = (
            (None, False, "eval-0-export-with_skill", "eval-0-export-old_skill"),
            (1, False, "eval-0-export-with_skill-run-1", "eval-0-export-old_skill-run-1"),
            (None, True, "runs-eval-0-export-with_skill", "runs-eval-0-export-old_skill"),
            (1, True, "runs-eval-0-export-with_skill-run-1", "runs-eval-0-export-old_skill-run-1"),
        )
        for number, legacy, with_id, old_id in layouts:
            with self.subTest(number=number, legacy=legacy):
                group = self.base / f"ids-{number}-{legacy}"
                self.root = group / "iteration-2"
                prior = group / "iteration-1"
                prev_with = self.seed("with_skill", number=number, legacy=legacy, root=prior)
                prev_old = self.seed("old_skill", 2, number=number, legacy=legacy, root=prior)
                (prev_with / "outputs/report.txt").write_text("prior with", encoding="utf-8")
                (prev_old / "outputs/report.txt").write_text("prior old", encoding="utf-8")
                feedback = {
                    "reviews": [
                        {"run_id": with_id, "feedback": "Keep the header"},
                        {"run_id": old_id, "feedback": "Fix baseline totals"},
                    ]
                }
                (prior / "feedback.json").write_text(json.dumps(feedback), encoding="utf-8")

                self.seed("old_skill", 2, number=number, legacy=legacy)
                self.seed("with_skill", 3, number=number, legacy=legacy)
                page = group / "review.html"
                proc = self.run_static_review(
                    self.root,
                    page,
                    "--previous-workspace",
                    str(prior),
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertIn("Static viewer written to:", proc.stdout)
                self.assertNotIn("http://localhost", proc.stdout)
                data = extract_embedded_data(page)
                self.assertEqual([r["id"] for r in data["runs"]], [with_id, old_id])
                self.assertEqual(
                    [(r["eval_id"], r["prompt"]) for r in data["runs"]],
                    [(0, "Export rows"), (0, "Export rows")],
                )
                self.assertEqual(
                    data["previous_feedback"],
                    {with_id: "Keep the header", old_id: "Fix baseline totals"},
                )
                self.assertEqual(data["previous_outputs"][with_id][0]["content"], "prior with")
                self.assertEqual(data["previous_outputs"][old_id][0]["content"], "prior old")

    @unittest.skipIf(sys.version_info < (3, 10), "Viewer requires Python 3.10+")
    def test_review_metadata_boundary_fallback_and_mixed_eval_ids(self):
        review = load_review()
        for legacy in (False, True):
            with self.subTest(legacy=legacy):
                workspace = self.base / f"boundary-{legacy}"
                run = self.seed("with_skill", number=1, legacy=legacy, root=workspace)
                eval_dir = run.parent.parent
                (eval_dir / "eval_metadata.json").unlink()
                (run / "grading.json").unlink()
                (workspace / "eval_metadata.json").write_text(
                    '{"eval_id":99,"prompt":"Outer root prompt"}', encoding="utf-8"
                )
                if legacy:
                    (workspace / "runs/eval_metadata.json").write_text(
                        '{"eval_id":98,"prompt":"Outer runs prompt"}', encoding="utf-8"
                    )

                built = review.build_run(workspace, run)
                self.assertEqual(built["prompt"], "(No prompt found)")
                self.assertIsNone(built["eval_id"])
                self.assertIsNone(built["grading"])
                self.assertEqual(
                    review.metadata_paths(workspace, run),
                    [
                        run / "eval_metadata.json",
                        run.parent / "eval_metadata.json",
                        eval_dir / "eval_metadata.json",
                    ],
                )

                (run / "transcript.md").write_text(
                    "## Eval Prompt\n\nFallback from transcript\n\n## Result\nDone\n",
                    encoding="utf-8",
                )
                self.assertEqual(
                    review.build_run(workspace, run)["prompt"],
                    "Fallback from transcript",
                )

        with self.subTest("non-eval directory stops at workspace root"):
            workspace = self.base / "plain-workspace"
            run = workspace / "custom-run"
            (run / "outputs").mkdir(parents=True)
            (run / "outputs/report.txt").write_text("ok", encoding="utf-8")
            (self.base / "eval_metadata.json").write_text(
                '{"eval_id":77,"prompt":"Outside workspace"}', encoding="utf-8"
            )
            self.assertEqual(review.build_run(workspace, run)["prompt"], "(No prompt found)")
            self.assertEqual(
                review.metadata_paths(workspace, run),
                [run / "eval_metadata.json", workspace / "eval_metadata.json"],
            )

        with self.subTest("ungraded run with missing eval_id sorts cleanly after numbered evals"):
            workspace = self.base / "mixed-order"
            self.seed("old_skill", 2, root=workspace)
            self.seed("with_skill", 3, root=workspace)
            orphan = workspace / "eval-ungraded/without_skill"
            (orphan / "outputs").mkdir(parents=True)
            (orphan / "outputs/report.txt").write_text("ungraded", encoding="utf-8")
            runs = review.find_runs(workspace)
            self.assertEqual(
                [r["id"] for r in runs],
                [
                    "eval-0-export-with_skill",
                    "eval-0-export-old_skill",
                    "eval-ungraded-without_skill",
                ],
            )
            self.assertIsNone(runs[2]["grading"])

    @unittest.skipIf(sys.version_info < (3, 10), "Viewer requires Python 3.10+")
    def test_evaluation_outputs_do_not_hide_configuration_runs(self):
        review = load_review()
        case = self.root / "eval-0-export"
        (case / "outputs").mkdir(parents=True)
        (case / "outputs/other.txt").write_text("standalone", encoding="utf-8")
        self.assertEqual([r["id"] for r in review.find_runs(self.root)], ["eval-0-export"])

        self.seed("with_skill")
        self.seed("old_skill", 2)
        self.assertEqual(
            [r["id"] for r in review.find_runs(self.root)],
            ["eval-0-export-with_skill", "eval-0-export-old_skill"],
        )

    @unittest.skipIf(sys.version_info < (3, 10), "Viewer requires Python 3.10+")
    def test_review_keeps_eval_prefixed_config_inside_its_evaluation(self):
        review = load_review()
        for legacy in (False, True):
            with self.subTest(legacy=legacy):
                root = self.base / f"custom-{legacy}"
                for number in (10, 2):
                    self.seed("eval-control", number=number, root=root, legacy=legacy)
                runs = review.find_runs(root)
                self.assertEqual([r["prompt"] for r in runs], ["Export rows", "Export rows"])
                self.assertEqual([r["id"].split("-run-")[-1] for r in runs], ["2", "10"])

    @unittest.skipIf(sys.version_info < (3, 10), "Viewer requires Python 3.10+")
    def test_review_cli_help_and_usage_header(self):
        help_run = subprocess.run(
            [sys.executable, "-B", "eval-viewer/generate_review.py", "--help"],
            cwd=SKILL,
            text=True,
            capture_output=True,
            timeout=15,
        )
        self.assertEqual(help_run.returncode, 0, help_run.stderr)
        for flag in ("--previous-workspace", "--benchmark", "--static"):
            self.assertIn(flag, help_run.stdout)
        self.assertIn("previous iteration's workspace directory", " ".join(help_run.stdout.split()))
        self.assertNotIn("--previous-feedback", help_run.stdout)

        source = (SKILL / "eval-viewer/generate_review.py").read_text(encoding="utf-8")
        self.assertNotIn("--previous-feedback", source)
        self.assertIn(
            "python eval-viewer/generate_review.py <workspace>/iteration-2 "
            "--previous-workspace <workspace>/iteration-1 "
            "--benchmark <workspace>/iteration-2/benchmark.json "
            "--static <workspace>/iteration-2/review.html",
            source,
        )

    @unittest.skipIf(sys.version_info < (3, 10), "Viewer requires Python 3.10+")
    def test_review_discovers_skill_config_within_eval_scope_only(self):
        review = load_review()

        with self.subTest("standalone skill config"):
            root = self.base / "skill-only"
            self.seed("skill", 3, root=root)
            benchmark = self.report(root=root)
            page = self.base / "skill-only.html"
            proc = self.run_static_review(
                root, page, "--benchmark", str(root / "benchmark.json")
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = extract_embedded_data(page)
            self.assertEqual([r["id"] for r in data["runs"]], ["eval-0-export-skill"])
            self.assertEqual(
                (data["runs"][0]["eval_id"], data["runs"][0]["prompt"]),
                (0, "Export rows"),
            )
            self.assertEqual(data["runs"][0]["grading"]["summary"]["passed"], 3)
            self.assertEqual(data["runs"][0]["outputs"][0]["content"], "sample")
            self.assertEqual(data["benchmark"], benchmark)
            self.assertEqual(data["benchmark_configs"], ["skill"])

        layouts = (
            (
                "flat",
                None,
                False,
                ["eval-0-export-with_skill", "eval-0-export-skill"],
            ),
            (
                "repeated",
                (10, 2),
                False,
                [
                    "eval-0-export-with_skill-run-2",
                    "eval-0-export-with_skill-run-10",
                    "eval-0-export-skill-run-2",
                    "eval-0-export-skill-run-10",
                ],
            ),
            (
                "legacy flat",
                None,
                True,
                ["runs-eval-0-export-with_skill", "runs-eval-0-export-skill"],
            ),
            (
                "legacy repeated",
                (10, 2),
                True,
                [
                    "runs-eval-0-export-with_skill-run-2",
                    "runs-eval-0-export-with_skill-run-10",
                    "runs-eval-0-export-skill-run-2",
                    "runs-eval-0-export-skill-run-10",
                ],
            ),
        )
        for label, numbers, legacy, expected_ids in layouts:
            with self.subTest(layout=label):
                group = self.base / f"skill-{label.replace(' ', '-')}"
                prior = group / "iteration-1"
                current = group / "iteration-2"
                seq = (None,) if numbers is None else numbers
                for number in seq:
                    prev_with = self.seed(
                        "with_skill", 3, number=number, legacy=legacy, root=prior
                    )
                    prev_skill = self.seed(
                        "skill", 2, number=number, legacy=legacy, root=prior
                    )
                    (prev_with / "outputs/report.txt").write_text(
                        "prior with", encoding="utf-8"
                    )
                    (prev_skill / "outputs/report.txt").write_text(
                        "prior skill", encoding="utf-8"
                    )
                    self.seed("skill", 2, number=number, legacy=legacy, root=current)
                    self.seed(
                        "with_skill", 3, number=number, legacy=legacy, root=current
                    )
                feedback = {
                    "reviews": [
                        {"run_id": rid, "feedback": f"Note for {rid}"}
                        for rid in expected_ids
                    ]
                }
                (prior / "feedback.json").write_text(
                    json.dumps(feedback), encoding="utf-8"
                )
                benchmark = self.report(root=current)
                page = group / "review.html"
                proc = self.run_static_review(
                    current,
                    page,
                    "--benchmark",
                    str(current / "benchmark.json"),
                    "--previous-workspace",
                    str(prior),
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                data = extract_embedded_data(page)
                self.assertEqual([r["id"] for r in data["runs"]], expected_ids)
                self.assertEqual(
                    [(r["eval_id"], r["prompt"]) for r in data["runs"]],
                    [(0, "Export rows")] * len(expected_ids),
                )
                self.assertEqual(
                    data["previous_feedback"],
                    {rid: f"Note for {rid}" for rid in expected_ids},
                )
                for rid in expected_ids:
                    expected_prior = "prior with" if "with_skill" in rid else "prior skill"
                    self.assertEqual(
                        data["previous_outputs"][rid][0]["content"], expected_prior
                    )
                self.assertEqual(data["benchmark"], benchmark)
                self.assertEqual(data["benchmark_configs"], ["with_skill", "skill"])

        with self.subTest("ungraded skill config flat and repeated"):
            for number, expected_id in ((None, "eval-0-export-skill"), (1, "eval-0-export-skill-run-1")):
                root = self.base / f"skill-ungraded-{number}"
                run = self.seed("skill", number=number, root=root)
                (run / "grading.json").unlink()
                runs = review.find_runs(root)
                self.assertEqual([r["id"] for r in runs], [expected_id])
                self.assertEqual(runs[0]["prompt"], "Export rows")
                self.assertIsNone(runs[0]["grading"])

        with self.subTest("preserves auxiliary skill, control, and nested dir exclusions"):
            root = self.base / "skill-traps"
            self.seed("with_skill", 3, number=1, root=root)
            traps = (
                "skill/outputs",
                "skill/eval-0-export/with_skill/outputs",
                "runs/skill/outputs",
                "eval-0-export/with_skill/skill/outputs",
                "eval-0-export/inputs/outputs",
                "eval-0-export/.git/outputs",
                "eval-0-export/node_modules/pkg/outputs",
                "eval-0-export/__pycache__/outputs",
                "eval-0-export/outputs/nested/outputs",
                "eval-1-standalone/skill/examples/demo/outputs",
                "eval-1-standalone/skill/run-0/outputs",
                "eval-1-standalone/skill/run-01/outputs",
                "eval-1-standalone/skill/run-1/nested/outputs",
            )
            for rel in traps:
                target = root / rel
                target.mkdir(parents=True, exist_ok=True)
                (target / "leak.txt").write_text("leak", encoding="utf-8")
            (root / "eval-1-standalone/skill/SKILL.md").write_text(
                "---\nname: aux\n---\n", encoding="utf-8"
            )
            (root / "eval-1-standalone/outputs").mkdir(parents=True, exist_ok=True)
            (root / "eval-1-standalone/outputs/standalone.txt").write_text(
                "standalone", encoding="utf-8"
            )
            self.assertEqual(
                [r["id"] for r in review.find_runs(root)],
                ["eval-0-export-with_skill-run-1", "eval-1-standalone"],
            )

        with self.subTest("valid skill config takes precedence over eval-level outputs"):
            root = self.base / "skill-over-eval-outputs"
            self.seed("skill", 3, root=root)
            (root / "eval-0-export/outputs").mkdir(parents=True, exist_ok=True)
            (root / "eval-0-export/outputs/aux.txt").write_text("aux", encoding="utf-8")
            self.assertEqual(
                [r["id"] for r in review.find_runs(root)],
                ["eval-0-export-skill"],
            )

    def parse_embedded_html(self, html: str) -> dict:
        literal = html.partition("const EMBEDDED_DATA = ")[2].splitlines()[0]
        self.assertNotIn("<", literal)
        return json.loads(literal.removesuffix(";"))

    @unittest.skipIf(sys.version_info < (3, 10), "Viewer requires Python 3.10+")
    def test_review_preserves_benchmark_config_order_and_template_guards(self):
        review = load_review()
        legacy_lookup = 'const configs = Object.keys(summary).filter(k => k !== "delta");'
        expected_lookup = (
            'const configs = (Array.isArray(EMBEDDED_DATA.benchmark_configs) '
            '? EMBEDDED_DATA.benchmark_configs '
            ': Object.keys(summary)).filter(k => k !== "delta");'
        )
        template_text = (SKILL / "eval-viewer/viewer.html").read_text(encoding="utf-8")

        cases = (
            ("numeric baseline", [("1", 2), ("with_skill", 3)], ["with_skill", "1"], "+0.25"),
            (
                "three configs with numeric third",
                [("1", 1), ("old_skill", 2), ("with_skill", 3)],
                ["with_skill", "old_skill", "1"],
                "+0.25",
            ),
            ("lexical numeric names", [("2", 2), ("10", 3)], ["10", "2"], "+0.25"),
            ("with_skill and skill", [("skill", 2), ("with_skill", 3)], ["with_skill", "skill"], "+0.25"),
        )
        for label, seeded, expected_order, expected_delta in cases:
            with self.subTest(case=label):
                root = self.base / f"order-{label.replace(' ', '-')}"
                for name, passed in seeded:
                    self.seed(name, passed, root=root)
                benchmark = self.report(root=root)
                self.assertEqual(benchmark["run_summary"]["delta"]["pass_rate"], expected_delta)
                page = root / "review.html"
                proc = self.run_static_review(
                    root, page, "--benchmark", str(root / "benchmark.json")
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                html = page.read_text(encoding="utf-8")
                self.assertEqual(html.count("<script"), template_text.count("<script"))
                self.assertEqual(html.count("</script>"), template_text.count("</script>"))
                data = self.parse_embedded_html(html)
                self.assertEqual(data["benchmark"], benchmark)
                self.assertEqual(data["benchmark_configs"], expected_order)
                self.assertNotIn("delta", data["benchmark_configs"])
                render_fn = html[
                    html.index("function renderBenchmark()"):html.index("// ---- Start ----")
                ]
                self.assertNotIn(legacy_lookup, render_fn)
                self.assertEqual(render_fn.count(expected_lookup), 1)
                self.assertIn('const configA = configs[0] || "config_a";', render_fn)
                self.assertIn('const configB = configs[1] || "config_b";', render_fn)
                self.assertIn("const a = summary[configA] || {};", render_fn)
                self.assertIn("const b = summary[configB] || {};", render_fn)

        with self.subTest("manual report preserves summary key order, escapes <, and excludes delta"):
            manual = {
                "metadata": {"skill_name": "manual"},
                "runs": [],
                "run_summary": {
                    "delta": {"pass_rate": "+0.25"},
                    "2": {"pass_rate": {"mean": 0.75, "stddev": 0.0}},
                    "10</script>": {"pass_rate": {"mean": 0.5, "stddev": 0.0}},
                },
                "notes": [],
            }
            html = review.generate_html([], "manual", benchmark=manual)
            data = self.parse_embedded_html(html)
            self.assertEqual(data["benchmark"], manual)
            self.assertEqual(data["benchmark_configs"], ["2", "10</script>"])

        with self.subTest("missing or non-mapping run_summary yields empty config list"):
            for bad_benchmark in ({"metadata": {"skill_name": "empty"}}, {"run_summary": ["bad"]}):
                html = review.generate_html([], "empty", benchmark=bad_benchmark)
                data = self.parse_embedded_html(html)
                self.assertEqual(data["benchmark_configs"], [])

        with self.subTest("no benchmark omits benchmark_configs and preserves literal anchor in outputs"):
            root = self.base / "anchor-in-output"
            run = self.seed("with_skill", 3, root=root)
            payload = f"{legacy_lookup}\n/*__EMBEDDED_DATA__*/\n</script>"
            (run / "outputs/report.txt").write_text(payload, encoding="utf-8")
            runs = review.find_runs(root)

            data_plain = self.parse_embedded_html(review.generate_html(runs, "sample"))
            self.assertNotIn("benchmark", data_plain)
            self.assertNotIn("benchmark_configs", data_plain)
            self.assertEqual(data_plain["runs"][0]["outputs"][0]["content"], payload)

            benchmark = self.report(root=root)
            data_bench = self.parse_embedded_html(
                review.generate_html(runs, "sample", benchmark=benchmark)
            )
            self.assertEqual(data_bench["runs"][0]["outputs"][0]["content"], payload)
            self.assertEqual(data_bench["benchmark_configs"], ["with_skill"])

        with self.subTest("missing or duplicated template anchors fail loudly and viewer.html stays upstream"):
            self.assertEqual(template_text.count(legacy_lookup), 1)
            for bad_template in (
                "/*__EMBEDDED_DATA__*/",
                f"{legacy_lookup}\n{legacy_lookup}\n/*__EMBEDDED_DATA__*/",
                legacy_lookup,
                f"{legacy_lookup}\n/*__EMBEDDED_DATA__*/\n/*__EMBEDDED_DATA__*/",
            ):
                with self.assertRaises(RuntimeError):
                    review._render_template(bad_template, {"runs": []})


if __name__ == "__main__":
    unittest.main()
