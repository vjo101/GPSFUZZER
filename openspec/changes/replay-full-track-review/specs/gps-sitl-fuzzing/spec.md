# Spec Delta

## MODIFIED Requirements

### Requirement: Clean up all SITL processes after an experiment
After obtaining an experiment result, the fuzzer SHALL stop and reap the SITL process and every process it launched for that experiment, including MAVProxy map or console processes when enabled, before returning the result or starting another iteration, except when a replay review session is explicitly requested. In replay review mode, GPSFuzzer SHALL retain the MAVProxy map and console after the replay result is available and SHALL stop and reap them after the user closes the review session.

#### Scenario: Experiment ends with a result
- **WHEN** an experiment completes with a success, failure, or incomplete outcome, with or without the map or console enabled, and replay review mode was not requested
- **THEN** the fuzzer has stopped and reaped its SITL and MAVProxy processes before returning the result

#### Scenario: Replay review is requested
- **WHEN** a replay is run with `--map` and replay review mode is enabled, optionally with `--console`
- **THEN** the GPS, simulator, and AHRS/EKF trails retain all positions from the replay, the displays remain open after the replay result is available, and GPSFuzzer waits for the user to close the review session before stopping and reaping its processes

#### Scenario: User interrupts an experiment
- **WHEN** the user interrupts an active experiment
- **THEN** the fuzzer stops and reaps all processes launched for that experiment before exiting, while retaining the available experiment records and logs
