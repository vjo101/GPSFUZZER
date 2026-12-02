# Spec Delta

## Purpose

Campaign results reporting summarizes saved GPS fuzzing runs and compares selected result folders. It identifies eligible high-deviation runs and reports the effective speeds associated with those results.

## ADDED Requirements

### Requirement: Select one or two run folders
The reporting command SHALL accept one run folder for a standalone summary or two run folders for a side-by-side comparison, and SHALL require an output file path.

#### Scenario: Summarize one folder
- **WHEN** the user supplies one run folder and an output path
- **THEN** the report summarizes that folder without presenting a comparison

#### Scenario: Compare two folders
- **WHEN** the user supplies two run folders and an output path
- **THEN** the report summarizes each folder separately and presents their results as a comparison

#### Scenario: Invalid folder count or output path
- **WHEN** the user supplies no folders, more than two folders, or no output path
- **THEN** the command reports the invalid arguments and does not produce a partial report

### Requirement: Write report to a file
The reporting command SHALL write its complete report to the requested output file and SHALL identify unreadable inputs without aborting processing of other runs.

#### Scenario: Output report successfully
- **WHEN** the requested output location is writable
- **THEN** the command writes the report there and reports the output path

#### Scenario: A run record is missing or malformed
- **WHEN** a campaign references an unreadable experiment record
- **THEN** the report continues with other records and records the skipped path and reason in the report

### Requirement: Detect campaign mode and mission iterations
The report SHALL determine feedback-guided mode from the campaign's main `campaign.json` metadata and group its runs by recorded mission sweep.

#### Scenario: Feedback-guided campaign
- **WHEN** `campaign.json` identifies feedback-guided mode and run records have sweep identifiers
- **THEN** the report groups those runs by mission sweep for best-run selection

#### Scenario: Random-mutation campaign
- **WHEN** campaign metadata identifies a random-mutation campaign
- **THEN** the report applies random-mutation selection without mission-sweep grouping

#### Scenario: Campaign mode is missing or unrecognized
- **WHEN** the campaign metadata cannot identify a supported mode
- **THEN** the report identifies the mode as unknown and does not silently apply feedback-guided sweep selection

### Requirement: Select eligible best runs by route deviation
The report SHALL exclude runs with EKF failsafe evidence and rank the remaining runs by maximum route deviation in descending order.

#### Scenario: Run triggers an EKF failsafe
- **WHEN** a run records an EKF failsafe in its terminal reason or safety-event evidence
- **THEN** the run is excluded from best-run speed statistics and best-results lists

#### Scenario: Run has no finite maximum route deviation
- **WHEN** a run has no finite maximum route-deviation measurement
- **THEN** the run is excluded from best-run selection and remains available to other campaign summaries

#### Scenario: Equal route-deviation values
- **WHEN** two eligible runs have equal maximum route deviation
- **THEN** the report resolves their order deterministically using their recorded campaign order

### Requirement: Report best-run speed statistics
The report SHALL provide minimum, maximum, and arithmetic mean effective drift speed for the selected best runs, with feedback-guided statistics based on one winner per mission sweep.

#### Scenario: Feedback-guided speed statistics
- **WHEN** a feedback-guided campaign has eligible runs in one or more mission sweeps
- **THEN** the report selects the highest-deviation eligible run in each sweep and calculates speed statistics across those sweep winners

#### Scenario: Random-mutation speed statistics
- **WHEN** a random-mutation campaign has eligible runs
- **THEN** the report selects the top N eligible runs by maximum route deviation and calculates speed statistics across those runs

#### Scenario: No eligible speed values
- **WHEN** a folder has no eligible selected run with a finite effective drift speed
- **THEN** the report marks the speed range and average as unavailable

### Requirement: List top-N best results
The report SHALL list up to the requested positive N best eligible results, using feedback-guided sweep winners as the candidate set and all eligible random-mutation runs as the candidate set.

#### Scenario: Feedback-guided top-N results
- **WHEN** the user requests top N results for a feedback-guided campaign
- **THEN** the report lists up to N sweep winners ordered by maximum route deviation

#### Scenario: Random-mutation top-N results
- **WHEN** the user requests top N results for a random-mutation campaign
- **THEN** the report lists up to N eligible runs ordered by maximum route deviation

### Requirement: Summarize campaign outcomes
The report SHALL show separate counts for EKF failures, crashes, timeouts, route deviations, successes, and unclassified runs, plus recorded attempts and feedback sweeps when present.

#### Scenario: Terminal safety outcome follows route deviation
- **WHEN** a run has route-deviation evidence and later terminates with an EKF failure, crash, or timeout
- **THEN** the run increments only its terminal safety-outcome count

#### Scenario: Random campaign has no sweep count
- **WHEN** a random-mutation campaign has no feedback sweep field
- **THEN** the report shows sweeps as not applicable

### Requirement: Explain listed best results
Each listed best result SHALL include its campaign and run identifiers, maximum route deviation, effective drift speed and bearing, start delay, and available route IAE and mission geometry.

#### Scenario: Mission geometry is unavailable
- **WHEN** a listed run has no readable mission artifact
- **THEN** the report identifies mission geometry as unavailable without omitting the run

### Requirement: Count runs above a maximum-deviation threshold
When the user supplies a maximum route-deviation threshold, the report SHALL count discovered runs whose finite maximum route deviation is strictly greater than that threshold, including runs with EKF failsafe evidence.

#### Scenario: Count threshold-exceeding runs in one folder
- **WHEN** the user supplies a threshold for a one-folder report
- **THEN** the report includes the number of runs in that folder above the threshold, including EKF-failsafe runs

#### Scenario: Compare threshold counts for two folders
- **WHEN** the user supplies a threshold for a two-folder report
- **THEN** the report shows an independent count for each folder

#### Scenario: Deviation equals the threshold
- **WHEN** a run's maximum route deviation equals the supplied threshold
- **THEN** the run is not included in the above-threshold count

#### Scenario: Run has no finite maximum deviation
- **WHEN** a discovered run has no finite maximum route-deviation value
- **THEN** the run is not included in the above-threshold count

### Requirement: Validate the deviation threshold
The reporting command SHALL accept an optional finite, non-negative maximum route-deviation threshold and reject invalid values before writing a report.

#### Scenario: Valid threshold
- **WHEN** the user supplies a finite, non-negative threshold
- **THEN** the report is generated and includes the above-threshold count

#### Scenario: Invalid threshold
- **WHEN** the user supplies a negative or non-finite threshold
- **THEN** the command reports the invalid option and exits without generating a partial report

### Requirement: Validate report options
The reporting command SHALL reject non-positive top-N values and invalid folder or output arguments with a clear error.

#### Scenario: Valid top-N value
- **WHEN** the user supplies a positive top-N value
- **THEN** the command generates the requested report

#### Scenario: Invalid top-N value
- **WHEN** the user supplies a non-positive top-N value
- **THEN** the command reports the invalid option and exits without generating a partial report
