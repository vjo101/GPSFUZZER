# Design

## Context

Campaign summaries already reference per-attempt `experiment.json` records. Feedback-guided records add a ranking category and route score, while random-mutation records rely on the experiment outcome and termination reason. The outcome's `safety_events` and `first_deviation` can show multiple events for one run, so the reporting classification must use terminal evidence instead of the feedback ranking alone. Generated missions are stored as QGC WPL files alongside each campaign.

## Goals / Non-Goals

**Goals:**
- Read both existing campaign formats without rewriting saved data.
- Produce comparable, separate summaries and explain high-deviation attempts with their exact attack and route parameters.
- Tolerate interrupted campaigns and report incomplete or unreadable records clearly.

**Non-Goals:**
- Reclassify or modify stored campaign results.
- Recompute vehicle behavior from raw telemetry or DataFlash logs.
- Compare statistical significance between campaign types.

## Decisions

### Use a package CLI over a standalone script

Implement the command as `gpsfuzzer.reporting` and invoke it with `python -m gpsfuzzer.reporting`. This keeps parsing and geometry code inside the existing package and avoids adding dependencies or a second packaging setup. Use `--results results`, `--top N` (default 10), and optional `--min-deviation-m M` flags.

Alternative considered: a one-off script under a new `scripts/` directory. A package module better reuses project mission parsing and is straightforward to run from the repository root.

### Treat the campaign summary as the index and experiment records as detail

Discover campaign directories in `results/feedback-guided` and `results/random-mutation-runs`, read each `campaign.json`, and resolve each run's `record` relative to that campaign. Use the campaign row as a fallback for fields it already contains if a detailed record is missing; warn about missing detail and mark unavailable values as such. Keep per-campaign status, completed attempts, completed sweeps where present, and malformed-record warnings visible.

Alternative considered: recursively scanning every experiment file. Following campaign references avoids counting orphan records or double-counting attempts.

### Assign one category from the terminal outcome

Classify from `termination_reason`, mission outcome, and safety events, not `rank.category`, because route deviation outranks later events in feedback search ranking. When a run has a terminal crash, EKF failure, or timeout, count it only in that terminal category. Otherwise count route deviation when deviation evidence exists, success when recorded, and any remaining run as unclassified. Preserve the terminal reason in the per-run listing.

This implements the agreed behavior for deviation followed by EKF failure: that attempt contributes to the EKF count only. The route-deviation rankings remain independent of the mutually exclusive category counts and may include any run with a valid deviation score.

### Rank and threshold on maximum route distance; show IAE alongside

Use the maximum horizontal deviation from the active route in metres for top-N ordering and threshold matching. Read the canonical route score first, then fall back to the experiment outcome's available maximum deviation fields and finally to campaign summary fields. Include route IAE and duration-normalized IAE when available so users can distinguish a brief excursion from sustained deviation.

Alternative considered: rank by IAE. Maximum distance directly matches the requested threshold in metres; IAE remains a useful supplementary measure of duration and severity.

### Derive mission legs from the saved WPL artifact

Resolve the mission path recorded by the campaign or experiment, parse coordinate-bearing navigation items in sequence, and compute each incoming leg's great-circle distance and initial bearing from the previous navigation coordinate (starting at home when available). A zero-distance leg has distance zero and no meaningful bearing, shown as `N/A`. If the WPL file is missing or invalid, retain the run and identify its geometry as unavailable.

### Count exact recorded attack configurations

Group runs separately by fuzzing type using the recorded effective drift mode, speed, bearing, and start delay. Preserve the numeric values as recorded rather than rounding before grouping; this avoids merging distinct tested inputs. Report unique signature count and repeated signatures with occurrence counts. Mission route differences remain visible in individual run listings and are not part of the attack signature.

## Risks / Trade-offs

- [Older or partial result folders may not contain every field] → Use field fallbacks, keep runs in aggregate counts when campaign evidence is sufficient, and report missing details instead of aborting.
- [Text output can become long when many runs exceed a threshold] → Keep the threshold list separate from top-N and allow the user to choose a threshold and top-N size.
- [Distinct float values may make exact attack repeats uncommon in random campaigns] → Report the exact-signature definition so the count is interpretable and reproducible.
