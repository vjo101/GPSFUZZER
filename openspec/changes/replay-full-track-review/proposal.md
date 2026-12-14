# Proposal

## Why

Replay review currently loses earlier map positions because MAVProxy limits each vehicle trail to a small rolling history. Long replays therefore cannot be inspected as complete GPS, simulator, and EKF paths after the result is ready.

## What Changes

- Ensure replay review retains the complete GPS, simulator, and AHRS/EKF map trails for the duration of the replay.
- Keep the replay map and optional console available after the result is recorded, until the user closes the review session.
- Preserve existing trail retention and cleanup behavior when replay review is not requested.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `gps-sitl-fuzzing`: require full replay trail visibility and post-run GUI inspection during opt-in replay review.

## Impact

The replay CLI and SITL/MAVProxy integration in `gpsfuzzer/__main__.py` and `gpsfuzzer/runner.py` are affected. The implementation must use a supported MAVProxy map integration for trail retention; the installed map module does not expose a `tracklength` setting. No ArduPilot change is expected.
