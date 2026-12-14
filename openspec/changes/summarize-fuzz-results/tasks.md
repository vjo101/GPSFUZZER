# Tasks

## 1. Campaign and Run Loading

- [x] 1.1 Add campaign discovery for one or two input folders and load each campaign's referenced run records; verify fixtures cover both campaign layouts, interrupted campaigns, and malformed or missing records.
- [x] 1.2 Detect feedback-guided mode and group its runs by recorded mission sweep from `campaign.json`; verify feedback, random-mutation, and unknown-mode fixtures.
- [x] 1.3 Implement terminal outcome classification and EKF failsafe eligibility checks; verify each run has one outcome category and every EKF-failsafe run is excluded from best-run candidates.

## 2. Best-Run Selection and Reporting Metrics

- [x] 2.1 Extract finite maximum route deviation and effective drift speed, with campaign-row fallbacks; verify unavailable fields are reported and do not become zero values.
- [x] 2.2 Select the highest-deviation eligible run in each feedback-guided sweep and calculate speed range and arithmetic mean across all sweep winners; verify multiple attempts per bearing and multiple sweeps.
- [x] 2.3 Select top N eligible random-mutation runs and calculate speed range and arithmetic mean from those results; verify descending order, N limits, ties, and empty candidate sets.
- [x] 2.4 Preserve outcome totals, route IAE, attack details, mission geometry, and repeated attack-configuration summaries; verify missing mission artifacts do not omit runs from the report.

## 3. Script, Output, and Documentation

- [x] 3.1 Implement `scripts/summarize_fuzz_results.py` with one-folder summary, two-folder comparison, required output path, and positive `--top N`; verify valid and invalid command-line invocations.
- [x] 3.2 Write the report file with independent folder summaries, comparison, speed statistics, top-result details, and warnings; verify report content and output-write error handling using fixture result trees.
- [x] 3.3 Document the command, folder layout, selection rules, EKF exclusion, speed statistics, and a working example; verify documented options match the script help output.
- [x] 3.4 Run the script against available feedback-guided and random-mutation results and verify it completes, separates folders, and writes the requested output file.
- [x] 3.5 Add optional `--deviation-threshold-m` counting across all discovered runs, including EKF-failsafe runs, and document the per-folder count; verify strict threshold boundaries, unavailable deviations, invalid values, and one- and two-folder reports.
