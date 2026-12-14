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
docker run --rm \
--user "$(id -u):$(id -g)" \
--env DISPLAY \
--env XAUTHORITY=/tmp/.Xauthority \
--mount type=bind,source=/tmp/.X11-unix,target=/tmp/.X11-unix \
--mount "type=bind,source=${XAUTHORITY:-$HOME/.Xauthority},target=/tmp/.Xauthority,readonly" \
--mount "type=bind,source=$PWD/results,target=/results" \
--mount "type=bind,source=$PWD/configs,target=/configs,readonly" \
--mount "type=bind,source=$PWD/waypoints.txt,target=/inputs/waypoints.txt,readonly" \
gpsfuzzer-sitl:local \
/configs/sitl-random-mutation.json \
--until-stopped \
--ardupilot /opt/ardupilot \
--results /results/random-mutation-runs \
--map --console \
--mission /inputs/waypoints.txt
```
### Running Headless
when running with no GUI, these lines are not needed:
```
...
--env DISPLAY \
--env XAUTHORITY=/tmp/.Xauthority \
--mount type=bind,source=/tmp/.X11-unix,target=/tmp/.X11-unix \
--mount "type=bind,source=${XAUTHORITY:-$HOME/.Xauthority},target=/tmp/.Xauthority,readonly" \
...
--map --console \
```
### Run Arguments
| Argument | What it does |
|---|---|
| --ardupilot PATH | Sets the path to the ArduPilot source tree used to run SITL. |
| --results PATH | Sets where experiment results are saved. Defaults to results/. |
| --mission PATH | Supplies a waypoint mission for the run. |
| --seed N | Sets the random seed so the run can be reproduced. |
| --location LAT,LON,ALT,HEADING | Sets the SITL starting location and heading. |
| --baseline | Run with GPS mutation disabled. |
| --feedback-guided | Enables feedback-guided fuzzing behavior. |
| --replay-record REPLAY_RECORD | replay one saved run's attack inputs and mission artifact. |
| --replay-review | keep the replay map open after completion and retain its full track (requires --replay-record --map) |
|  --iterations ITERATIONS | number of independent SITL experiments to run in this campaign |
|  --until-stopped | keep running independent experiments until interrupted with Ctrl-C |
|  --mission MISSION | optional QGroundControl WPL mission to execute |
|  --no-mission-mutation | execute the supplied WPL mission unchanged instead of generating a route per iteration |
|  --location LOCATION | optional LAT,LON,ALT,HEADING for SITL |
|  --map | launch MAVProxy's live map with GPS, simulator truth, and AHRS/EKF overlays |
|  --console | launch MAVProxy's live console alongside SITL |
|  --drop-heartbeat-after DROP_HEARTBEAT_AFTER | stop refreshing the shared-memory command after N seconds; for fault testing |

### Config Files
The 2 config files that are used are the sitl-feedback-validation.json and sitl-random-mutation.json each for thier respective fuzzing runs
- seed: We use the date of the current day: YYYYMMDD
- duration_s: The maximum time that a run can take, if that threshold is met then the run is canceled immediatly and will be marked incomplete
- simulation_speedup: Speeds up the mission run
- drift
  - start_delay_s: the onset time range that determines when the GPS spoofing activates
  - horizontal_speed_mps: the range of which the speed of the GPS spoof will be 
  - bearing_deg: the direction in which the GPS spoofing is directed
  - mode
    - coherent: GPS position and the horizontal_speed_mps have the same drift vector
    - position-only: Only the GPS position is spoofed for drift
- Mission_mutation
  - waypoint_count: the range of the number of waypoints a mission can have
  - leg_distance_m: the range of the distance between each waypoint
  - bearing_deg: the range of which the waypoint leg is facing
  - altitude_m: the range of altitutde (currently the fuzzer only supports a fixed altitude)
- feedback (**for feedback guided fuzzing only**)
  - max_attempts_per_bearing: the number of times the fuzzer will run the GPS spoofing on the same spoofing direction where the mission is kept the same while the speed and onset timing are changed per attempt

### Waypoints file
The waypoints file is a basic mission template that can be run individually (--no-mission-mutation), or for fuzzing where the mission mutation uses it to make a seeded route for each iteration.
- Only the home and takeoff portions of the file are used when mission mutation works on it

# Run analysis

## Analysis of results
There are two ways to analyze the results:
- Manually going to folder with the results of that fuzzing run
- Using the summarize_fuzz_results.py in the scripts folder

### Manual checking
In each campaign folder there will be the following:
- campaign.json: provides a full overview of all the runs in one file
  - Also includes the details for the best run out of all the runs from that campaign
  - Things to look for:
    - status: determines if the mission ended successfuly, failed, or was incomplete
    - termination_reason: the reason why the mission ended
    - effective_drift: provides specific configuration values used for that run like speed, bearing, etc.
    - rank:
      - category: what the mission was clasified as like route_deviation for example
      - maximum_route_deviation_m: gives the maximum route deviation in meters
- runs folder: contains each individual fuzzing iteration completed, in each individual iteration there is a experiment.json file that contains the same things to look for as with campaign.json
  - Mission classification, termination reason, and status can be found in the "outcome" section
  - The onset timing, speed, etc can be found in the "effective_drift" section
  - The maximum deviation is stated by "maximum_deviation_m"

### Summarize fuzz results
```
docker run --rm \
  --user "$(id -u):$(id -g)" \
  --mount "type=bind,source=$PWD/results,target=/results" \
  --entrypoint python \
  gpsfuzzer-sitl:local \
  /opt/gpsfuzzer/scripts/summarize_fuzz_results.py \
  /results/feedback-guided-runs \
  /results/random-mutation-runs \
  --output /results/campaign-comparison-ekf.txt \
  --top 10 \
  --deviation-threshold-m 100 \
  --deviation-threshold-m 200 \
  --deviation-threshold-m 300 \
  --deviation-threshold-m 400 \
  --deviation-threshold-m 500 \
  --exclude-ekf-failsafes
