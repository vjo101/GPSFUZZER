# Spec Delta

## Purpose

Campaign results reporting lets researchers summarize and compare random-mutation and feedback-guided GPS fuzzing campaigns from saved results. It also makes high-deviation runs and their GPS attack settings and mission geometry easy to inspect.

## ADDED Requirements

### Requirement: Summarize both campaign types
The reporting tool SHALL scan feedback-guided and random-mutation campaign directories under a selected results root and report their metrics separately.

#### Scenario: Report the default results layout
- **WHEN** the user runs the report with the default results root
- **THEN** the report reads campaigns from `feedback-guided` and `random-mutation-runs` and presents separate summaries

#### Scenario: Read interrupted campaigns
- **WHEN** a campaign was interrupted after recording completed attempts
- **THEN** the report includes its recorded attempts and identifies the campaign as interrupted

#### Scenario: Handle missing or malformed run records
- **WHEN** a campaign references a missing or unreadable experiment record
- **THEN** the report continues with other records and reports the skipped record and reason

### Requirement: Assign one outcome category to each attempt
The report SHALL assign each readable run to one mutually exclusive category using its recorded terminal outcome and mission evidence, and SHALL keep terminal crash, EKF failure, and timeout outcomes ahead of route deviation.

#### Scenario: Route deviation followed by EKF failure
- **WHEN** a run has route-deviation evidence and later terminates with an EKF failure
- **THEN** the run increments only the EKF failure count

#### Scenario: Route deviation without a later terminal safety failure
- **WHEN** a run has route-deviation evidence and does not terminate with a crash, EKF failure, or timeout
- **THEN** the run increments only the route-deviation count

#### Scenario: Other terminal outcome
- **WHEN** a run terminates as a crash, timeout, success, or another unclassified outcome
- **THEN** the run increments only the corresponding category count

### Requirement: Report aggregate campaign metrics
The report SHALL show counts for EKF failures, crashes, timeouts, route deviations, successes, and unclassified runs, plus completed attempts and feedback-guided sweeps when present.

#### Scenario: Compare feedback and random campaigns
- **WHEN** both campaign types have recorded results
- **THEN** the report displays the aggregate metrics separately for each type and does not merge their counts

#### Scenario: Random campaigns have no sweep count
- **WHEN** a random-mutation campaign has no feedback sweep field
- **THEN** the report shows sweeps as not applicable rather than treating them as zero completed attempts

### Requirement: List runs by route deviation and threshold
The report SHALL rank runs by maximum horizontal distance from the active mission route in metres and SHALL allow the user to select a top-N count and a minimum-deviation threshold.

#### Scenario: Select the top N runs
- **WHEN** the user supplies a positive top-N value
- **THEN** the report lists up to N runs in descending maximum-deviation order

#### Scenario: Select every run above a threshold
- **WHEN** the user supplies a minimum-deviation threshold
- **THEN** the report lists every run whose maximum route deviation is greater than or equal to that threshold

#### Scenario: Apply top-N and threshold together
- **WHEN** the user supplies both options
- **THEN** the report presents the top-N list and the complete threshold-matching list as separate selections

#### Scenario: Deviation score is unavailable
- **WHEN** a run has no finite maximum route-deviation measurement
- **THEN** the run is excluded from deviation rankings and threshold matches and remains included in outcome counts

### Requirement: Explain high-deviation runs
Each listed high-deviation run SHALL include its campaign and run identifiers, outcome category, terminal reason, maximum route deviation, route IAE, effective GPS drift speed, bearing and start delay, and mission leg geometry when available.

#### Scenario: Mission geometry is available
- **WHEN** a listed run references a readable generated QGC WPL mission
- **THEN** the report lists its coordinate-bearing navigation legs in sequence with incoming-leg distance and bearing

#### Scenario: Mission geometry is unavailable
- **WHEN** a listed run has no readable mission artifact
- **THEN** the report identifies mission geometry as unavailable without omitting the run from the list

### Requirement: Summarize unique and repeated attack configurations
The report SHALL count unique and repeated attack configurations separately for feedback-guided and random-mutation campaigns using effective drift mode, speed, bearing, and start delay.

#### Scenario: Repeated configuration occurs
- **WHEN** multiple attempts in one campaign type have the same recorded attack configuration
- **THEN** the report identifies that configuration and its occurrence count

#### Scenario: Configuration values differ
- **WHEN** an attack parameter differs between two attempts
- **THEN** the report treats them as distinct configurations

### Requirement: Validate report options
The reporting tool SHALL provide command-line options for the results root, top-N count, and minimum route-deviation threshold, and SHALL reject invalid option values with a clear error.

#### Scenario: Valid selections
- **WHEN** the user supplies a valid results root, positive top-N count, or non-negative threshold
- **THEN** the tool generates the requested report

#### Scenario: Invalid selections
- **WHEN** the user supplies a non-positive top-N count or a negative or non-finite threshold
- **THEN** the tool reports the invalid option and exits without generating a partial report
