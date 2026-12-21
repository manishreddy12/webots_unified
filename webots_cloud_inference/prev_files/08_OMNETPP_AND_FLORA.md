> Inherited baseline reference. This variant has now been tested independently; see its TEST_RESULTS.md. Its current inference policy, required models and setup are defined in the [variant README](../README.md).

# OMNeT++ and FLoRA implementation

## The three software layers

OMNeT++ is the event simulation engine. It advances simulation time by processing scheduled events rather than executing a continuous physical radio. INET supplies network modules used in the simulated topology. FLoRA adds LoRa node, radio, gateway and network-server models, including radio reception, collisions/capture behavior and ADR. These are the framework's intended capabilities; they do not establish that every local configuration reproduces physical hardware. [FLoRA overview](https://flora.aalto.fi/)

The inspected installation is FLoRA 1.3.2 with INET 4.6.0 and OMNeT++ 6.5.0 in WSL's `opp_env` distribution. Treat these as the installed versions, not a promise about the `flora-latest` alias on another date.

## Installed paths

| Path inside opp_env | Role |
|---|---|
| `/home/opp_env/flora-1.3.2` | Original installed working example |
| `/home/opp_env/flora-perimeter-cloud-inference` | Isolated modified integration copy |
| `/home/opp_env/inet-4.6.0` | INET headers, modules and compiled library |
| `/home/opp_env/omnetpp-6.5.0` | Simulator tools and API |
| `flora-perimeter/src` | C++, NED and message definitions |
| `flora-perimeter/simulations` | Topology, configuration, XML inputs and results |
| `/d/.../webots_cloud_inference/.runtime/bridge` | Shared Windows/WSL event queues |

The abbreviated `/d/...` above means the complete project path in [Setup and running](03_SETUP_AND_RUN.md). The current shell scripts contain that full path.

## Source and configuration files

- `.ned`: module structure, gates, parameters and topology. `simulations/package.ned` defines `flora.simulations.LoRaNetworkTest` in this installation.
- `.msg`: typed message/chunk definitions. OMNeT++ generates `_m.h` and `_m.cc` files when building.
- `.cc` and `.h`: event handling and model behavior.
- `omnetpp.ini`: chosen network, parameter assignments, scheduling, repetition and recording.
- XML files: backhaul delay/drop settings and radio current/voltage parameters.
- `.sca`, `.vec`, `.vci`: recorded scalar results, vector time series and vector index. They are not cloud database records.

The original example contains legacy assignments that have no effect in the installed model. OMNeT++ warns about them at run completion. A line present in the INI is not by itself proof that a parameter was used. Inspect the resolved module parameter and warning list. NED defaults can supply values when INI patterns do not match.

## What the bridge installer changes

`flora/install_bridge.py` copies the stock source to a fresh target and applies text replacements against this version:

1. Adds `PerimeterBridge.h` with input polling and atomic output writing.
2. Adds string `perimeterHex` to `LoRaAppPacket.msg`.
3. Changes `SimpleLoRaApp::sendJoinRequest` to take an event from `in1` or `in2`, put its hex in the payload, and set chunk length to the decoded byte length. The inherited function name does not prove an actual OTAA join is occurring; this path sends a data frame.
4. Adds the output hook to `NetworkServerApp::processScheduledPacket` after its receive waiting window. Successful delivery creates a file in `out`.
5. Configures two nodes, one gateway, SF7 startup, fixed polling and a real-time scheduler.

The stock application still owns radio tagging, scheduling and ADR logic. The gateway still forwards to the simulated server through INET. The adapter does not replace reception with a direct filesystem copy from input to output.

Input files are removed when taken for transmission. Empty polls return without sending a radio packet, while inherited scheduling/statistics code still runs. In particular, the stock `sentPackets` counter is not a trustworthy count of actual bridge transmissions if empty polls occurred. Use actual transmission signals and delivered UUIDs when measuring delivery ratio.

## Build and run

See [the setup guide](03_SETUP_AND_RUN.md) for commands. `build.sh` enters the installed dependency environment, regenerates Makefiles and compiles the isolated FLoRA copy in debug mode. This regenerates the message classes and creates `out/clang-debug/src/libflora_dbg.so`.

`run.sh` loads the modified FLoRA library and INET library with `opp_run_dbg`. It selects `Cmdenv`, the command-line environment. `-n` supplies NED roots (`../src`, the simulation directory and INET's `src`); `-l` supplies libraries. OMNeT++'s debug runner resolves debug library suffixes; the script supplies base names to avoid duplicated `_dbg` suffixes.

`smoke.sh` runs the same setup with a 35-second simulation limit. `run.sh` uses 3600 seconds, overriding the inherited one-day INI limit. Neither automatically starts Webots, MQTT or the cloud.

Qtenv is OMNeT++'s interactive visualization environment. Running the stock example in the IDE demonstrates the installed model, while this project's integrated run must use the modified source/library and shared spool. Avoid two simulators consuming the same spool simultaneously.

## Time and reproducibility

The selected `omnetpp::cRealTimeScheduler` paces OMNeT++ simulation against wall-clock time; it does not synchronize Webots steps. See the [scheduler API](https://docs.omnetpp.org/api/classomnetpp_1_1cRealTimeScheduler.html). Pausing Webots or slow inference can leave empty polls; fast Webots can accumulate input.

For an experiment, record model versions, the INI and XML inputs, changes to C++ hooks, seed configuration, run command, packet UUIDs and result files. One repeat and a short live run are demonstration settings, not a statistical radio evaluation. Also resolve the airtime limitation in [Radio configuration](09_LORAWAN_CONFIGURATION.md) before making payload/airtime claims.
