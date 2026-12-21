# Development guide

## Code entry points

| If you want to change... | Start here |
|---|---|
| Startup order, readiness checks or shutdown | `run_all.py` |
| Camera capture, fixture selection or controller commands | `controllers/camera_edge/camera_edge.py` |
| Edge vibration sampling or CNN behavior | `controllers/vibration_edge/vibration_edge.py`, `vibration_model.py` |
| Binary event frame and Windows queue writes | `event_bridge.py` |
| Delivered-frame decoding, retry state, MQTT and image HTTP | `cloud_adapter.py` |
| Cloud inference, persistence or APIs | `cloud/app.py` |
| Dashboard appearance or behavior | `cloud/templates/`, `cloud/static/` |
| FLoRA bridge hook, build or run | `flora/install_bridge.py`, `flora/setup_flora.sh`, `flora/run.sh` |
| Webots devices or geometry | `worlds/unified_perimeter.wbt` |

The FLoRA installer applies source-text changes to FLoRA 1.3.2. Editing it does not update an existing WSL copy; run `flora/setup_flora.sh` to update/build that project's copy. The server output hook must stay after the simulated radio and network-server processing. Copying input files directly to cloud output would bypass the radio path.

## Current behavior to preserve

This variant captures camera images at the edge and runs YOLO11m in the cloud for each delivered camera event. The vibration controller runs the 1D CNN at the edge. See [Variant behavior](VARIANT_BEHAVIOR.md) before changing model placement. Paired dashboard events receive bounded application-level radio retries; regular uplinks currently have one attempt.

## Open engineering work

1. Add an explicit cloud-storage acknowledgement and clarify retry/duplicate handling. Consider bounded retries for regular uplinks and quarantine for malformed frames.
2. Define queue, image and metadata retention, and a policy for old queued events on startup.
3. Validate the synthetic vibration model against recorded sensor data and evaluate camera behavior on an independent perimeter dataset.
4. Correct and validate FLoRA's airtime payload calculation before making payload-sensitive radio, duty-cycle or energy claims. Review ADR asymmetry and polling at higher spreading factors.
5. Record clock-domain timestamps and radio/gateway metrics if end-to-end latency or delivery ratios are research outputs.
6. Profile on target hardware before claiming edge energy or latency behavior. Webots executes inference on the host CPU.

Record test commands, software versions, fresh event UUIDs, observations and limitations in [Validation](06_VALIDATION.md) and [TEST_RESULTS.md](../TEST_RESULTS.md).
