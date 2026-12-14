# Tasks

## 1. Outcome Classification

- [x] 1.1 Reorder report classification so crash and EKF failure precede route deviation, which precedes timeout; add regression tests for deviation-plus-timeout, timeout-only, and deviation-plus-EKF cases, verifying the exclusive category and preserved terminal reason.

## 2. Documentation and Existing Results

- [x] 2.1 Update results-reporting documentation with the category precedence and distinction between outcome category and terminal reason; verify its description matches the script behavior.
- [x] 2.2 Run the report against the existing random-mutation results and verify route-deviation-plus-timeout runs are categorized as route deviations while `landing_timeout` remains visible as the terminal reason.
