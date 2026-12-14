#!/usr/bin/env python3
"""Summarize or compare GPSFuzzer campaign result folders."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass, field
import json
import math
from pathlib import Path
import tempfile
from typing import Any, Iterable


@dataclass
class RunRecord:
    """Campaign row plus its referenced experiment record, when available."""

    campaign_dir: Path
    campaign: dict[str, Any]
    row: dict[str, Any]
    record: dict[str, Any] = field(default_factory=dict)
    record_path: Path | None = None
    warnings: list[str] = field(default_factory=list)
    standalone: bool = False

    @property
    def run_id(self) -> str:
        return str(
            self.row.get("run_id")
            or self.record.get("run_id")
            or (self.record_path.parent.name if self.record_path else "unknown-run")
        )

    @property
    def campaign_id(self) -> str:
        return str(self.campaign.get("campaign_id") or self.campaign_dir.name)


@dataclass
class FolderData:
    """Loaded contents and diagnostics for one user-supplied folder."""

    root: Path
    runs: list[RunRecord]
    warnings: list[str]
    campaigns: list[dict[str, Any]]


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("JSON root is not an object")
    return value


def _load_folder(folder: Path) -> FolderData:
    """Load campaign-indexed runs and legacy standalone experiment records."""
    root = folder.expanduser().resolve()
    warnings: list[str] = []
    runs: list[RunRecord] = []
    campaigns: list[dict[str, Any]] = []
    campaign_dirs: list[Path] = []
    referenced: set[Path] = set()

    campaign_paths = sorted(root.rglob("campaign.json"))
    for campaign_path in campaign_paths:
        campaign_dir = campaign_path.parent
        campaign_dirs.append(campaign_dir.resolve())
        try:
            campaign = _read_json(campaign_path)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            warnings.append(f"{campaign_path}: unable to read campaign: {exc}")
            continue
        campaigns.append({"path": campaign_path, "data": campaign})
        rows = campaign.get("runs", [])
        if not isinstance(rows, list):
            warnings.append(f"{campaign_path}: 'runs' is not a list")
            continue
        for index, row in enumerate(rows):
            if not isinstance(row, dict):
                warnings.append(f"{campaign_path}: run entry {index} is not an object")
                continue
            record_path: Path | None = None
            record: dict[str, Any] = {}
            run_warnings: list[str] = []
            record_name = row.get("record")
            if isinstance(record_name, str) and record_name:
                candidate = Path(record_name)
                record_path = candidate if candidate.is_absolute() else campaign_dir / candidate
                record_path = record_path.resolve()
                referenced.add(record_path)
                try:
                    record = _read_json(record_path)
                except (OSError, json.JSONDecodeError, ValueError) as exc:
                    message = f"{record_path}: unable to read run record: {exc}"
                    warnings.append(message)
                    run_warnings.append(message)
            else:
                message = f"{campaign_path}: run entry {index} has no record path"
                warnings.append(message)
                run_warnings.append(message)
            runs.append(RunRecord(
                campaign_dir=campaign_dir.resolve(), campaign=campaign, row=row,
                record=record, record_path=record_path, warnings=run_warnings,
            ))

    # Older result trees store one experiment record in each run directory.
    for record_path in sorted(root.rglob("experiment.json")):
        resolved = record_path.resolve()
        if resolved in referenced:
            continue
        if any(resolved.is_relative_to(directory) for directory in campaign_dirs):
            continue
        try:
            record = _read_json(record_path)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            message = f"{record_path}: unable to read standalone run: {exc}"
            warnings.append(message)
            runs.append(RunRecord(
                campaign_dir=record_path.parent.resolve(), campaign={}, row={},
                record={}, record_path=resolved, warnings=[message], standalone=True,
            ))
            continue
        campaign_data = record.get("campaign")
        campaign = campaign_data if isinstance(campaign_data, dict) else {}
        runs.append(RunRecord(
            campaign_dir=record_path.parent.resolve(), campaign=campaign,
            row=record, record=record, record_path=resolved, standalone=True,
        ))

    if not campaign_paths and not runs:
        warnings.append(f"{root}: no campaign.json or experiment.json files found")
    return FolderData(root=root, runs=runs, warnings=warnings, campaigns=campaigns)


def _campaign_kind(campaign: dict[str, Any], folder: Path) -> str:
    mode = str(campaign.get("mode") or campaign.get("campaign_mode") or "").casefold()
    feedback_policy = campaign.get("feedback_policy") or campaign.get("feedback_guided")
    if mode.startswith("feedback_guided") or feedback_policy:
        return "feedback-guided"
    if mode in {"fixed_count", "until_stopped"}:
        return "random-mutation"
    if "random-mutation" in str(folder).casefold():
        return "random-mutation"
    return "unknown"


def _num(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _outcome(run: RunRecord) -> dict[str, Any]:
    mission = run.record.get("mission")
    if isinstance(mission, dict):
        outcome = mission.get("outcome")
        if isinstance(outcome, dict):
            return outcome
    outcome = run.record.get("outcome")
    return outcome if isinstance(outcome, dict) else {}


def _effective_drift(run: RunRecord) -> dict[str, Any]:
    record_drift = run.record.get("effective_drift")
    row_drift = run.row.get("effective_drift")
    merged: dict[str, Any] = {}
    if isinstance(row_drift, dict):
        merged.update(row_drift)
    if isinstance(record_drift, dict):
        merged.update({key: value for key, value in record_drift.items() if value is not None})
    return merged


def _maximum_deviation(run: RunRecord) -> float | None:
    outcome = _outcome(run)
    candidates: list[Any] = []
    record_feedback = run.record.get("feedback_guided")
    record_rank = record_feedback.get("rank") if isinstance(record_feedback, dict) else None
    rank = run.row.get("rank") or record_rank
    if isinstance(rank, dict) and "rank" in rank and isinstance(rank.get("rank"), dict):
        rank = rank["rank"]
    for container in (outcome.get("route_deviation_score"), run.row.get("route_deviation_score")):
        if isinstance(container, dict):
            candidates.append(container.get("maximum_deviation_m"))
    if isinstance(rank, dict):
        candidates.append(rank.get("maximum_route_deviation_m"))
    candidates.append(outcome.get("maximum_deviation_m"))
    for candidate in candidates:
        number = _num(candidate)
        if number is not None:
            return number
    return None


def _speed(run: RunRecord) -> float | None:
    return _num(_effective_drift(run).get("horizontal_speed_mps"))


def _has_ekf_failsafe(run: RunRecord) -> bool:
    outcome = _outcome(run)
    reasons = [
        run.row.get("termination_reason"), run.record.get("termination_reason"),
        outcome.get("termination_reason"), outcome.get("reason"),
    ]
    for reason in reasons:
        text = str(reason or "").casefold().replace("-", "_").replace(" ", "_")
        if "ekf" in text and ("fail" in text or "failsafe" in text):
            return True
    events = outcome.get("safety_events") or run.record.get("safety_events") or []
    if not isinstance(events, list):
        return False
    for event in events:
        if not isinstance(event, dict):
            continue
        category = str(event.get("category", "")).casefold().replace("-", "_")
        text = str(event.get("text", "")).casefold()
        if "ekf_failsafe" in category or "ekf_failure" in category or "ekf failsafe" in text:
            return True
    return False


def _outcome_category(run: RunRecord) -> str:
    outcome = _outcome(run)
    reason = " ".join(str(v or "") for v in (
        run.row.get("termination_reason"), run.record.get("termination_reason"),
        outcome.get("termination_reason"), outcome.get("reason"),
    )).casefold()
    terminal = str(run.row.get("termination_reason") or run.record.get("termination_reason") or outcome.get("termination_reason") or "").casefold()
    events = outcome.get("safety_events") or []
    event_categories = {
        str(event.get("category", "")).casefold()
        for event in events if isinstance(event, dict)
    } if isinstance(events, list) else set()
    all_text = reason + " " + " ".join(event_categories)
    if "crash" in all_text or "crash" in event_categories:
        return "crash"
    if "ekf" in all_text and ("fail" in all_text or "failsafe" in all_text):
        return "ekf_failure"
    if outcome.get("first_deviation") or outcome.get("reason") == "route_deviation":
        return "route_deviation"
    if "timeout" in terminal or "timed_out" in terminal:
        return "timeout"
    category = str(outcome.get("category") or "").casefold()
    if category in {"success", "succeeded"} or "landed_at_final_waypoint" in reason:
        return "success"
    if run.row.get("status") == "completed" and not outcome:
        return "success"
    return "unclassified"


def _campaign_id(run: RunRecord) -> str:
    return run.campaign_id if not run.standalone else str(
        run.record.get("campaign", {}).get("campaign_id")
        if isinstance(run.record.get("campaign"), dict) else "standalone"
    )


def _sweep_key(run: RunRecord) -> str | None:
    value = run.row.get("sweep_index", run.row.get("sweep_number"))
    return None if value is None else str(value)


def _eligible_best_runs(runs: Iterable[RunRecord]) -> list[RunRecord]:
    """Return finite-deviation runs without EKF failsafe evidence, ranked best first."""
    indexed: list[tuple[int, float, RunRecord]] = []
    for index, run in enumerate(runs):
        if _has_ekf_failsafe(run):
            continue
        deviation = _maximum_deviation(run)
        if deviation is not None:
            indexed.append((index, deviation, run))
    indexed.sort(key=lambda item: (-item[1], item[0]))
    return [run for _, _, run in indexed]


def _feedback_sweep_groups(runs: Iterable[RunRecord], folder: Path) -> tuple[dict[tuple[str, str], list[RunRecord]], list[RunRecord]]:
    """Group feedback-guided attempts by campaign and recorded mission sweep."""
    groups: dict[tuple[str, str], list[RunRecord]] = defaultdict(list)
    missing_sweep: list[RunRecord] = []
    for run in runs:
        if _campaign_kind(run.campaign, folder) != "feedback-guided":
            continue
        sweep = _sweep_key(run)
        if sweep is None:
            missing_sweep.append(run)
            continue
        groups[(_campaign_id(run), sweep)].append(run)
    return dict(groups), missing_sweep


def _select_feedback_winners(runs: Iterable[RunRecord], folder: Path) -> tuple[list[RunRecord], list[RunRecord]]:
    """Pick one highest-deviation eligible run from each feedback mission sweep."""
    groups, missing_sweep = _feedback_sweep_groups(runs, folder)
    winners: list[RunRecord] = []
    for attempts in groups.values():
        eligible = _eligible_best_runs(attempts)
        if eligible:
            winners.append(eligible[0])
    winners.sort(key=lambda run: -(_maximum_deviation(run) or 0.0))
    return winners, missing_sweep


def _select_random_top_n(runs: Iterable[RunRecord], folder: Path, top_n: int) -> list[RunRecord]:
    """Select top-N eligible random-mutation attempts in stable deviation order."""
    random_runs = [run for run in runs if _campaign_kind(run.campaign, folder) == "random-mutation"]
    return _eligible_best_runs(random_runs)[:top_n]


def _ranked_ekf_runs(runs: Iterable[RunRecord]) -> list[RunRecord]:
    indexed: list[tuple[int, float, RunRecord]] = []
    for index, run in enumerate(runs):
        if not _has_ekf_failsafe(run):
            continue
        deviation = _maximum_deviation(run)
        if deviation is not None:
            indexed.append((index, deviation, run))
    indexed.sort(key=lambda item: (-item[1], item[0]))
    return [run for _, _, run in indexed]


def _select_feedback_ekf_winners(runs: Iterable[RunRecord], folder: Path) -> list[RunRecord]:
    groups, _ = _feedback_sweep_groups(runs, folder)
    winners = [winner for attempts in groups.values() if (winner := next(iter(_ranked_ekf_runs(attempts)), None))]
    winners.sort(key=lambda run: -(_maximum_deviation(run) or 0.0))
    return winners


def _select_random_ekf_top_n(runs: Iterable[RunRecord], folder: Path, top_n: int) -> list[RunRecord]:
    random_runs = [run for run in runs if _campaign_kind(run.campaign, folder) == "random-mutation"]
    return _ranked_ekf_runs(random_runs)[:top_n]


def _speed_statistics(runs: Iterable[RunRecord]) -> dict[str, float | int | None]:
    speeds = [speed for run in runs if (speed := _speed(run)) is not None]
    if not speeds:
        return {"count": 0, "minimum": None, "maximum": None, "average": None}
    return {
        "count": len(speeds),
        "minimum": min(speeds),
        "maximum": max(speeds),
        "average": sum(speeds) / len(speeds),
    }


def _route_iae(run: RunRecord) -> float | None:
    outcome = _outcome(run)
    for score in (outcome.get("route_deviation_score"), run.row.get("route_deviation_score")):
        if isinstance(score, dict):
            value = _num(score.get("iae_m_s"))
            if value is not None:
                return value
    rank = run.row.get("rank")
    if isinstance(rank, dict):
        return _num(rank.get("route_iae_m_s"))
    feedback = run.record.get("feedback_guided")
    if isinstance(feedback, dict) and isinstance(feedback.get("rank"), dict):
        return _num(feedback["rank"].get("route_iae_m_s"))
    return None


def _mission_path(run: RunRecord) -> Path | None:
    candidates: list[Path] = []
    generation = run.row.get("mission_generation")
    if not isinstance(generation, dict):
        campaign_data = run.record.get("campaign")
        generation = campaign_data.get("mission_generation") if isinstance(campaign_data, dict) else None
    if isinstance(generation, dict) and isinstance(generation.get("path"), str):
        candidate = Path(generation["path"])
        candidates.append(candidate if candidate.is_absolute() else run.campaign_dir / candidate)
    mission = run.record.get("mission")
    if isinstance(mission, dict) and isinstance(mission.get("path"), str):
        candidates.append(Path(mission["path"]))
    for candidate in candidates:
        resolved = candidate.expanduser().resolve()
        if resolved.is_file():
            return resolved
    return None


def _distance_and_bearing(start: tuple[float, float], end: tuple[float, float]) -> tuple[float, float | None]:
    earth_radius_m = 6_371_000.0
    lat1, lon1 = map(math.radians, start)
    lat2, lon2 = map(math.radians, end)
    dlat, dlon = lat2 - lat1, lon2 - lon1
    haversine = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    distance = 2 * earth_radius_m * math.asin(min(1.0, math.sqrt(haversine)))
    if distance < 1e-6:
        return 0.0, None
    y = math.sin(dlon) * math.cos(lat2)
    x = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(dlon)
    bearing = (math.degrees(math.atan2(y, x)) + 360.0) % 360.0
    return distance, bearing


def _mission_legs(path: Path) -> list[dict[str, Any]]:
    nav_commands = {16, 17, 18, 19, 21, 22, 31, 82, 84, 85}
    global_frames = {0, 3, 5, 6, 10, 11}
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or not lines[0].strip().startswith("QGC WPL"):
        raise ValueError("not a QGroundControl WPL mission")
    raw_points: list[tuple[int, int, float, float, bool]] = []
    for line_number, line in enumerate(lines[1:], start=2):
        if not line.strip():
            continue
        columns = line.split("\t")
        if len(columns) < 11:
            raise ValueError(f"mission line {line_number} has fewer than 11 fields")
        sequence, current, frame, command = (int(columns[index]) for index in range(4))
        if command not in nav_commands or frame not in global_frames:
            continue
        latitude, longitude = float(columns[8]), float(columns[9])
        if not all(math.isfinite(value) for value in (latitude, longitude)):
            raise ValueError(f"mission line {line_number} has non-finite coordinates")
        if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
            raise ValueError(f"mission line {line_number} has invalid coordinates")
        raw_points.append((sequence, command, latitude, longitude, bool(current)))
    home = next(((lat, lon) for seq, _, lat, lon, current in raw_points if seq == 0 and current), None)
    points = [point for point in raw_points if not (len(raw_points) > 1 and point[0] == 0 and point[4])]
    points.sort(key=lambda point: point[0])
    if not points:
        raise ValueError("mission contains no coordinate-bearing navigation items")
    legs: list[dict[str, Any]] = []
    previous: tuple[float, float] | None = home
    previous_command: int | None = None
    for sequence, command, latitude, longitude, _ in points:
        current = (latitude, longitude)
        if previous is None:
            start = current
        elif previous_command == 22 and home is not None:
            start = home
        else:
            start = previous
        distance, bearing = _distance_and_bearing(start, current)
        legs.append({
            "sequence": sequence,
            "distance_m": distance,
            "bearing_deg": bearing,
        })
        previous, previous_command = current, command
    return legs


def _attack_signature(run: RunRecord) -> tuple[Any, ...] | None:
    drift = _effective_drift(run)
    mode = drift.get("velocity_mode")
    speed = _num(drift.get("horizontal_speed_mps"))
    bearing = _num(drift.get("bearing_deg"))
    delay = _num(drift.get("start_delay_s"))
    if mode is None or speed is None or bearing is None or delay is None:
        return None
    return (str(mode), speed, bearing, delay)


def _repeated_attack_configurations(runs: Iterable[RunRecord]) -> list[tuple[tuple[Any, ...], int]]:
    counts = Counter(signature for run in runs if (signature := _attack_signature(run)) is not None)
    return sorted(
        ((signature, count) for signature, count in counts.items() if count > 1),
        key=lambda item: (-item[1], item[0]),
    )


def _format_run_detail(run: RunRecord) -> list[str]:
    drift = _effective_drift(run)
    deviation = _maximum_deviation(run)
    iae = _route_iae(run)
    lines = [
        f"  {run.campaign_id} / {run.run_id} ({_outcome_category(run)})",
        f"    Maximum route deviation: {deviation:.3f} m" if deviation is not None else "    Maximum route deviation: N/A",
        f"    Route IAE: {iae:.3f} m·s" if iae is not None else "    Route IAE: N/A",
        f"    Drift speed: {_speed(run):.3f} m/s" if _speed(run) is not None else "    Drift speed: N/A",
        f"    Bearing: {_num(drift.get('bearing_deg')) if _num(drift.get('bearing_deg')) is not None else 'N/A'} deg",
        f"    Start delay: {_num(drift.get('start_delay_s')) if _num(drift.get('start_delay_s')) is not None else 'N/A'} s",
    ]
    reason = run.row.get("termination_reason") or run.record.get("termination_reason") or _outcome(run).get("termination_reason")
    lines.append(f"    Termination: {reason or 'N/A'}")
    mission_path = _mission_path(run)
    if mission_path is None:
        lines.append("    Mission geometry: unavailable")
        return lines
    try:
        legs = _mission_legs(mission_path)
    except (OSError, UnicodeError, ValueError) as exc:
        lines.append(f"    Mission geometry: unavailable ({exc})")
        return lines
    lines.append(f"    Mission geometry ({mission_path.name}):")
    for leg in legs:
        bearing = leg["bearing_deg"]
        bearing_text = "N/A" if bearing is None else f"{bearing:.1f} deg"
        lines.append(
            f"      waypoint {leg['sequence']}: {leg['distance_m']:.1f} m, bearing {bearing_text}"
        )
    return lines


def _campaign_type_runs(data: FolderData) -> dict[str, list[RunRecord]]:
    groups: dict[str, list[RunRecord]] = defaultdict(list)
    for run in data.runs:
        groups[_campaign_kind(run.campaign, data.root)].append(run)
    return dict(groups)


def _campaign_rows(campaign: dict[str, Any]) -> list[Any]:
    rows = campaign.get("runs", [])
    return rows if isinstance(rows, list) else []


def _folder_metrics(
    data: FolderData,
    top_n: int,
    deviation_thresholds_m: list[float] | None = None,
    *,
    exclude_ekf_failsafes: bool = False,
) -> dict[str, Any]:
    deviation_thresholds_m = deviation_thresholds_m or []
    by_type = _campaign_type_runs(data)
    type_reports: dict[str, dict[str, Any]] = {}
    for kind in ("feedback-guided", "random-mutation", "unknown"):
        runs = by_type.get(kind, [])
        if kind == "feedback-guided":
            winners, missing_sweep = _select_feedback_winners(runs, data.root)
            selected = winners
            listed = winners[:top_n]
            ekf_listed = _select_feedback_ekf_winners(runs, data.root)[:top_n]
        elif kind == "random-mutation":
            selected = _select_random_top_n(runs, data.root, top_n)
            listed = selected
            ekf_listed = _select_random_ekf_top_n(runs, data.root, top_n)
            missing_sweep = []
        else:
            selected, listed, missing_sweep = [], [], []
            ekf_listed = []
        counts = Counter(_outcome_category(run) for run in runs)
        type_reports[kind] = {
            "runs": runs,
            "counts": {name: counts.get(name, 0) for name in (
                "ekf_failure", "crash", "timeout", "route_deviation", "success", "unclassified",
            )},
            "selected": selected,
            "listed": listed,
            "ekf_listed": ekf_listed,
            "speed": _speed_statistics(selected),
            "repeats": _repeated_attack_configurations(runs),
            "missing_sweep": missing_sweep,
        }
    attempts = 0
    for item in data.campaigns:
        recorded = _num(item["data"].get("completed_attempts"))
        attempts += int(recorded) if recorded is not None and recorded >= 0 else len(_campaign_rows(item["data"]))
    return {
        "by_type": type_reports,
        "attempts": attempts + sum(1 for run in data.runs if run.standalone),
        "campaign_count": len(data.campaigns),
        "above_threshold_counts": {
            threshold: sum(
                1 for run in data.runs
                if (deviation := _maximum_deviation(run)) is not None
                and deviation > threshold
                and (not exclude_ekf_failsafes or not _has_ekf_failsafe(run))
            )
            for threshold in deviation_thresholds_m
        },
    }


def _fmt_metric(value: Any, suffix: str = "") -> str:
    return "N/A" if value is None else f"{value:.3f}{suffix}"


def _render_folder(
    data: FolderData,
    metrics: dict[str, Any],
    top_n: int,
    label: str,
    deviation_thresholds_m: list[float] | None = None,
    *,
    exclude_ekf_failsafes: bool = False,
) -> list[str]:
    deviation_thresholds_m = deviation_thresholds_m or []
    lines = [f"## {label}: {data.root}", f"Campaigns: {metrics['campaign_count']} | Recorded attempts: {metrics['attempts']}"]
    for threshold in deviation_thresholds_m:
        lines.append(
            f"Runs above {threshold:g} m maximum route deviation "
            f"({'excluding' if exclude_ekf_failsafes else 'including'} EKF-failsafe runs): "
            f"{metrics['above_threshold_counts'][threshold]}"
        )
    for item in data.campaigns:
        campaign = item["data"]
        kind = _campaign_kind(campaign, data.root)
        sweeps = campaign.get("completed_sweeps") if kind == "feedback-guided" else "N/A"
        lines.append(
            f"  Campaign {campaign.get('campaign_id', item['path'].parent.name)}: "
            f"mode={campaign.get('mode', 'unknown')}, status={campaign.get('status', 'unknown')}, "
            f"attempts={campaign.get('completed_attempts', len(_campaign_rows(campaign)))}, sweeps={sweeps}"
        )
    for kind, report in metrics["by_type"].items():
        if not report["runs"]:
            continue
        lines.append(f"\n### {kind} ({len(report['runs'])} runs)")
        counts = report["counts"]
        lines.append("Outcomes: " + ", ".join(f"{name}={count}" for name, count in counts.items()))
        speed = report["speed"]
        speed_range = "N/A" if speed["minimum"] is None else f"{speed['minimum']:.3f}–{speed['maximum']:.3f}"
        lines.append(
            f"Best-run speeds (n={speed['count']}): range {speed_range} m/s; "
            f"average {_fmt_metric(speed['average'], ' m/s')}"
        )
        if kind == "feedback-guided":
            lines.append(f"Mission sweep winners: {len(report['selected'])}; top results shown: {min(top_n, len(report['listed']))}")
        elif kind == "random-mutation":
            lines.append(f"Top-N candidates used for speed statistics: {len(report['selected'])}")
        if report["missing_sweep"]:
            lines.append(f"Runs omitted from sweep ranking due to missing sweep metadata: {len(report['missing_sweep'])}")
        if report["listed"]:
            lines.append("Top results by route deviation without EKF failsafe:")
            for run in report["listed"]:
                lines.extend(_format_run_detail(run))
        else:
            lines.append("Top results by route deviation without EKF failsafe: none available")
        if report["ekf_listed"]:
            lines.append("Top results by route deviation with EKF failsafe:")
            for run in report["ekf_listed"]:
                lines.extend(_format_run_detail(run))
        else:
            lines.append("Top results by route deviation with EKF failsafe: none available")
        repeats = report["repeats"][:top_n]
        if repeats:
            lines.append("Repeated attack configurations (mode, speed m/s, bearing deg, delay s):")
            for signature, count in repeats:
                lines.append(f"  {signature}: {count} runs")
    if data.warnings:
        lines.append("\nWarnings:")
        lines.extend(f"  - {warning}" for warning in data.warnings)
    return lines


def _render_comparison(first: FolderData, first_metrics: dict[str, Any], second: FolderData, second_metrics: dict[str, Any]) -> list[str]:
    lines = ["## Folder comparison"]
    kinds = ("feedback-guided", "random-mutation", "unknown")
    for kind in kinds:
        a = first_metrics["by_type"][kind]
        b = second_metrics["by_type"][kind]
        if not a["runs"] and not b["runs"]:
            continue
        lines.append(f"### {kind}")
        lines.append(f"Runs: {len(a['runs'])} vs {len(b['runs'])}")
        for outcome in a["counts"]:
            lines.append(f"{outcome}: {a['counts'][outcome]} vs {b['counts'][outcome]}")
        avg_a, avg_b = a["speed"]["average"], b["speed"]["average"]
        difference = None if avg_a is None or avg_b is None else avg_b - avg_a
        lines.append(
            f"Average best-run speed: {_fmt_metric(avg_a, ' m/s')} vs {_fmt_metric(avg_b, ' m/s')} "
            f"(second minus first: {_fmt_metric(difference, ' m/s')})"
        )
    return lines


def build_report(
    folders: Iterable[Path],
    top_n: int = 10,
    deviation_threshold_m: float | Iterable[float] | None = None,
    *,
    exclude_ekf_failsafes: bool = False,
) -> str:
    """Build a complete text report for one folder or a pair of folders."""
    folder_list = list(folders)
    if len(folder_list) not in (1, 2):
        raise ValueError("supply exactly one or two run folders")
    if top_n <= 0:
        raise ValueError("top N must be a positive integer")
    if deviation_threshold_m is None:
        thresholds: list[float] = []
    elif isinstance(deviation_threshold_m, (int, float)):
        thresholds = [float(deviation_threshold_m)]
    else:
        thresholds = list(deviation_threshold_m)
    if any(not math.isfinite(threshold) or threshold < 0 for threshold in thresholds):
        raise ValueError("deviation thresholds must be finite, non-negative numbers")
    thresholds = list(dict.fromkeys(thresholds))
    data = [_load_folder(folder) for folder in folder_list]
    metrics = [
        _folder_metrics(
            item, top_n, thresholds,
            exclude_ekf_failsafes=exclude_ekf_failsafes,
        )
        for item in data
    ]
    lines = ["GPSFuzzer Results Summary", f"Top N: {top_n}"]
    if thresholds:
        rendered_thresholds = ", ".join(f"{threshold:g}" for threshold in thresholds)
        ekf_scope = "excluding" if exclude_ekf_failsafes else "including"
        lines.append(
            f"Maximum-deviation thresholds: {rendered_thresholds} m "
            f"(strictly above; {ekf_scope} EKF-failsafe runs)"
        )
    lines.append("")
    for index, (item, item_metrics) in enumerate(zip(data, metrics), start=1):
        lines.extend(_render_folder(
            item, item_metrics, top_n, f"Folder {index}", thresholds,
            exclude_ekf_failsafes=exclude_ekf_failsafes,
        ))
        lines.append("")
    if len(data) == 2:
        lines.extend(_render_comparison(data[0], metrics[0], data[1], metrics[1]))
    return "\n".join(lines).rstrip() + "\n"


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Summarize one GPSFuzzer run folder or compare two folders.",
    )
    parser.add_argument(
        "folders", nargs="+", type=Path, metavar="RUN_FOLDER",
        help="one folder for a standalone summary, or two folders for comparison",
    )
    parser.add_argument("--output", required=True, type=Path, help="report output file")
    parser.add_argument("--top", type=int, default=10, metavar="N", help="number of best results to list (default: 10)")
    parser.add_argument(
        "--deviation-threshold-m", type=float, action="append", default=None, metavar="METRES",
        help="also count runs whose maximum route deviation is strictly above this threshold (EKF failsafes included)",
    )
    parser.add_argument(
        "--exclude-ekf-failsafes", action="store_true",
        help="exclude EKF-failsafe runs from --deviation-threshold-m counts",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _argument_parser()
    args = parser.parse_args(argv)
    if len(args.folders) not in (1, 2):
        parser.error("supply exactly one or two run folders")
    if args.top <= 0:
        parser.error("--top must be a positive integer")
    thresholds = args.deviation_threshold_m or []
    if any(not math.isfinite(threshold) or threshold < 0 for threshold in thresholds):
        parser.error("each --deviation-threshold-m value must be finite, non-negative")
    thresholds = list(dict.fromkeys(thresholds))
    folders = [folder.expanduser().resolve() for folder in args.folders]
    for folder in folders:
        if not folder.is_dir():
            parser.error(f"run folder does not exist or is not a directory: {folder}")
    output = args.output.expanduser().resolve()
    source_paths = {
        path.resolve()
        for folder in folders
        for pattern in ("campaign.json", "experiment.json")
        for path in folder.rglob(pattern)
    }
    if output in source_paths:
        parser.error("output path must not replace a campaign.json or experiment.json input")
    try:
        report = build_report(
            folders, args.top, thresholds,
            exclude_ekf_failsafes=args.exclude_ekf_failsafes,
        )
        output.parent.mkdir(parents=True, exist_ok=True)
        temporary_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=output.parent,
                prefix=f".{output.name}.", suffix=".tmp", delete=False,
            ) as temporary:
                temporary.write(report)
                temporary_path = Path(temporary.name)
            temporary_path.replace(output)
        finally:
            if temporary_path is not None and temporary_path.exists():
                temporary_path.unlink()
    except (OSError, ValueError) as exc:
        parser.error(f"could not write report: {exc}")
    print(f"Report written to: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

