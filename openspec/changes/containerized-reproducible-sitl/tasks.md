# Tasks

## 1. Container build

- [x] 1.1 Add a Docker build that installs ArduPilot SITL build prerequisites and GPSFuzzer runtime dependencies; verify the image build completes from a clean checkout.
- [x] 1.2 Clone the configured modified ArduPilot Git repository at an explicit full commit SHA, build the ArduCopter SITL target, and expose the selected revision in image metadata; verify the built image reports the configured repository and commit.
- [x] 1.3 Fetch the public ArduPilot repository and pinned revision over HTTPS without authentication; verify the image builds and ArduPilot submodules resolve without credentials.

## 2. Container runtime and outputs

- [x] 2.1 Add a headless entry point that invokes the existing GPSFuzzer CLI using the image's ArduPilot checkout; verify a bounded campaign starts SITL and reaches its normal result state.
- [x] 2.2 Support a host-mounted results directory and document the container user/permissions; verify campaign records, telemetry, and available SITL logs remain in the host directory after container exit.
- [x] 2.3 Document image build arguments, public repository access, bounded campaign invocation, configuration and mission inputs, and result mounting; verify each documented command matches the implemented interface.
- [x] 2.4 Install and configure pinned MAVProxy plus Linux X11/XWayland map and console dependencies in the image; verify MAVProxy and its GUI modules import successfully in the built image.
- [x] 2.5 Document X11/XWayland socket and Xauthority forwarding for `--map` and `--console`, plus the headless command; verify the documented invocation matches the Docker runtime interface.

## 3. Integration verification

- [x] 3.1 Build and run the documented workflow from a clean project checkout using the pinned modified ArduPilot revision; verify the run record identifies both source revisions and output files are host-persistent.
- [x] 3.2 Update project documentation with container prerequisites, reproducibility limits, and troubleshooting for fetch/build and output-permission failures; verify the native workflow remains documented.
- [x] 3.3 Run a bounded container campaign with map and console forwarded through XWayland; verify both windows launch and the host-mounted results still contain the campaign record and SITL log.
