# Design

## Context

See proposal.md for motivation and specs/containerized-sitl/spec.md for the observable requirements. The current runner invokes `Tools/autotest/sim_vehicle.py` from an ArduPilot checkout using `--no-rebuild`; therefore the container image must build SITL before runtime. The runner and SITL share a System V shared-memory GPS hook and communicate over loopback. The modified ArduPilot repository is public at `https://github.com/vjo101/ardupilot.git`; the inspected source pin is `c93ea3a12fe4f77bef49a7ca99c5736c42c68c49`.

## Goals / Non-Goals

**Goals:**
- Build a portable image containing GPSFuzzer and ArduCopter SITL compiled from the modified ArduPilot Git repository at an explicit revision.
- Run the existing CLI headlessly or with MAVProxy map/console windows forwarded to a Linux X11/XWayland host display.
- Persist campaign output and logs in a host-mounted results directory.

**Non-Goals:**
- Native Wayland protocol forwarding and direct Windows/macOS display integration.
- Bundle experiment results or mutable campaign configuration into the image.
- Guarantee bit-identical flight telemetry across different host CPU/runtime scheduling environments.
- Replace the current native development workflow.

## Decisions

### Fetch and build the modified ArduPilot repository during image build

The Docker build will clone the project's modified ArduPilot repository and check out a full commit SHA supplied as a build argument, defaulting to the revision recorded when this change was planned. It will configure Waf for `--board sitl`, build the `copter` target, and retain the checkout and binary in the runtime image because `sim_vehicle.py` is invoked at experiment startup. The image will expose the selected repository and commit as build metadata and/or a small provenance file.

This keeps the GPS hook and its SITL binary tied to an auditable source revision. Copying a host checkout into the image was considered, but it makes the build context large, risks copying untracked files, and gives weaker control over which revision was built. A source mount was also considered; it remains useful for local development but is outside the reproducible default.

The Docker build will fetch the public repository over HTTPS without authentication. The configured full commit SHA remains the source pin; ArduPilot submodules are checked out at the exact gitlinks recorded by that commit.

### Build and run fuzzer and SITL in one container

The image will include the OS build dependencies required by ArduPilot Waf, the Python tools required to build SITL, and the GPSFuzzer runtime dependencies. The built image will launch the existing `python -m gpsfuzzer` CLI and use the included ArduPilot tree through `--ardupilot`. The default workflow will be headless; SITL, MAVLink loopback, and the shared-memory hook remain within the container's namespaces, so host networking or host IPC should not be needed.

A single container avoids coordinating UDP ports and shared-memory identifiers across separate containers. The image should use a fixed supported base OS and pin direct Python requirements; package source and image build metadata should identify the selected revisions. Exact OS package snapshots can be considered if practical, since a fixed base tag alone does not freeze package repositories.

### Keep experiment inputs and outputs outside the image

Users will mount the project/configuration as needed and mount a host directory at the documented results path. Container examples will pass that path using `--results`. This keeps potentially large telemetry and SITL logs after container exit, and avoids baking generated data into an image. The selected config, mission, and command-line options will remain ordinary fuzzer inputs and be captured by existing provenance records where currently supported.

### Forward the host X11/XWayland display for optional GUI runs

Install MAVProxy in the image, along with wxPython, matplotlib, xterm, and the runtime libraries required by its map and console modules. Set `MAVPROXY_CMD` to the installed `mavproxy.py`. For GUI runs, pass through `DISPLAY`, mount `/tmp/.X11-unix`, and mount the host Xauthority cookie read-only at the path named by `XAUTHORITY`. Keep the container UID/GID mapped to the host user so the cookie remains readable. The existing `--map` and `--console` flags then select which windows MAVProxy opens. Headless runs do not need display variables or mounts.

X11/XWayland forwarding is the first supported desktop path because it uses the existing MAVProxy windows without adding a second display service. Native Wayland, Windows, and macOS display integration are excluded; those hosts can use an X server or a later VNC/noVNC workflow.

## Risks / Trade-offs

- [A build environment may not have network access to the public Git repository or submodules] -> Report the failed repository/revision fetch clearly and document the required build-time network access.
- [The host display cookie may be absent, unreadable, or rejected by the X server] -> Document the Xauthority mount, retain SITL/MAVProxy logs, and keep headless execution independent of display configuration.
- [MAVProxy GUI dependencies can increase image size and may differ across OS releases] -> Pin the MAVProxy version, install Ubuntu GUI packages from the selected base, and verify the map/console path under XWayland.
- [ArduPilot or Python build dependencies can change over time] -> Pin the ArduPilot commit and Python requirements, use a fixed base image, and record image/build provenance; consider OS package snapshots if stronger rebuild guarantees are required.
- [A host-mounted output directory may have container ownership/permission differences] -> Document a user-id option or runtime user mapping and verify output creation in the supported run example.
- [A pinned source rebuild may not yield identical flight timing on every host] -> Describe source and dependency reproducibility separately from deterministic simulator execution; preserve existing run-level seed/config/provenance records.
- [ArduPilot source size and compilation increase image build time and size] -> Build SITL in a multi-stage Dockerfile and copy only the checkout/runtime files needed by `sim_vehicle.py` and the binary, unless Waf runtime behavior requires retaining build artifacts.

## Migration Plan

No migration is required. Keep native setup instructions available. Add the container build and headless run path as an additional workflow, then validate it using a bounded campaign and confirm records and logs appear in a host-mounted directory.
