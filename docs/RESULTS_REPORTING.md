# Results reporting

Run the reporting script from the GPSFuzzer repository root. Supply one folder
for a standalone summary or two folders for a comparison. Each folder may
contain campaign directories with `campaign.json` indexes or legacy standalone
`experiment.json` run records. The report is saved to the required `--output`
path.

```sh
./.venv/bin/python scripts/summarize_fuzz_results.py \
  results/random-mutation-runs \
  --output results/random-mutation-summary.txt \
  --top 20
```

Compare feedback-guided and random-mutation folders with:

```sh
./.venv/bin/python scripts/summarize_fuzz_results.py \
  results/feedback-guided results/random-mutation-runs \
  --output results/campaign-comparison.txt \
  --top 10 --deviation-threshold-m 50 --deviation-threshold-m 100
```

The command accepts exactly one or two existing run folders. `--output` is
required. `--top N` controls the number of results in each best-results list and defaults to
10; N must be a positive integer. `--deviation-threshold-m METRES` is
repeatable; each value must be finite and non-negative. By default, threshold
counts include EKF-failsafe runs. Add `--exclude-ekf-failsafes` to count only
runs without an EKF failsafe. This option affects threshold counts only;
outcome counts and best-run lists are unchanged. The report contains campaign status and
attempt counts, mutually exclusive outcome counts, speed statistics, best-run
details, repeated attack configurations, and warnings for missing or malformed
records. A one-folder report has no comparison section. With two folders, the
report keeps their summaries separate and includes comparison metrics.

## Best-run selection and speed statistics

For each supplied `--deviation-threshold-m METRES` value, each folder summary
counts all discovered runs whose finite maximum route deviation is strictly
greater than that threshold. Counts include EKF-failsafe runs by default; with
`--exclude-ekf-failsafes`, they include only runs without an EKF failsafe. Counts
are independent of the top-N lists. In a two-folder report, each folder gets its
own count for every threshold. Runs whose deviation equals a threshold, or
whose maximum deviation is unavailable, are not counted. Without the option,
the report omits these counts.

The report has two separately ranked lists: the top N runs without an EKF
failsafe and the top N runs with an EKF failsafe. Both lists rank by maximum
route deviation. The no-EKF list is the candidate population for speed
statistics; EKF-failsafe runs never contribute to the speed range or average.
Runs without a finite maximum deviation remain in outcome counts but do not
enter either best-results list.

The script reads the campaign's `mode` from `campaign.json`. For
feedback-guided modes, including `feedback_guided_until_stopped`, it groups
runs by `sweep_index` (or `sweep_number`), then chooses the highest-deviation
run in each mission sweep separately for the no-EKF and EKF lists. Minimum,
maximum, and arithmetic mean speed are calculated over all no-EKF sweep
winners; `--top N` limits each detailed list to its N highest-deviation sweep
winners.

For random-mutation campaigns, it selects the top N runs in each EKF category
directly. The speed range and arithmetic mean use the top N no-EKF runs. Speed is
read from `effective_drift.horizontal_speed_mps`; missing or non-finite values
are excluded from the speed calculation and reported as unavailable if no
selected speed remains. The detailed list includes route IAE, effective speed,
bearing, start delay, and mission-leg distances and bearings where available.

Campaign outcome counts use this exclusive precedence: crash, EKF failure,
route deviation, timeout, success, then unclassified. A run that deviates and
later triggers an EKF failsafe contributes only to the EKF-failure count; a run
that deviates and later times out contributes only to the route-deviation
count. Per-run details still show the terminal reason, such as
`landing_timeout`. This outcome classification is separate from the lists:
EKF failsafe runs appear in their own list and remain excluded from speed
statistics.
