# Tasks

## 1. Resolve and validate portable mission artifacts

- [x] 1.1 Update replay input loading to find the campaign root from the source record's ancestors, resolve `mission.generation.path` within that root, reject paths escaping the campaign, validate the SHA-256 digest, and use `mission.path` only when no relative artifact resolves; verify with standard-library unit tests for relocated campaigns, legacy absolute fallback, missing files, path escape, and digest mismatch.

## 2. Verify replay integration and errors

- [x] 2.1 Add CLI-level coverage that a valid relocated record reaches replay with the resolved mission and that missing or mismatched artifacts produce actionable errors before SITL startup; verify with the replay test suite.
