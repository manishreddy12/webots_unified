> Inherited baseline reference. This variant has now been tested independently; see its TEST_RESULTS.md. Its current inference policy, required models and setup are defined in the [variant README](../../README.md).

> Historical record. For current behavior and instructions, start at [the project README](../../README.md).

# Live FLoRA integration

The active pipeline is Webots inference -> atomic shared-file queue -> FLoRA node -> simulated radio -> FLoRA gateway -> FLoRA network server -> output queue -> Python cloud adapter -> MQTT -> existing cloud database/dashboard.

The original FLoRA installation is preserved. The modified copy is `/home/opp_env/flora-perimeter-cloud-inference`. Source changes are reproducible using `flora/install_bridge.py` (source, fresh target, spool arguments). Run `flora/build.sh` using `bash -l` in the opp_env distribution to build it. These shell scripts currently use this machine's absolute project path.

## Start

From the Perimeter_Sec root, use separate PowerShell terminals:

1. `cd perimeter_security-main; .\myenv\Scripts\python.exe -m broker.app`
2. `cd perimeter_security-main; .\myenv\Scripts\python.exe -m cloud.app`
3. `.\perimeter_security-main\myenv\Scripts\python.exe .\webots_cloud_inference\cloud_adapter.py`
4. `wsl -d opp_env -- bash -l /d/IIITB/Sems/20CrdProject/Perimeter_Sec/webots_cloud_inference/flora/run.sh`
5. `.\webots_cloud_inference\start_webots.ps1 -CameraMode fixtures`

Use `live` for periodic actual Webots camera frames; `fixtures` cycles the five included images every 15 simulation seconds without keyboard input; `manual` retains hotkeys only. Live is the default. Fixtures demonstrate inference on offline images and do not represent objects moving in the Webots world. Set PERIMETER_CAMERA_INTERVAL to change the interval (minimum 10 seconds). Vibration emits a summary every 15 seconds. Press V to stimulate its physical actuator, or set PERIMETER_WEBOTS_AUTO_VIBRATION=1 before starting for an initial pulse.

Open http://127.0.0.1:8000 for the existing dashboard. The adapter serves camera evidence on port 8091. Stop each process with Ctrl+C and close Webots. FLoRA is limited to one hour per run.

## Scope

Each application payload is 36 bytes: version, device index, UUID, UTC milliseconds, category, quantized confidence, RMS and peak acceleration. The application chunk is set to 36 bytes. The installed transmitter still hardcodes payload sizes for airtime; see the radio configuration guide for this limitation. The field is stored as hex within a simulation message; this is a simulator integration, not a production LoRaWAN wire implementation. FLoRA owns its simulated MAC/network processing. Python performs application translation and MQTT publication. Images and bounding boxes use the shared host sidecar and HTTP path, never the radio path.

Input is polled every 10 simulation seconds per node, with initial transmissions staggered by five seconds. Simulated losses are not retried. UUIDs survive all hops. SQLite delivery tracking suppresses routine duplicate MQTT publication; QoS 1 may still redeliver across a crash. Queue files and image evidence accumulate in `.runtime`; stop processes before archiving old runs. Shared files must be on a mounted Windows drive in WSL (`mount -t drvfs D: /d` if absent).

Scene-driven paired scenarios, correlation IDs, radio retransmission policy, full LoRaWAN security, and CNN retraining remain future work. Host inference does not emulate Jetson timing or energy.

Run contract tests from this folder: `..\perimeter_security-main\myenv\Scripts\python.exe -m unittest discover -s tests -v`.

## Verification on 2026-12-06

- Modified FLoRA 1.3.2 compiled successfully against installed INET 4.6.0 / OMNeT++ 6.5.0.
- Webots R2025a started both controllers and generated fixture camera events and physical accelerometer events automatically.
- A bounded 35-second real-time FLoRA run completed normally.
- Camera event `0e537129fea64e86b310d5dfebd32854` and vibration event `20e01da04e314acf95a55fb9b8f8b158` passed the FLoRA output queue, MQTT adapter, and cloud. Both IDs were confirmed in `events` and `vibration_events` in the existing project database. These are real Webots-produced events, not direct injections into the cloud output queue.
- Two contract tests passed, covering both device mappings and malformed frames.
- The default FLoRA example contains some unused configuration entries; these are upstream model configuration warnings. The adapter does not establish full LoRaWAN security compatibility or scientific model accuracy.

## Cloud parity audit (2026-12-06)

The demo reuses `perimeter_security-main/cloud/app.py`, its templates, `config.py`, `yolo11m.pt`, and `perimeter_events.db`. There is one cloud service at port 8000. The separate `.runtime/deliveries.db` is an adapter publication ledger, not the dashboard event database.

The initial adapter always selected edge execution. This bypassed YOLO11m even though transport delivery succeeded. The adapter now applies the original edge policy: person/vehicle events and low-confidence detections request cloud verification; sufficient edge results remain at the edge. Mixed camera detections retain vehicle/person priority. Network reception and decode logs were added, and vibration model metadata now records measured latency, actual parameter count, and sample rate.

Four tests passed after this correction. They compare the original offload policy and execute the actual cloud functions with real YOLO11m, a local HTTP image service and a temporary database. YOLO11m inference reported 2182.60 ms in this run. Tests verified annotated RGB persistence, vibration anomaly persistence/alert, acceleration unit conversion and dashboard HTTP 200. This cloud test bypasses radio/MQTT to isolate cloud behavior; the earlier live FLoRA/MQTT run separately verified the transport path. Both previously delivered event IDs were rechecked against the existing production demo database.

The network server is FLoRA's `NetworkServerApp`; Python is the downstream application adapter. The external bridge currently uses shared files rather than UDP. Long-duration reliability, automatic scene correlation and dashboard edge health heartbeats have not been validated or completed.
