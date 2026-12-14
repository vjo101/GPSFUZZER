# Design

## Context

Campaign summaries reference per-attempt `experiment.json` records. Feedback-guided campaigns identify their mode in `campaign.json` and attach `sweep_index`/`sweep_number`, effective drift settings, and route-deviation rank to each run. Run folders may contain one or more campaigns, and reports must remain useful when some records are absent or malformed.

## Goals / Non-Goals

**Goals:**
- Provide a standalone script for reporting on one run folder or comparing two folders.
- Write a durable, user-selected report file.
- Select and summarize the strongest route-deviation runs that did not trigger an EKF failsafe.
- Preserve outcome counts and useful attack and mission details from the existing report plan.

**Non-Goals:**
- Recompute vehicle behavior from raw telemetry or DataFlash logs.
- Change saved campaign data or compare statistical significance.
- Modify ArduPilot or add runtime dependencies.

## Decisions

### Use a standalone script under `scripts/`

Implement `scripts/summarize_fuzz_results.py` with positional run-folder arguments (one or two), a required `--output` path, a positive `--top N` option, and an optional finite non-negative `--deviation-threshold-m` option. One folder produces a standalone report; two folders produce separate summaries and a comparison. A standalone script makes the requested location clear and can be run from the repository root without adding a package entry point.

Alternative considered: `python -m gpsfuzzer.reporting`. The user requested a separate scripts folder, so the package CLI is not used.

### Follow campaign references within each input folder

Discover campaigns and their run records within each supplied folder, treating each `campaign.json` as the source of campaign mode and attempt list. Resolve record paths relative to the campaign directory. Do not recursively count unreferenced experiment records. Retain campaign-level summary fields when a detailed record is unavailable and record warnings in the output.

### Classify outcomes independently from best-run selection

Keep mutually exclusive outcome counts based on terminal outcome evidence, with terminal crash, EKF failure, and timeout taking precedence over route deviation. Best-run selection has a separate eligibility rule: exclude any run with EKF failsafe evidence in its terminal reason or safety-event evidence, then rank the remainder by finite maximum route deviation in descending order. Preserve stable campaign order for ties.

### Aggregate speed using mode-specific candidate sets

Read feedback-guided mode from the campaign's `mode` in `campaign.json`. For each feedback-guided mission sweep, select the eligible run with the greatest maximum route deviation. Calculate that campaign's minimum, maximum, and arithmetic mean speed across all sweep winners; build its top-N list by sorting those same winners by deviation. For random-mutation campaigns, calculate speed statistics from the top N eligible runs and list those runs. Extract speed from the effective drift fields, preferring the canonical run record and using campaign-row values when needed. Mark statistics unavailable when no selected finite speed exists.

Alternative considered: select feedback results directly from all attempts. The campaign searches multiple speeds across eight bearing targets on the same generated mission, so one best result per sweep makes each mission iteration contribute one speed observation.

### Write a text report to the requested path

Render folder summaries, comparisons, outcome counts, speed statistics, best-result details, and input warnings into a text report at `--output`. Keep detailed lists bounded by `--top N`; report folders and campaigns separately instead of merging their counts. If a write fails, return a clear error and do not claim the report was generated.

### Retain useful route and attack context

For listed runs, include maximum route deviation, route IAE when available, effective speed, bearing, start delay, and mission-leg geometry when the saved QGC WPL file can be read. Preserve existing exact attack-configuration repeat summaries where their input fields are available.

### Count threshold exceedances independently

When `--deviation-threshold-m` is supplied, count every discovered run in each input folder whose finite maximum route deviation is strictly greater than the threshold. Include EKF-failsafe runs, and do not limit the count to top-N lists or known campaign types. A two-folder comparison shows one count per folder. Runs without a finite maximum deviation do not contribute; without the option, omit the threshold-count line.

## Risks / Trade-offs

- [Older records may encode EKF evidence or maximum deviation differently] → Support known field fallbacks, identify missing data, and do not silently treat unavailable deviation as zero.
- [A campaign may not have usable mode or sweep metadata] → Report it as unknown, keep it in basic outcome summaries, and do not apply feedback sweep selection without evidence.
- [Feedback speed statistics use all sweep winners while the detailed list is limited by N] → Label the candidate population clearly in the report so the two outputs are interpretable.
- [A text report may be overwritten at a user-selected path] → Require an explicit `--output` argument and include the completed output path in the command result.
- [Threshold counts could be confused with the EKF-excluded best-run lists] → Label the count as including EKF-failsafe runs and report it independently from the ranked lists.
