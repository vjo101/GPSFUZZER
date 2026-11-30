# Tasks

## 1. Campaign and Run Record Loading

- [ ] 1.1 Add campaign discovery and run-record loading for feedback-guided and random-mutation layouts, including campaign-summary fallback fields and malformed-record warnings; verify with fixtures for both formats and interrupted campaigns.
- [ ] 1.2 Implement mutually exclusive outcome classification from terminal reason and mission evidence, with terminal crash/EKF/timeout taking precedence over route deviation; verify that deviation followed by EKF failure counts only as EKF failure and that each other category is exclusive.

## 2. Deviation and Mission Reporting

- [ ] 2.1 Implement maximum-deviation and route-IAE extraction, top-N ranking, threshold selection, and exact attack-configuration grouping; verify ranking order, inclusive threshold behavior, and repeated signatures with fixtures.
- [ ] 2.2 Parse saved QGC WPL routes and derive incoming-leg bearings and distances, including zero-length legs and unavailable mission files; verify against a known fixture route and edge cases.

## 3. Command-Line Report

- [ ] 3.1 Implement the `python -m gpsfuzzer.reporting` text report with separate campaign-type summaries, attempt/sweep counts, outcome totals, top-N and threshold lists, attack repeats, and run input details; verify default and custom command-line options and report contents.
- [ ] 3.2 Document the report command and metric definitions, including exclusive terminal-outcome counting and the attack-configuration signature; verify the documented example runs against a small fixture result tree.
- [ ] 3.3 Run the report against the repository's existing feedback-guided and random-mutation results and verify it completes, reports campaign counts separately, and emits no unhandled-record errors.
