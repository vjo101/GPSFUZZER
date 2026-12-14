# Proposal

## Why

GPSFuzzer experiments currently depend on a separately prepared ArduPilot checkout and host Python/build environment. A container built from the modified ArduPilot repository at a pinned commit will give researchers a repeatable way to build and run the fuzzer with the GPS hook present.

## What Changes

- Add a container image that includes GPSFuzzer, its runtime dependencies, and an ArduPilot SITL build from the project's modified Git repository at a pinned revision.
- Document headless and Linux X11/XWayland GUI workflows for the MAVProxy map and console, with host-mounted experiment results.
- Preserve experiment provenance for both source repositories and make the ArduPilot revision used by the image identifiable.

## Capabilities

### New Capabilities
- `containerized-sitl`: Build and run reproducible GPSFuzzer SITL experiments in a container with the modified ArduPilot source.

### Modified Capabilities

## Impact

Adds container build/run configuration and usage documentation to GPSFuzzer. The build fetches the modified ArduPilot repository publicly over HTTPS at its pinned commit. Runtime remains the existing Python CLI launching ArduCopter SITL; experiment results are written to a host-mounted directory.
