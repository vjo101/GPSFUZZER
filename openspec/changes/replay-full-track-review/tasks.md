# Tasks

## 1. Replay review option and supported map integration

- [x] 1.1 Add a replay-only CLI option and cover rejection outside replay or without `--map` using CLI tests.
- [x] 1.2 Thread review mode through replay into the SITL runner and verify normal campaign defaults remain unchanged with runner tests.
- [x] 1.3 Replace the unsupported `map set tracklength` command with a GPSFuzzer-managed MAVProxy map integration that retains all GPS, simulator, and AHRS/EKF trail points for the entire replay; verify the supported integration against the installed MAVProxy map module.
- [x] 1.4 Add tests proving replay review retains trail points beyond MAVProxy's default 60-point cap, covers all displayed position sources, and leaves normal experiment trail behavior unchanged.

## 2. Replay review lifecycle

- [x] 2.1 Keep GUI processes after replay result collection until closure, then clean up; verify with lifecycle tests.
- [x] 2.2 Verify non-review immediate cleanup and interruption cleanup with runner lifecycle tests.

## 3. Documentation and verification

- [x] 3.1 Document the replay review invocation and GUI close behavior in the project usage documentation, verifying the example matches CLI help.
- [x] 3.2 Update replay review documentation to describe full-replay trail retention and verify it matches the supported MAVProxy integration.
- [x] 3.3 Run focused replay and runner tests, then verify a replay longer than 60 trail samples visibly retains its starting trail points through completion.
