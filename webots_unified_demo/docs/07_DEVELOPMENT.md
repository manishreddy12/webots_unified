# Development roadmap

## Code entry points

| Change | Primary source |
|---|---|
| Five-service startup, readiness and shutdown | `run_all.py`, `flora/managed_run.sh` |
| Camera timing, fixtures or frame inference | `controllers/camera_edge/camera_edge.py` |
| Sampling, CNN or actuator | `controllers/vibration_edge/vibration_edge.py`, `vibration_model.py` |
| Scene and devices | `worlds/unified_perimeter.wbt` |
| Payload encoding or filesystem producer | `event_bridge.py` |
| Delivery decoding, cloud translation, MQTT or image serving | `cloud_adapter.py` |
| Compiled FLoRA hooks | `flora/install_bridge.py` and generated source in WSL |
| Build/run paths | `flora/build.sh`, `flora/run.sh`, `flora/smoke.sh` |
| Existing cloud processing and UI | local `cloud` |
| Offload policy reference | local `cloud_adapter.py::camera_decision` |

The bridge installer adds a `perimeterHex` application field, changes the FLoRA application to consume queued events, and exports events in `NetworkServerApp::processScheduledPacket` after its receive waiting window. Keep that output hook after simulated reception/network processing. Publishing input files directly would bypass the radio experiment.

The installer uses source-text replacements against FLoRA 1.3.2. It is version-specific; inspect generated changes and rebuild when updating dependencies. The installed stock example remains separate. Editing this repository's installer does not change an already-created WSL source copy automatically.

## Suggested milestones

1. Record a fresh full live run after the cloud policy and per-node timing corrections. Verify person/vehicle offloading, a delivered vibration anomaly and dashboard records with fresh UUIDs.
2. Add cloud-storage acknowledgements and clarify retry/duplicate handling. Consider bounded retries for regular uplinks and quarantine for malformed frames; paired events already have bounded radio retries. Define ordering, retention and startup backlog handling.
3. Preserve radio timestamps and add gateway/radio metrics to the application records. Record event latency across clock domains explicitly.
4. Couple a Supervisor-controlled moving object and physical actuator stimulation. Dashboard commands already provide separate camera/vibration UUIDs and one shared correlation ID; extend this to a physically coupled moving-object scene.
5. Capture accelerometer windows, calibrate/retrain the CNN and report a held-out evaluation. Evaluate camera models on independent perimeter scenes.
6. Synchronize geometry or explicitly map Webots positions to FLoRA coordinates. Run reproducible radio experiments for range, loss, collisions and offered load.
7. Profile actual hardware/inference/communication energy before implementing SCI-aware offloading. Keep measured results separate from descriptive device profiles.

Update [Validation](06_VALIDATION.md) with the command, version, fresh event IDs, observations and remaining limits after each milestone. Keep the current README and run guide authoritative; preserve historical proposals under `docs/archive`.
