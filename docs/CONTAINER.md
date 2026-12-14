# Containerized GPSFuzzer SITL

The container image includes GPSFuzzer, MAVProxy, and an ArduCopter SITL binary
built from the modified `vjo101/ardupilot` repository. It supports headless
campaigns and optional MAVProxy map/console windows forwarded to a Linux
X11/XWayland display. No host ArduPilot checkout or Python build environment
is needed. Campaign outputs are mounted from the host so they remain available
after the container exits.

## Prerequisites

- Docker with BuildKit/buildx support.
- Network access to the public ArduPilot GitHub repository and its submodules
  while building the image.
- To show windows, a Linux X11 display or Wayland desktop with XWayland enabled.

## Build

From the GPSFuzzer repository root:

```sh
./scripts/build_container.sh --load
```

The build script tags the image as `gpsfuzzer-sitl:local` and supplies the
current GPSFuzzer commit. The Dockerfile defaults to modified ArduPilot commit
`c93ea3a12fe4f77bef49a7ca99c5736c42c68c49`. Override the repository or
revision when building a different supported version:

```sh
./scripts/build_container.sh --load \
  --build-arg ARDUPILOT_REPOSITORY=https://github.com/vjo101/ardupilot.git \
  --build-arg ARDUPILOT_REVISION=c93ea3a12fe4f77bef49a7ca99c5736c42c68c49
```

Both source revisions are included as OCI image labels. Inspect them with:

```sh
docker image inspect gpsfuzzer-sitl:local \
  --format '{{json .Config.Labels}}'
```

The ArduPilot commit is also recorded in `/opt/ardupilot-build-info`.
The checked out source trees remain in the image so each run record can capture
their Git revisions and worktree state.

## Run a bounded campaign

Create the host results directory and mount it at `/results`:

```sh
mkdir -p results
docker run --rm \
  --user "$(id -u):$(id -g)" \
  --mount "type=bind,source=$PWD/results,target=/results" \
  --mount "type=bind,source=$PWD/configs,target=/configs,readonly" \
  gpsfuzzer-sitl:local \
  /configs/sitl-position-only.json \
  --iterations 1 \
  --ardupilot /opt/ardupilot \
  --results /results
```

The `--user` mapping lets the container write files as the invoking host user.
Create the mounted directory first and ensure that user has write permission.
Campaign summaries, experiment records, telemetry, and available SITL logs
will be under `results/` after the container exits.

For a mission run, mount the mission file too and pass its container path:

```sh
--mount "type=bind,source=$PWD/waypoints.txt,target=/inputs/waypoints.txt,readonly"
```

Then add `--mission /inputs/waypoints.txt` to the command. Add
`--no-mission-mutation` if the supplied mission should be executed unchanged.
Other campaign flags, including `--baseline` and `--feedback-guided`, follow
the same CLI behavior as native runs.

## Show the map and console on Linux

The image includes MAVProxy, its map/console dependencies, and `xterm`. On an
X11 desktop, or Wayland with XWayland active, forward the X11 socket and the
host's Xauthority cookie. Keep the container UID/GID mapped to the host user
so it can read that cookie:

```sh
docker run --rm \
  --user "$(id -u):$(id -g)" \
  --env DISPLAY \
  --env XAUTHORITY=/tmp/.Xauthority \
  --mount type=bind,source=/tmp/.X11-unix,target=/tmp/.X11-unix \
  --mount "type=bind,source=${XAUTHORITY:-$HOME/.Xauthority},target=/tmp/.Xauthority,readonly" \
  --mount "type=bind,source=$PWD/results,target=/results" \
  --mount "type=bind,source=$PWD/configs,target=/configs,readonly" \
  gpsfuzzer-sitl:local \
  /configs/sitl-position-only.json \
  --iterations 1 \
  --ardupilot /opt/ardupilot \
  --results /results \
  --map --console
```

The host `XAUTHORITY` file must exist and be readable by the invoking user.
The runner passes `DISPLAY` and `XAUTHORITY` through to MAVProxy. `--map`
opens the map; `--console` opens the MAVProxy console window. Neither flag is
needed for headless campaigns. Native Wayland protocol forwarding and direct
Windows/macOS display forwarding are not covered; those hosts need an X server
or a separate remote desktop display.

## Reproducibility notes and troubleshooting

- The image pins its Ubuntu base image digest and ArduPilot source commit. The
  GPSFuzzer source revision comes from the checkout used to build the image.
- Ubuntu package repositories and Python package indexes can change over
  time. Rebuilding later can therefore produce a different toolchain even
  when source commits match. Keep the built image or record its image digest
  when archiving an experiment environment.
- A repeated seed and configuration reproduce sampled attack inputs; host
  scheduling and simulator timing can still change small telemetry details.
- If fetching ArduPilot fails, verify that the selected commit exists in the
  configured public repository and that the build environment has network
  access to GitHub and the required submodule repositories.
- If results cannot be written, create the host directory and check its
  ownership and permissions against the numeric UID/GID passed with `--user`.
- If no GUI window appears, check `DISPLAY`, confirm the X11 socket and
  Xauthority file are mounted, and inspect the run's `sitl_console.log` for
  MAVProxy or display authorization errors.
- The native workflow remains documented in
  [`GPSFUZZER_ARCHITECTURE.md`](GPSFUZZER_ARCHITECTURE.md#running-an-experiment).
