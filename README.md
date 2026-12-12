# Setup and Running GPSFuzzer with Docker
## Docker setup

We use docker to make the simulator easy to run so you don't have to worry about installing all the dependencies.

Run
```
./scripts/build_container.sh --load
```
This will pull our fork of ardupilot (with the C++ patch) and compile it along with installing all the python dependencies needed to run the fuzzer

The ardupilot repo will be in the /opt directory

## Run instructions

Run 
```
docker run --rm   --user "$(id -u):$(id -g)"   --env DISPLAY   --env XAUTHORITY=/tmp/.Xauthority   --mount type=bind,source=/tmp/.X11-unix,target=/tmp/.X11-unix   --mount "type=bind,source=${XAUTHORITY:-$HOME/.Xauthority},target=/tmp/.Xauthority,readonly"   --mount "type=bind,source=$PWD/results,target=/results"   --mount "type=bind,source=$PWD/configs,target=/configs,readonly"   --mount "type=bind,source=$PWD/waypoints.txt,target=/inputs/waypoints.txt,readonly"   gpsfuzzer-sitl:local   /configs/sitl-random-mutation.json   --until-stopped   --ardupilot /opt/ardupilot   --results /results   --map --console   --mission /inputs/waypoints.txt
```

TODO: 
- explain what causes the gui to pop up
- explain each command argument
- explain config files
- explain waypoints file

## Results reporting

Use [`docs/RESULTS_REPORTING.md`](docs/RESULTS_REPORTING.md) to summarize one
saved run folder or compare two folders. Reports are written to a path passed
with `--output`.

## Containerized SITL

For a reproducible environment with the modified ArduPilot SITL build included,
see [`docs/CONTAINER.md`](docs/CONTAINER.md). It supports headless runs and
optional Linux X11/XWayland forwarding for the MAVProxy map and console. The
image build uses pinned source revisions; campaign results are written to a
host-mounted directory.
