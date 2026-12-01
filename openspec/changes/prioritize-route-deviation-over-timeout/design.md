# Design

## Context

The report's `_outcome_category` currently checks crash, EKF failure, then terminal timeout before checking route-deviation evidence. The experiment records retain both `first_deviation`/`reason` and `termination_reason`, so the report can present the route deviation as the category without losing the timeout that ended the run. See proposal.md for the motivation and the spec delta for the category contract.

## Goals / Non-Goals

**Goals:**
- Align the report's exclusive outcome count with the agreed precedence.
- Keep the ending reason available in existing run details.
- Leave candidate selection and EKF-based best-run lists unchanged.

**Non-Goals:**
- Change how SITL runs are terminated or how mission timeouts are detected.
- Rewrite experiment records or alter feedback-guided search rankings.

## Decisions

### Move the route-deviation check before timeout classification

Keep crash and EKF-failure checks first. Then classify a recorded first deviation or `reason == "route_deviation"` as route deviation; only if neither is present classify a terminal timeout. Preserve the existing success and unclassified fallbacks. Continue rendering the stored terminal reason separately from the category.

Alternative considered: leave timeout first and report only the terminal cause. That would hide an already observed route-deviation finding in the report's exclusive category totals, contrary to the agreed interpretation.

### Limit changes to outcome categorization

Keep the best-run candidate selection, per-sweep selection, EKF exclusion, and top-result ordering unchanged. The change affects only the mutually exclusive category count and any displayed per-run category derived from `_outcome_category`.

## Risks / Trade-offs

- [A route-deviation timeout will no longer increment the timeout category] → Preserve `termination_reason` in the report so users can still identify that it ended with `landing_timeout`.
- [Existing expected category counts will change] → Add regression fixtures for both deviation-plus-timeout and timeout-without-deviation and document the precedence.
