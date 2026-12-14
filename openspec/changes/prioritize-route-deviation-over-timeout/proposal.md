# Proposal

## Why

The results report currently classifies a run that deviated and later timed out as a timeout, which hides the route-deviation finding in its exclusive outcome counts. The report should preserve the more informative attack effect as the primary category while retaining the terminal timeout reason.

## What Changes

- Change the reporting outcome classification order to crash, EKF failure, route deviation, timeout, then success or unclassified.
- Keep the recorded terminal reason visible, so a route-deviation category can still show that the run ended with a timeout.
- Add regression coverage for route deviation followed by timeout and timeout without route deviation.

## Capabilities

### New Capabilities
- `campaign-results-reporting`: Report exclusive run outcomes with route deviation prioritized over timeout while retaining terminal reasons.

### Modified Capabilities
None.

## Impact

- Changes the outcome-category logic and regression tests in `scripts/summarize_fuzz_results.py`.
- Updates the results-reporting documentation to explain the category precedence.
- Does not change campaign execution, saved experiment records, or feedback-guided ranking.
