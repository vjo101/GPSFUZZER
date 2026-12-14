# Spec Delta

## ADDED Requirements

### Requirement: Replay a saved feedback-guided attack
GPSFuzzer SHALL provide a `--replay-record` option that reruns the effective coherent drift settings and exact mission artifact referenced by a saved feedback-guided experiment record as one independent experiment. GPSFuzzer SHALL resolve a recorded campaign-relative mission artifact when available, validate its recorded SHA-256 digest, and complete replay input validation before launching SITL.

#### Scenario: Replay a saved run after moving its results
- **WHEN** a user supplies a valid feedback-guided `experiment.json` whose campaign and mission artifact have been moved together to another machine or container path
- **THEN** GPSFuzzer resolves the campaign-relative mission artifact, validates its digest, launches one non-adaptive experiment, and writes a new result linked to the source record

#### Scenario: Replay an older record with no resolvable relative artifact
- **WHEN** a user supplies a valid replay record whose campaign-relative mission path is absent or does not resolve to a file, and its recorded absolute mission path exists
- **THEN** GPSFuzzer loads and validates that mission artifact and proceeds with the replay

#### Scenario: Mission artifact cannot be found or has the wrong digest
- **WHEN** no applicable mission path identifies an artifact matching the recorded digest, or a campaign-relative artifact exists but has a different digest
- **THEN** GPSFuzzer reports an actionable replay input error before launching SITL

#### Scenario: Replay reproduces inputs but SITL behavior varies
- **WHEN** a replay uses the same recorded attack inputs but SITL produces a different vehicle response
- **THEN** GPSFuzzer records the same attack and mission provenance with the new outcome without claiming outcome identity
