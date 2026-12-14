# Proposal

## Why

Replaying a saved run currently resolves the mission using the absolute path recorded on the computer that created it. When results are moved to another machine or mounted at a different container path, replay fails even if the campaign's generated mission artifact is present. Replay should locate and validate that artifact from the saved campaign data so archived runs remain usable across machines.

## What Changes

- Resolve generated mission artifacts from the campaign-relative `mission.generation.path` stored in the experiment record.
- Locate the campaign directory from the replay record's campaign/run layout and validate the artifact against its recorded SHA-256 before starting SITL.
- Keep a compatibility fallback for older records that lack a usable relative mission path, using their recorded absolute path only when that file exists.
- Report an actionable pre-SITL error when neither path resolves to a matching artifact.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `gps-sitl-fuzzing`: Saved feedback-guided runs can be replayed using their campaign-relative generated mission artifact, including after the results directory moves to another computer or container path.

## Impact

- Affects `gpsfuzzer/replay.py` and replay CLI behavior in `gpsfuzzer/__main__.py` only as needed for error reporting.
- Updates the `gps-sitl-fuzzing` replay requirement and adds coverage for relocated campaign results, missing artifacts, and digest mismatches.
- No new dependencies or ArduPilot changes are expected.