```
  - You can provide 1 result folder for a summary of the results or 2 folders when you want a comparison, in this case we have: feedback-guided-runs and random-mutation-runs
    - These are not folders of individual runs but ones that contain a campaign.json or a folder that multiple of those prior folders (a folder that contains multiple campaigns)
  - --output: where you want the summary output file to be stored
  - --top: provides the top X best runs along with a summary of thier configuration, misison, mission termination reason, run classification, and maximum route deviation
  - --deviation-threshold-m: counts runs whose maximum deviation is strictly above the threshold (repeatable)
    - By default counts include EKF failsafes; add --exclude-ekf-failsafes to exclude them from these counts

## Rerunning previous runs
Our codebase provides the ability to rerun a saved experiment record using the --replay-record mentioned previously in the explanation about each argument.

To run this do:

```
docker run --rm \
--user "$(id -u):$(id -g)" \
--env DISPLAY \
--env XAUTHORITY=/tmp/.Xauthority \
--mount type=bind,source=/tmp/.X11-unix,target=/tmp/.X11-unix \
--mount "type=bind,source=${XAUTHORITY:-$HOME/.Xauthority},target=/tmp/.Xauthority,readonly" \
--mount "type=bind,source=$PWD/results,target=/results" \
--mount "type=bind,source=$PWD/configs,target=/configs,readonly" \
--mount "type=bind,source=$PWD/waypoints.txt,target=/inputs/waypoints.txt,readonly" \
--mount "type=bind,source=$PWD/results,target=_______________,readonly" \
gpsfuzzer-sitl:local \
--replay-record /results/CAMPAIGN_FOLDER/runs/A_RUN_FOLDER/experiment.json \
--ardupilot /opt/ardupilot \
--results /results \
--map --console
```

- The mount for results (the last mount): change the "target" to your own absolute path to the results folder (ex: /home/<user>/GPSFUZZER/results)
  - this is to allow the script to find the mission since that uses the absolute path
- In the --replay-record option argument, replace each CAPSLOCKED part with the actual folder name
- --results: specifies the location to save the new replay run record and its logs

# Directory structure
```
GPSFUZZER/
├── gpsfuzzer/                     # Main Python application package
│   ├── __init__.py                # Package initialization
│   ├── __main__.py                # Command-line entry point
│   ├── campaign.py                # Campaign and repeated-experiment orchestration
│   ├── config.py                  # Experiment configuration classes and validation
│   ├── disruption.py              # Ranks and compares observed disruptions
│   ├── drift.py                   # GPS drift sampling and representation
│   ├── feedback.py                # Feedback-guided search strategies
│   ├── ipc.py                     # Shared-memory communication with ArduPilot
│   ├── mission.py                 # Mission upload, monitoring, and timeout handling
│   ├── mission_mutation.py        # Generates mutated QGroundControl missions
│   ├── outcome.py                 # Detects mission and flight outcomes
│   ├── replay.py                  # Loads previous experiment inputs for replay
│   ├── runner.py                  # Executes individual SITL experiments
│   └── mavproxy_modules/          # Custom MAVProxy visualization modules
│       └── full_replay_trail.py   # Displays complete replay tracks
│
├── configs/                       # JSON experiment configurations
├── docs/                          # documentation generated by agent as it created
├── scripts/                       # scripts for docker and analyzing results
├── openspec/                      # Openspec. Used for creating specification for the codex agent
├── results/                       # Campaign outputs, reports, logs, and archives (from zenodo repo)
├── mid_term-prototype-code/       # Code for Midterm Prototype
│
├── Dockerfile                     # Builds the reproducible GPSFuzzer SITL image
├── README.md                      # Setup and basic run instructions
├── AGENTS.md                      # Repository-specific development instructions for codex to follow
├── requirements.txt               # Python dependencies
├── waypoints.txt                  # Mission used as an input for mission mutation
```
