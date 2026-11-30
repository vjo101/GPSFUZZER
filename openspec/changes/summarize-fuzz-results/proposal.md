# Proposal

## Why

The results directory contains many campaign and per-run records, so comparing feedback-guided and random-mutation campaigns currently requires manual inspection. A command-line report will summarize their outcomes, surface the largest route deviations and threshold exceedances, and show the attack and mission geometry behind those runs.

## What Changes

- Add a command-line results reporting tool that reads campaigns under `results/feedback-guided` and `results/random-mutation-runs`.
- Report separate, mutually exclusive counts for EKF failures, crashes, timeouts, route deviations, successes, and unclassified runs, plus attempts and feedback sweeps.
- Give terminal crash, EKF failure, or timeout outcomes precedence over an earlier route deviation when assigning one category to a run.
- Support user-selected top-N route deviations and a user-selected minimum maximum-deviation threshold; include route IAE in run summaries.
- For listed high-deviation runs, report effective drift speed and bearing, start delay, mission identifier, and each mission leg's bearing and distance.
- Summarize unique and repeated attack configurations using the effective drift parameters, separately for each campaign type.

## Capabilities

### New Capabilities
- `campaign-results-reporting`: Summarize and compare fuzzing campaign outcomes and inspect the inputs associated with high-deviation runs.

### Modified Capabilities
None.

## Impact

- Adds a Python command-line reporting tool under the GPSFuzzer repository.
- Reads existing `campaign.json`, referenced `experiment.json`, and generated QGC WPL mission files; it does not modify campaign artifacts.
- No ArduPilot changes or new dependencies are expected.
