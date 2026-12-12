# Spec Delta

## Purpose

Provides a repeatable container workflow for building and running GPSFuzzer with the project's modified ArduPilot SITL source, while retaining experiment outputs on the host.

## ADDED Requirements

### Requirement: Build the experiment image from pinned source revisions
The container build SHALL use a specified GPSFuzzer revision and a specified revision from the project's modified ArduPilot Git repository, and SHALL make the selected ArduPilot revision identifiable in the built image.

#### Scenario: Build from configured revisions
- **WHEN** a user builds the experiment image with valid source revisions
- **THEN** the image contains GPSFuzzer and an ArduCopter SITL binary built from the selected modified ArduPilot revision

#### Scenario: ArduPilot revision is unavailable
- **WHEN** the requested ArduPilot revision cannot be fetched or checked out
- **THEN** the image build fails with an error identifying the unavailable revision

### Requirement: Run a headless GPSFuzzer campaign in the container
The container SHALL run the existing GPSFuzzer command-line campaign workflow with its ArduCopter SITL process and GPS mutation hook available in the same container.

#### Scenario: Start a headless campaign
- **WHEN** a user supplies an experiment configuration and campaign options to the container entry point
- **THEN** GPSFuzzer runs the requested campaign against the image's ArduCopter SITL build without requiring a host GUI

#### Scenario: Start with an invalid configuration
- **WHEN** a user supplies an invalid experiment configuration
- **THEN** GPSFuzzer reports the configuration error and does not start SITL

### Requirement: Persist experiment results outside the container
The container workflow SHALL allow experiment results to be written to a user-selected host-mounted directory so they remain available after the container exits.

#### Scenario: Campaign completes
- **WHEN** a user runs a campaign with a host results directory mounted and selected
- **THEN** campaign records, per-run telemetry, and available SITL logs are written to that directory

#### Scenario: Container exits after an interrupted campaign
- **WHEN** a running campaign is interrupted and the container exits
- **THEN** available campaign records and logs remain in the host-mounted results directory

### Requirement: Display MAVProxy map and console through a host X11 display
The container image SHALL include the GUI dependencies needed by MAVProxy, and the runtime workflow SHALL allow users to forward an authorized Linux X11 or XWayland display so the existing `--map` and `--console` options open their respective windows.

#### Scenario: Run with map and console on an available X11 display
- **WHEN** a user starts a campaign with `--map --console` and provides the host display socket, display address, and Xauthority cookie
- **THEN** MAVProxy opens its map and console windows on the host display while GPSFuzzer continues recording the campaign

#### Scenario: Run headlessly without a display
- **WHEN** a user runs a campaign without `--map` or `--console` and without a host display
- **THEN** the campaign runs headlessly without requiring GUI packages on the host or display forwarding

#### Scenario: GUI display is unavailable or unauthorized
- **WHEN** a user requests `--map` or `--console` but the container cannot connect to the forwarded display
- **THEN** the SITL log reports the display startup failure and the experiment retains its available logs and outcome record
