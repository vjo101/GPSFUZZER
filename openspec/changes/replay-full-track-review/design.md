# Design

## Context

See proposal.md for motivation. GPSFuzzer currently enables the GPS, simulator, and AHRS/EKF map overlays with MAVProxy startup commands. The installed MAVProxy map module creates each vehicle trail with `SlipTrail()`; its default retains 60 points sampled at 0.2 second intervals and drops older points. The map settings exposed by this installed module do not include `tracklength`, so `map set tracklength ...` is not a supported way to configure trail retention.

## Goals / Non-Goals

**Goals:** Ensure GPS, simulator, and AHRS/EKF trails retain the full replay history during replay review, regardless of replay duration.

**Non-Goals:** Persist trail data after the MAVProxy map process closes; change trail behavior for normal experiments.

## Decisions

- Load a GPSFuzzer-managed MAVProxy module with MAVProxy's `--load-module` option only during replay review. `sim_vehicle.py` preserves an inherited `PYTHONPATH`, so the runner exposes the module directory to that process without modifying the installed MAVProxy package or ArduPilot checkout.
- Load the module before MAVProxy's map module, then adjust the `SlipTrail` constructor default used by GPS, simulator, and AHRS/EKF vehicle icons so it uses an unbounded point cap. Give each default trail its own point list; the installed MAVProxy version uses a shared mutable list as the constructor default. Do not use `count=0`: its trimming loop removes every point when the list length exceeds zero.
- Keep the extension narrow and version-checked against the installed MAVProxy map implementation. If MAVProxy changes `SlipTrail`'s constructor, fail visibly during module loading instead of silently reverting to truncated trails.
- Keep the map process alive after replay completion as already designed, so the complete in-memory trail remains visible for review.
- Before implementation, establish how GPSFuzzer will deliver the MAVProxy-side behavior. The current map module has no trail-length setting. Prefer a small maintained MAVProxy extension or an upstreamable map setting over editing the active virtual environment's installed package directly. A finite high point count is an acceptable fallback only if it is derived from a documented maximum replay duration and sampling interval.

## Risks / Trade-offs

- [Unbounded trail points consume memory in proportion to replay duration and map update rate] → Restrict the behavior to opt-in replay review and monitor memory during a long replay.
- [The extension wraps an internal MAVProxy trail constructor because the map exposes no trail-retention setting] → Load it only for replay review, verify it against the installed version, and cover constructor behavior with an integration test; do not rely on `map set tracklength`.
- [A finite fallback may truncate unusually long replays] → Derive the cap from a documented maximum duration and ensure tests cover the boundary.

## Migration Plan

No data migration is required. Replay review remains opt-in. Normal experiments continue using MAVProxy's default trail retention.
