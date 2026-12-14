# Spec Delta

## Purpose

Campaign results reporting summarizes saved GPS fuzzing outcomes in a way that preserves attack findings while still recording how each run terminated. This capability helps researchers compare the effects found by different fuzzing strategies.

## ADDED Requirements

### Requirement: Prioritize route deviation over timeout in outcome categories
The report SHALL assign one outcome category using this precedence: crash, EKF failure, route deviation, timeout, success, then unclassified.

#### Scenario: Crash and route deviation are both recorded
- **WHEN** a run has route-deviation evidence and a crash outcome
- **THEN** the report counts it only as a crash

#### Scenario: EKF failure and route deviation are both recorded
- **WHEN** a run has route-deviation evidence and an EKF failure outcome
- **THEN** the report counts it only as an EKF failure

#### Scenario: Route deviation followed by timeout
- **WHEN** a run has route-deviation evidence and later terminates with a timeout, with no crash or EKF failure
- **THEN** the report counts it only as a route deviation

#### Scenario: Timeout without route deviation
- **WHEN** a run terminates with a timeout and has no route-deviation, crash, or EKF-failure evidence
- **THEN** the report counts it only as a timeout

### Requirement: Preserve the terminal reason in the report
The report SHALL show the recorded terminal reason separately from the exclusive outcome category.

#### Scenario: A route-deviation run ends in timeout
- **WHEN** a run is categorized as route deviation and its terminal reason is `landing_timeout`
- **THEN** the report shows route deviation as its category and `landing_timeout` as its terminal reason
