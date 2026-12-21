> Inherited baseline reference. This variant has now been tested independently; see its TEST_RESULTS.md. Its current inference policy, required models and setup are defined in the [variant README](../../README.md).

> Historical record. For current behavior and instructions, start at [the project README](../../README.md).

> Integration update (2026-12-06): See [FLORA_RUNBOOK.md](FLORA_RUNBOOK.md) for the implemented FLoRA bridge, automatic camera modes, and current run instructions. Earlier future-work statements below describe the pre-integration baseline.

# LoRaWAN Gateway Simulation Plan and Handoff

This plan applies only to the project-root `webots_cloud_inference` folder. Treat it as the active Webots implementation. The older project files in `perimeter_security-main` are context only; future implementation changes for this task belong in `webots_cloud_inference` unless a later instruction explicitly expands scope.

## Agreed architecture

```text
Webots Edge-1: Camera -> YOLO Nano --simulated radio uplink--┐
                                                            ├-> Webots gateway simulation
Webots Edge-2: Accelerometer -> 1D CNN --radio uplink--------┘
                                                                 -> gateway backhaul (UDP/IP)
                                                                 -> Python network server
                                                                 -> MQTT
                                                                 -> existing cloud application
                                                                 -> database/dashboard
```

- Both edge devices run their inference in Webots controllers.
- One simulated gateway receives uplinks from multiple edge devices and forwards opaque frames to a network server.
- Gateway-to-network-server transport is an IP backhaul. For the first implementation, use UDP between local processes; it is simple to inspect and does not require MQTT on this link.
- MQTT is used **between the network server and the cloud application**.
- The Python network server validates/decodes/reassembles received uplinks, then publishes decoded application events to cloud MQTT.
- Send compact alerts, classifications, sensor summaries, IDs, and timestamps over the simulated LoRaWAN path. Keep images and other large objects on HTTP/IP; LoRaWAN is not suitable for image transfer.
- Add visible logs at each hop for a presentation.
- Do not add ChirpStack for the agreed demo.

## Current state of this folder

- `worlds/unified_perimeter.wbt` already contains Edge-1 with controller `camera_edge` and Edge-2 with controller `vibration_edge` in one Webots world.
- The camera controller runs YOLO11n and currently handles sample-image hotkeys and live camera inference.
- The vibration controller reads the Webots Accelerometer, runs the small 1D CNN, and can stimulate a Webots actuator.
- `controllers/` currently contains only those two edge controllers. There is no gateway controller/node in this unified world yet.
- There is no Python network server, MQTT client path, or cloud connector inside this standalone folder yet. The parent project has older gateway/server/cloud code, but it is a separate implementation and should not be mistaken for the new unified demo.
- The current radio devices have not yet been integrated into this unified world. Add them as part of the staged work rather than assuming gateway forwarding already exists.
- The existing README correctly describes the present demo as functional Webots simulation and says LoRaWAN/cloud integration remains future work.

## Verified FLoRA setup and run status (2026-12-06)

- Host: Windows 11 with Docker Desktop and WSL 2. Docker Desktop is not used to run FLoRA.
- Installed the official `opp_env.wsl` distribution, chose option 3 (manual model installation), and installed `flora-latest` from the **opp_env shell**. Linux `opp_env` commands must be run there, not in PowerShell.
- FLoRA build completed. The output ended with `Creating shared library: ../out/clang-debug/src/libflora_dbg.so` and `Done build_flora`.
- The compiler printed non-fatal overloaded-virtual warnings in FLoRA/INET headers (`sendUp`, `finish`, `receiveSignal`). Compilation completed despite these warnings.
- Opened `flora-1.3.2/simulations/omnetpp.ini` in the OMNeT++ IDE, selected Run, and chose **Proceed** when the IDE warned of workspace errors in `flora-1.3.2` and `inet-4.6.0`.
- Qtenv launched `LoRaNetworkTest`: one LoRa node and one gateway. The screenshot showed event #213 at about 5480 simulated seconds, a 29-byte `DataFrame`, and `LoRaGW[0]` starting radio reception. This verifies FLoRA runs and the simulated gateway begins receiving a radio packet.
- Still to verify: a log/statistic showing delivery to FLoRA's simulated network server. A gateway reception-start message alone does not prove server delivery. Workspace error markers remain unexplored unless they block a later run/build.
- There is **no Webots/FLoRA adapter yet**. No Webots-generated event has been sent through FLoRA; no FLoRA reception has been forwarded to Python or cloud.

### How to resume the FLoRA test

