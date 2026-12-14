# Proposal

## Why

Researchers need a repeatable report of saved fuzzing runs without manually opening each campaign record. The report should make it easy to summarize one run folder or compare two, and quantify the speeds associated with the strongest eligible route deviations.

## What Changes

- Add a standalone command-line reporting script under `scripts/` that accepts one run folder or two run folders to compare and writes the report to a user-selected output file.
- Detect feedback-guided campaigns from their main `campaign.json` metadata and group their attempts by mission sweep.
- Define eligible best runs as runs with no EKF failsafe evidence, ranked by maximum route deviation; report the range and average of their effective drift speeds.
- For feedback-guided campaigns, select the best eligible run in each mission sweep for speed statistics, and select the top N from those sweep winners for the detailed best-results list.
- For random-mutation campaigns, select the top N eligible runs for both speed statistics and the detailed best-results list.
- Add an optional maximum-deviation threshold that reports the per-folder count of runs above the threshold, including EKF-failsafe runs.
- Retain useful campaign outcome summaries and high-deviation run details, including route IAE and available attack and mission information.

## Capabilities

### New Capabilities
- `campaign-results-reporting`: Summarize and compare saved fuzzing runs, including best eligible route-deviation results and their speeds.

### Modified Capabilities
None

## Impact

- Adds a Python command-line script under the GPSFuzzer repository's `scripts/` directory.
- Reads `campaign.json`, referenced `experiment.json` records, and available generated mission files; writes only the requested report file.
- No ArduPilot changes or new dependencies are expected.
