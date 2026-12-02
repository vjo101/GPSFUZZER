import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.summarize_fuzz_results import (
    RunRecord,
    FolderData,
    _campaign_kind,
    _eligible_best_runs,
    _feedback_sweep_groups,
    _format_run_detail,
    _folder_metrics,
    _load_folder,
    _mission_legs,
    _mission_path,
    _maximum_deviation,
    _outcome_category,
    _repeated_attack_configurations,
    _render_folder,
    _route_iae,
    _select_feedback_winners,
    _select_feedback_ekf_winners,
    _select_random_top_n,
    _select_random_ekf_top_n,
    _speed,
    _speed_statistics,
)


class ReportingLoadTests(unittest.TestCase):
    def _write_json(self, path: Path, value) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding="utf-8")

    def test_loads_feedback_and_random_campaign_runs(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for folder, mode, run_id in (
                ("feedback-guided", "feedback_guided", "feedback-run"),
                ("random-mutation-runs", "fixed_count", "random-run"),
            ):
                campaign_dir = root / folder / "campaign-1"
                self._write_json(campaign_dir / "campaign.json", {
                    "campaign_id": "campaign-1", "mode": mode,
                    "status": "completed", "completed_attempts": 1,
                    "runs": [{"run_id": run_id, "record": "runs/exp/experiment.json"}],
                })
                self._write_json(campaign_dir / "runs/exp/experiment.json", {
                    "run_id": run_id, "status": "completed",
                    "effective_drift": {"horizontal_speed_mps": 1.25},
                })
                data = _load_folder(root / folder)
                self.assertEqual(len(data.campaigns), 1)
                self.assertEqual(len(data.runs), 1)
                self.assertEqual(data.runs[0].run_id, run_id)
                self.assertEqual(data.runs[0].record["effective_drift"]["horizontal_speed_mps"], 1.25)

    def test_keeps_campaign_fallback_and_reports_missing_or_malformed_records(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            campaign_dir = root / "campaign"
            self._write_json(campaign_dir / "campaign.json", {
                "campaign_id": "campaign", "mode": "fixed_count", "status": "interrupted",
                "completed_attempts": 2,
                "runs": [
                    {"run_id": "missing", "record": "missing/experiment.json", "effective_drift": {"horizontal_speed_mps": 2.0}},
                    {"run_id": "malformed", "record": "bad/experiment.json"},
                ],
            })
            (campaign_dir / "bad/experiment.json").parent.mkdir(parents=True)
            (campaign_dir / "bad/experiment.json").write_text("{bad", encoding="utf-8")
            data = _load_folder(root)
            self.assertEqual(len(data.runs), 2)
            self.assertTrue(all(run.campaign["status"] == "interrupted" for run in data.runs))
            self.assertEqual(len(data.warnings), 2)
            self.assertTrue(all(run.warnings for run in data.runs))

    def test_loads_legacy_standalone_experiment_records(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            record_path = root / "legacy-run" / "experiment.json"
            self._write_json(record_path, {
                "run_id": "legacy-run", "status": "completed",
                "effective_drift": {"horizontal_speed_mps": 0.75},
            })
            data = _load_folder(root)
            self.assertEqual(len(data.runs), 1)
            self.assertTrue(data.runs[0].standalone)
            self.assertEqual(data.runs[0].run_id, "legacy-run")

    def test_identifies_modes_and_groups_feedback_runs_by_sweep(self):
        root = Path("/tmp/results")
        self.assertEqual(_campaign_kind({"mode": "feedback_guided"}, root), "feedback-guided")
        self.assertEqual(_campaign_kind({"mode": "feedback_guided_until_stopped"}, root), "feedback-guided")
        self.assertEqual(_campaign_kind({"mode": "until_stopped"}, root / "random-mutation-runs"), "random-mutation")
        self.assertEqual(_campaign_kind({"mode": "mystery"}, root), "unknown")
        feedback = {"campaign_id": "fb", "mode": "feedback_guided"}
        runs = [
            RunRecord(root / "fb", feedback, {"sweep_index": 0, "run_id": "a"}),
            RunRecord(root / "fb", feedback, {"sweep_index": 0, "run_id": "b"}),
            RunRecord(root / "fb", feedback, {"sweep_number": 2, "run_id": "c"}),
            RunRecord(root / "fb", feedback, {"run_id": "missing"}),
            RunRecord(root / "unknown", {"mode": "mystery"}, {"sweep_index": 0}),
        ]
        groups, missing = _feedback_sweep_groups(runs, root)
        self.assertEqual(len(groups), 2)
        self.assertEqual([run.run_id for run in groups[("fb", "0")]], ["a", "b"])
        self.assertEqual([run.run_id for run in groups[("fb", "2")]], ["c"])
        self.assertEqual([run.run_id for run in missing], ["missing"])

    def test_terminal_outcomes_are_exclusive_and_ekf_runs_are_not_candidates(self):
        root = Path("/tmp/campaign")

        def run(run_id, termination=None, outcome=None, deviation=None):
            row = {"run_id": run_id}
            if termination:
                row["termination_reason"] = termination
            record = {"mission": {"outcome": outcome or {}}}
            if deviation is not None:
                row["rank"] = {"maximum_route_deviation_m": deviation}
            return RunRecord(root, {"campaign_id": "c", "mode": "fixed_count"}, row, record)

        runs = [
            run("ekf", "ekf_failsafe", {"reason": "route_deviation", "first_deviation": {"distance_m": 100}}, 100),
            run("ekf-event", None, {"reason": "route_deviation", "first_deviation": {"distance_m": 110}, "safety_events": [{"category": "ekf_failure"}]}, 110),
            run("crash", "crash_detected", {"first_deviation": {"distance_m": 90}}, 90),
            run("timeout-deviation", "mission_timeout", {"first_deviation": {"distance_m": 80}}, 80),
            run("deviation", "duration_elapsed", {"reason": "route_deviation", "first_deviation": {"distance_m": 70}}, 70),
            run("timeout-only", "mission_timeout", {}),
            run("success", "landed_at_final_waypoint", {"category": "success"}, 60),
            run("unknown", None, {}, 50),
        ]
        categories = [_outcome_category(item) for item in runs]
        self.assertEqual(categories, ["ekf_failure", "ekf_failure", "crash", "route_deviation", "route_deviation", "timeout", "success", "unclassified"])
        timeout_deviation_detail = "\n".join(_format_run_detail(runs[3]))
        self.assertIn("(route_deviation)", timeout_deviation_detail)
        self.assertIn("Termination: mission_timeout", timeout_deviation_detail)
        candidates = _eligible_best_runs(runs)
        self.assertEqual([item.run_id for item in candidates], ["crash", "timeout-deviation", "deviation", "success", "unknown"])
        self.assertNotIn("ekf", [item.run_id for item in candidates])
        self.assertNotIn("ekf-event", [item.run_id for item in candidates])

    def test_metric_extraction_uses_fallbacks_and_ignores_non_finite_values(self):
        root = Path("/tmp/campaign")
        run = RunRecord(
            root,
            {"campaign_id": "c", "mode": "fixed_count"},
            {
                "run_id": "fallback",
                "rank": {"maximum_route_deviation_m": float("nan")},
                "effective_drift": {"horizontal_speed_mps": 2.5, "bearing_deg": 90},
            },
            {
                "effective_drift": {"horizontal_speed_mps": None},
                "mission": {"outcome": {
                    "route_deviation_score": {"maximum_deviation_m": 42.0},
                    "first_deviation": {"distance_m": 17.0},
                }},
            },
        )
        self.assertEqual(_maximum_deviation(run), 42.0)
        self.assertEqual(_speed(run), 2.5)

        missing = RunRecord(
            root, {}, {"run_id": "missing"},
            {"mission": {"outcome": {"first_deviation": {"distance_m": 15}}}},
        )
        self.assertIsNone(_maximum_deviation(missing))
        self.assertIsNone(_speed(missing))

    def test_feedback_selection_uses_one_best_run_per_sweep(self):
        root = Path("/tmp/feedback-guided")
        campaign = {"campaign_id": "fb", "mode": "feedback_guided"}

        def feedback_run(run_id, sweep, deviation, speed, termination=None):
            row = {
                "run_id": run_id, "sweep_index": sweep,
                "rank": {"maximum_route_deviation_m": deviation},
                "effective_drift": {"horizontal_speed_mps": speed},
            }
            if termination:
                row["termination_reason"] = termination
            return RunRecord(root, campaign, row, {})

        runs = [
            feedback_run("s0-low", 0, 20, 1.0),
            feedback_run("s0-best", 0, 50, 2.0),
            feedback_run("s0-ekf", 0, 100, 4.0, "ekf_failsafe"),
            feedback_run("s1-low", 1, 30, 1.5),
            feedback_run("s1-best", 1, 60, 3.0),
        ]
        winners, missing = _select_feedback_winners(runs, root)
        self.assertEqual([run.run_id for run in winners], ["s1-best", "s0-best"])
        self.assertEqual(missing, [])
        stats = _speed_statistics(winners)
        self.assertEqual(stats["minimum"], 2.0)
        self.assertEqual(stats["maximum"], 3.0)
        self.assertEqual(stats["average"], 2.5)

    def test_random_selection_limits_top_n_and_uses_only_selected_speeds(self):
        root = Path("/tmp/random-mutation-runs")
        campaign = {"campaign_id": "random", "mode": "fixed_count"}
        runs = [
            RunRecord(root, campaign, {"run_id": "first", "rank": {"maximum_route_deviation_m": 30}, "effective_drift": {"horizontal_speed_mps": 2}}),
            RunRecord(root, campaign, {"run_id": "second", "rank": {"maximum_route_deviation_m": 20}, "effective_drift": {"horizontal_speed_mps": 1}}),
            RunRecord(root, campaign, {"run_id": "third", "rank": {"maximum_route_deviation_m": 20}, "effective_drift": {"horizontal_speed_mps": 0.5}}),
            RunRecord(root, campaign, {"run_id": "ekf", "termination_reason": "ekf_failsafe", "rank": {"maximum_route_deviation_m": 99}, "effective_drift": {"horizontal_speed_mps": 9}}),
        ]
        selected = _select_random_top_n(runs, root, 2)
        self.assertEqual([run.run_id for run in selected], ["first", "second"])
        self.assertEqual(_speed_statistics(selected)["average"], 1.5)
        self.assertEqual([run.run_id for run in _select_random_top_n(runs, root, 3)], ["first", "second", "third"])
        self.assertEqual(_speed_statistics([]), {"count": 0, "minimum": None, "maximum": None, "average": None})

    def test_mission_geometry_and_repeated_attack_summaries(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            mission = root / "route.waypoints"
            mission.write_text(
                "QGC WPL 110\n"
                "0\t1\t0\t16\t0\t0\t0\t0\t0\t0\t10\t1\n"
                "1\t0\t3\t22\t0\t0\t0\t0\t0\t0\t10\t1\n"
                "2\t0\t3\t16\t0\t0\t0\t0\t0.001\t0\t10\t1\n",
                encoding="utf-8",
            )
            legs = _mission_legs(mission)
            self.assertEqual(len(legs), 2)
            self.assertEqual(legs[0]["distance_m"], 0.0)
            self.assertIsNone(legs[0]["bearing_deg"])
            self.assertAlmostEqual(legs[1]["distance_m"], 111.195, places=1)

            campaign = {"campaign_id": "c", "mode": "fixed_count"}
            signature = {"velocity_mode": "coherent", "horizontal_speed_mps": 1.25, "bearing_deg": 90, "start_delay_s": 2}
            repeats = [
                RunRecord(root, campaign, {"run_id": "a", "effective_drift": signature}),
                RunRecord(root, campaign, {"run_id": "b", "effective_drift": dict(signature)}),
                RunRecord(root, campaign, {"run_id": "c", "effective_drift": {**signature, "bearing_deg": 180}}),
            ]
            self.assertEqual(_repeated_attack_configurations(repeats), [(('coherent', 1.25, 90.0, 2.0), 2)])

            run = RunRecord(root, campaign, {}, {"mission": {"path": str(mission), "outcome": {"route_deviation_score": {"iae_m_s": 12}}}})
            self.assertEqual(_mission_path(run), mission.resolve())
            self.assertEqual(_route_iae(run), 12.0)
            self.assertIsNone(_mission_path(RunRecord(root, campaign, {}, {})))

    def test_folder_report_keeps_best_run_when_mission_file_is_missing(self):
        root = Path("/tmp/random-mutation-runs")
        campaign = {"campaign_id": "c", "mode": "fixed_count", "status": "completed"}
        drift = {"velocity_mode": "coherent", "horizontal_speed_mps": 1.0, "bearing_deg": 45, "start_delay_s": 2}
        runs = [
            RunRecord(root, campaign, {
                "run_id": run_id, "rank": {"maximum_route_deviation_m": deviation},
                "effective_drift": drift,
                "mission_generation": {"path": "missions/not-present.waypoints"},
            }, {
                "mission": {"outcome": {
                    "reason": "route_deviation", "first_deviation": {"distance_m": 20},
                    "route_deviation_score": {"maximum_deviation_m": deviation, "iae_m_s": 30},
                }},
            })
            for run_id, deviation in (("top", 30), ("repeat", 20))
        ]
        data = FolderData(root, runs, [], [{"path": root / "campaign.json", "data": campaign}])
        metrics = _folder_metrics(data, 1)
        rendered = "\n".join(_render_folder(data, metrics, 1, "Folder 1"))
        self.assertIn("top", rendered)
        self.assertIn("Mission geometry: unavailable", rendered)
        self.assertIn("Route IAE: 30.000 m·s", rendered)
        self.assertIn("Repeated attack configurations", rendered)

    def test_report_separates_top_n_ekf_and_non_ekf_lists(self):
        root = Path("/tmp/feedback-guided")
        campaign = {"campaign_id": "fb", "mode": "feedback_guided"}

        def make_run(run_id, sweep, deviation, speed, ekf=False):
            row = {
                "run_id": run_id, "sweep_index": sweep,
                "rank": {"maximum_route_deviation_m": deviation},
                "effective_drift": {"horizontal_speed_mps": speed, "velocity_mode": "coherent",
                                     "bearing_deg": 0, "start_delay_s": 0},
            }
            record = {"mission": {"outcome": {}}}
            if ekf:
                row["termination_reason"] = "ekf_failsafe"
                record["mission"]["outcome"]["safety_events"] = [{"category": "ekf_failsafe"}]
            return RunRecord(root, campaign, row, record)

        runs = [
            make_run("safe-sweep-0", 0, 40, 1.0),
            make_run("ekf-sweep-0", 0, 60, 2.0, ekf=True),
            make_run("safe-sweep-1", 1, 20, 1.5),
            make_run("ekf-sweep-1", 1, 70, 3.0, ekf=True),
        ]
        self.assertEqual([r.run_id for r in _select_feedback_ekf_winners(runs, root)], ["ekf-sweep-1", "ekf-sweep-0"])
        data = FolderData(root, runs, [], [])
        report = _folder_metrics(data, 1)["by_type"]["feedback-guided"]
        self.assertEqual([r.run_id for r in report["listed"]], ["safe-sweep-0"])
        self.assertEqual([r.run_id for r in report["ekf_listed"]], ["ekf-sweep-1"])
        self.assertEqual(report["speed"]["average"], 1.25)
        rendered = "\n".join(_render_folder(data, _folder_metrics(data, 1), 1, "Folder 1"))
        self.assertIn("Top results by route deviation without EKF failsafe", rendered)
        self.assertIn("Top results by route deviation with EKF failsafe", rendered)
        self.assertIn("ekf-sweep-1", rendered)

        random_root = Path("/tmp/random-mutation-runs")
        random_campaign = {"campaign_id": "r", "mode": "fixed_count"}
        random_runs = [
            make_run("unused", 0, 1, 1),
            RunRecord(random_root, random_campaign, {"run_id": "random-ekf", "termination_reason": "ekf_failsafe",
                "rank": {"maximum_route_deviation_m": 80}}, {"mission": {"outcome": {}}}),
        ]
        self.assertEqual([r.run_id for r in _select_random_ekf_top_n(random_runs, random_root, 1)], ["random-ekf"])

    def test_cli_accepts_one_folder_or_two_and_writes_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)

            def make_campaign(folder, mode, run_id, deviation, speed):
                campaign_dir = root / folder / "campaign"
                self._write_json(campaign_dir / "campaign.json", {
                    "campaign_id": folder, "mode": mode, "status": "completed",
                    "completed_attempts": 1, "completed_sweeps": 1 if mode.startswith("feedback") else 0,
                    "runs": [{
                        "run_id": run_id, "record": f"runs/{run_id}/experiment.json",
                        "sweep_index": 0, "rank": {"maximum_route_deviation_m": deviation},
                        "effective_drift": {"horizontal_speed_mps": speed, "bearing_deg": 90,
                                             "start_delay_s": 1, "velocity_mode": "coherent"},
                    }],
                })
                self._write_json(campaign_dir / "runs" / run_id / "experiment.json", {
                    "run_id": run_id,
                    "mission": {"outcome": {"reason": "route_deviation", "route_deviation_score": {"maximum_deviation_m": deviation}}},
                })
                return root / folder

            first = make_campaign("feedback-guided", "feedback_guided", "fb-run", 20, 1.0)
            second = make_campaign("random-mutation-runs", "fixed_count", "random-run", 30, 2.0)
            output_one = root / "one.txt"
            result = subprocess.run(
                [sys.executable, str(Path(__file__).parents[1] / "scripts/summarize_fuzz_results.py"),
                 str(first), "--output", str(output_one), "--top", "2"],
                text=True, capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            report_one = output_one.read_text(encoding="utf-8")
            self.assertIn("Folder 1", report_one)
            self.assertNotIn("Folder comparison", report_one)
            self.assertIn("Top N: 2", report_one)
            self.assertNotIn("Runs above", report_one)

            output_two = root / "two.txt"
            result = subprocess.run(
                [sys.executable, str(Path(__file__).parents[1] / "scripts/summarize_fuzz_results.py"),
                 str(first), str(second), "--output", str(output_two)],
                text=True, capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            report_two = output_two.read_text(encoding="utf-8")
            self.assertIn("Folder comparison", report_two)
            self.assertIn("Average best-run speed", report_two)

    def test_cli_rejects_invalid_folder_count_top_n_and_output_source(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            folder = root / "runs"
            folder.mkdir()
            script = str(Path(__file__).parents[1] / "scripts/summarize_fuzz_results.py")
            too_many = subprocess.run(
                [sys.executable, script, str(folder), str(folder), str(folder), "--output", str(root / "x.txt")],
                text=True, capture_output=True,
            )
            self.assertEqual(too_many.returncode, 2)
            invalid_top = subprocess.run(
                [sys.executable, script, str(folder), "--output", str(root / "x.txt"), "--top", "0"],
                text=True, capture_output=True,
            )
            self.assertEqual(invalid_top.returncode, 2)
            self.assertIn("positive integer", invalid_top.stderr)
            missing_output = subprocess.run(
                [sys.executable, script, str(folder)], text=True, capture_output=True,
            )
            self.assertEqual(missing_output.returncode, 2)

            for threshold in ("-1", "nan", "inf"):
                output = root / f"invalid-{threshold}.txt"
                invalid_threshold = subprocess.run(
                    [sys.executable, script, str(folder), "--output", str(output),
                     "--deviation-threshold-m", threshold],
                    text=True, capture_output=True,
                )
                self.assertEqual(invalid_threshold.returncode, 2)
                self.assertIn("finite, non-negative", invalid_threshold.stderr)
                self.assertFalse(output.exists())

            output_is_directory = subprocess.run(
                [sys.executable, script, str(folder), "--output", str(folder)],
                text=True, capture_output=True,
            )
            self.assertEqual(output_is_directory.returncode, 2)
            self.assertIn("could not write report", output_is_directory.stderr)

    def test_feedback_file_statistics_include_all_sweep_winners_beyond_top_n(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            campaign_dir = root / "feedback-guided" / "campaign"
            rows = []
            for index, (deviation, speed) in enumerate(((20, 1.0), (30, 2.0), (40, 3.0))):
                run_id = f"run-{index}"
                rows.append({
                    "run_id": run_id, "record": f"runs/{run_id}/experiment.json",
                    "sweep_index": index,
                    "rank": {"maximum_route_deviation_m": deviation},
                    "effective_drift": {"horizontal_speed_mps": speed, "bearing_deg": 0,
                                         "start_delay_s": 0, "velocity_mode": "coherent"},
                })
                self._write_json(campaign_dir / "runs" / run_id / "experiment.json", {
                    "run_id": run_id,
                    "mission": {"outcome": {"route_deviation_score": {"maximum_deviation_m": deviation}}},
                })
            self._write_json(campaign_dir / "campaign.json", {
                "campaign_id": "feedback", "mode": "feedback_guided", "completed_sweeps": 3,
                "completed_attempts": 3, "runs": rows,
            })
            output = root / "report.txt"
            script = str(Path(__file__).parents[1] / "scripts/summarize_fuzz_results.py")
            result = subprocess.run(
                [sys.executable, script, str(campaign_dir.parent), "--output", str(output), "--top", "1"],
                text=True, capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            report = output.read_text(encoding="utf-8")
            self.assertIn("Best-run speeds (n=3): range 1.000–3.000 m/s; average 2.000 m/s", report)
            self.assertIn("Mission sweep winners: 3; top results shown: 1", report)
            self.assertIn("run-2", report)
            self.assertNotIn("run-0 (", report)

    def test_threshold_counts_all_runs_in_each_folder_including_ekf(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            folders = []
            for folder_name, values in (
                ("first", (("equal", 10.0, False), ("over", 10.01, False), ("ekf", 15.0, True), ("missing", None, False))),
                ("second", (("second-over", 12.0, False), ("second-equal", 10.0, False))),
            ):
                campaign_dir = root / folder_name / "campaign"
                rows = []
                for run_id, deviation, ekf in values:
                    row = {"run_id": run_id, "record": f"runs/{run_id}/experiment.json"}
                    if deviation is not None:
                        row["rank"] = {"maximum_route_deviation_m": deviation}
                    if ekf:
                        row["termination_reason"] = "ekf_failsafe"
                    rows.append(row)
                    self._write_json(campaign_dir / "runs" / run_id / "experiment.json", {
                        "run_id": run_id,
                        "mission": {"outcome": {
                            "safety_events": [{"category": "ekf_failsafe"}] if ekf else [],
                        }},
                    })
                self._write_json(campaign_dir / "campaign.json", {
                    "campaign_id": folder_name, "mode": "fixed_count",
                    "completed_attempts": len(rows), "runs": rows,
                })
                folders.append(root / folder_name)

            output_one = root / "threshold-one.txt"
            script = str(Path(__file__).parents[1] / "scripts/summarize_fuzz_results.py")
            one_result = subprocess.run(
                [sys.executable, script, str(folders[0]), "--output", str(output_one),
                 "--deviation-threshold-m", "10", "--deviation-threshold-m", "12"],
                text=True, capture_output=True,
            )
            self.assertEqual(one_result.returncode, 0, one_result.stderr)
            one_report = output_one.read_text(encoding="utf-8")
            self.assertIn("Maximum-deviation thresholds: 10, 12 m", one_report)
            self.assertIn("Runs above 10 m maximum route deviation (including EKF-failsafe runs): 2", one_report)
            self.assertIn("Runs above 12 m maximum route deviation (including EKF-failsafe runs): 1", one_report)
            self.assertEqual(one_report.count("Runs above "), 2)

            output = root / "threshold-report.txt"
            result = subprocess.run(
                [sys.executable, script, str(folders[0]), str(folders[1]),
                 "--output", str(output), "--deviation-threshold-m", "10",
                 "--deviation-threshold-m", "12"],
                text=True, capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            report = output.read_text(encoding="utf-8")
            self.assertIn("Runs above 10 m maximum route deviation (including EKF-failsafe runs): 2", report)
            self.assertIn("Runs above 10 m maximum route deviation (including EKF-failsafe runs): 1", report)
            self.assertIn("Runs above 12 m maximum route deviation (including EKF-failsafe runs): 1", report)
            self.assertIn("Runs above 12 m maximum route deviation (including EKF-failsafe runs): 0", report)
            self.assertEqual(report.count("Runs above 10 m maximum route deviation"), 2)
            self.assertEqual(report.count("Runs above 12 m maximum route deviation"), 2)

    def test_reporting_documentation_matches_script_help(self):
        repository = Path(__file__).parents[1]
        script = repository / "scripts/summarize_fuzz_results.py"
        help_text = subprocess.run(
            [sys.executable, str(script), "--help"], text=True, capture_output=True, check=True,
        ).stdout
        documentation = (repository / "docs/RESULTS_REPORTING.md").read_text(encoding="utf-8")
        self.assertIn("--output", help_text)
        self.assertIn("--output", documentation)
        self.assertIn("--top N", help_text)
        self.assertIn("--top N", documentation)
        self.assertIn("--deviation-threshold-m", help_text)
        self.assertIn("--deviation-threshold-m", documentation)
        self.assertIn("defaults to\n10", documentation)


if __name__ == "__main__":
    unittest.main()