1. Start the `opp_env` shell from the Windows Start menu (not PowerShell).
2. Enter the model environment if needed: `opp_env shell flora-latest`.
3. Launch the IDE with `omnetpp`.
4. In Project Explorer open `flora-1.3.2/simulations/omnetpp.ini`, click Run, and choose Proceed if the workspace-error prompt appears.
5. Let Qtenv run; inspect the output for network-server receipt and `simulations/results` for generated result files.

## Current integration decision (supersedes the earlier Webots-only simulator recommendation below)

FLoRA is the selected LoRa radio-network simulator. Keep Webots for scene simulation and inference. The intended live path is Webots event -> adapter -> FLoRA simulated device/radio -> FLoRA gateway -> UDP gateway egress -> Python network server -> MQTT -> cloud.

The adapter must accept compact Webots events, map each edge ID to a FLoRA node, inject application payloads into OMNeT++ events, synchronize simulation time with live time, log radio parameters/outcomes, and export successful gateway receptions to Python. OMNeT++ provides a real-time scheduler, but the bridge still needs implementation: [real-time scheduler API](https://doc.omnetpp.org/api/classomnetpp_1_1cRealTimeScheduler.html).

FLoRA includes its own simulated network-server model. Decide whether FLoRA or Python owns LoRaWAN network processing. If FLoRA processes the LoRaWAN traffic, Python receives decoded application events and acts as the cloud adapter. If Python remains the network server, define exactly what frame data FLoRA's gateway exports and which LoRaWAN functions each component owns. Do not present both as duplicate equivalent network servers.

## Simulator recommendation

### Live presentation path: keep using Webots; install no extra simulator

For a live, explainable demo that connects both edge models, a gateway, a Python network server, and the cloud, use Webots `Emitter`/`Receiver` devices for the simulated edge-to-gateway hop. Add one gateway Robot/controller to `unified_perimeter.wbt`, with receivers configured for both edges. The gateway can forward received frame bytes to a local Python network server via UDP. The network server then publishes decoded events to the cloud via MQTT.

This is the easiest setup and best fit for a live presentation. It simulates the communication path and gateway role, but it does **not** model LoRa RF physics or provide a complete LoRaWAN implementation. In the presentation, call it a Webots simulated radio/gateway link and state that RF behavior is not modeled.

### Optional radio-network simulator: FLoRA

If the project assessment explicitly requires radio-level experiments (range, airtime, collisions, spreading factors, or scaling), evaluate [FLoRA](https://flora.aalto.fi/), a LoRa simulation framework for OMNeT++/INET. Setup is **difficult** compared with the Webots-only path: install compatible OMNeT++ and INET versions, import/build FLoRA, and create a custom adapter to get live Webots events into its simulation and/or export decoded results to the Python server. FLoRA is not a ready-made live gateway that can simply be pointed at this folder.

The [ns-3 LoRaWAN module](https://apps.nsnam.org/app/lorawan/) is another research-grade option with similar integration/build effort. Neither is needed for the first end-to-end presentation milestone.

Real LoRaWAN gateways usually forward received RF frames over IP using protocols such as Semtech UDP Packet Forwarder or LoRa Basics Station. Those protocols carry gateway packet traffic to network-server infrastructure; MQTT remains a separate application integration from network server to cloud. References: [LoRa Basics Station](https://doc.sm.tc/station/) and [ChirpStack architecture overview](https://www.chirpstack.io/prev_files/architecture.html) (protocol reference only; ChirpStack is not a dependency in this plan).

## Staged implementation plan

### Stage 1 — Add radio devices and event contracts

1. Add a Webots `Emitter` to each edge and a gateway `Receiver` setup in the same unified world. Configure channels/range and confirm both senders can reach the single gateway.
2. Give each edge a stable device ID. Keep camera and vibration payload schemas compact and versioned.
3. Camera event fields should focus on event ID, device ID, timestamp, class/summary, confidence, zone, and optional image reference. Do not send image bytes or large bounding-box arrays over the simulated LoRaWAN link.
4. Vibration event fields should include event ID, device ID, timestamp, classification, confidence, RMS/summary, and zone.
5. Preserve a correlation ID when one scenario intentionally triggers both edge events.

### Stage 2 — Implement one gateway controller

1. Add a `controllers/gateway` controller and a gateway Robot in `worlds/unified_perimeter.wbt`.
2. Receive frames from both edge channels; identify each source by device ID and preserve the raw frame unchanged.
3. Add a gateway-to-server UDP/IP backhaul. Use a small envelope containing gateway ID, receive timestamp, optional simulated radio metadata, and the raw frame (base64 JSON or a defined binary envelope).
4. Add gateway logs for each source/frame and each successful backhaul send. Include a concise frame counter and payload byte count; do not log keys.

### Stage 3 — Add the Python network server

1. Add the Python receiver/server within `webots_cloud_inference` (for example, `network_server.py`). It should listen for the gateway's UDP messages.
2. Validate the envelope, identify the device, validate/decode uplink frames, and reassemble application events if fragmentation is used.
3. Log received frames, unknown-device/invalid-frame outcomes, reassembly progress, and complete decoded events as distinct steps.
4. Be explicit about protocol scope. If using a lightweight demo codec, document it as simulated LoRaWAN-style uplinks. Do not claim full LoRaWAN compatibility unless activation/join, frame counters, MIC, encryption, regional MAC behavior, and required downlinks are genuinely implemented and reviewed.

### Stage 4 — Connect the existing cloud via MQTT

1. Reuse the parent project's cloud only as an existing service/interface; keep the integration code and run instructions for this new demo in `webots_cloud_inference`.
2. The network server publishes each completed decoded event to the cloud's expected MQTT topic/schema.
3. The cloud continues database/dashboard work. Add a cloud receipt/storage log if the existing app does not already show one.
4. Keep images on HTTP/IP. If YOLO needs cloud verification, send an image URL/reference via the existing HTTP path while LoRaWAN carries only the compact detection event.

### Stage 5 — Launcher, operator instructions, and presentation logs

Create a launcher/run sequence for this folder that starts dependencies in order, sets the Webots controller Python environment, starts the Python network server and cloud/MQTT dependencies as needed, then starts Webots. Document how to stop all processes cleanly.

Show a concise log chain such as:

```text
[edge-tx][edge-1] event=... device=... class=... bytes=...
[gateway-rx] gateway=gw-01 source=edge-1 device=... frame=...
[gateway-forward] gateway=gw-01 transport=UDP target=127.0.0.1:PORT
[network-rx] gateway=gw-01 device=... bytes=...
[network-decode] event=... type=camera class=...
[network-mqtt] topic=... event=...
[cloud-store] event=... status=stored
```

Use corresponding Edge-2 messages and include the correlation ID when pairing scenario events. Log each major boundary once; sample or aggregate fragments to keep the presentation readable.

### Stage 6 — Validate the end-to-end demonstration

1. Trigger one camera inference and show its event reaching the dashboard/database.
2. Trigger one vibration event and show its event reaching the dashboard/database.
3. Trigger a paired scenario and verify two distinct device events share a correlation ID.
4. Capture the complete edge → gateway → UDP → network server → MQTT → cloud logs in a short runbook/demo record.
5. State limitations alongside results: host CPU inference, synthetic vibration model unless retrained/calibrated, simulated Webots link, and no modeled LoRa RF propagation/collisions/airtime unless a dedicated RF simulator is integrated.

## Completion checklist

- [x] FLoRA installed through opp_env and `flora-1.3.2` compiled with non-fatal warnings.
- [x] Qtenv `LoRaNetworkTest` launched; packet observed at the gateway reception-start stage.
- [ ] Confirm packet delivery to FLoRA's simulated network server.
- [ ] Connect Webots edge events to FLoRA through a live adapter.
- [ ] Forward successful FLoRA gateway receptions to Python over UDP/IP.
- [ ] Both edge controllers and one gateway are in `unified_perimeter.wbt`.
- [ ] The gateway receives frames from both device identities.
- [ ] The gateway forwards frames over UDP/IP to the Python network server.
- [ ] The network server decodes complete events and publishes to cloud MQTT.
- [ ] The cloud stores/displays both edge types.
- [ ] Logs clearly show each stage and use event IDs/correlation IDs.
- [ ] This folder contains the launcher/run instructions and limitations.
- [ ] Presentation describes the radio fidelity accurately.

## New-chat continuation prompt

Continue work only in `perimeter_security-main/webots_cloud_inference`. Read this handoff, README, and IMPLEMENTATION_STEPS. FLoRA 1.3.2 is installed in the `opp_env` WSL environment and compiled with non-fatal overloaded-virtual warnings. Qtenv ran `LoRaNetworkTest` through event #213 (~5480 simulated seconds); a 29-byte DataFrame was shown and `LoRaGW[0]` started reception. First verify delivery to FLoRA's simulated network server. Then implement Webots event -> adapter -> FLoRA simulated radio -> FLoRA gateway -> UDP egress -> Python network server -> MQTT -> cloud. Add clear logs with shared event IDs. Keep MQTT only between Python server and cloud. Do not add ChirpStack or edit the older parent implementation. Keep image data on HTTP/IP. Decide and document whether FLoRA or Python owns LoRaWAN network-server processing.
