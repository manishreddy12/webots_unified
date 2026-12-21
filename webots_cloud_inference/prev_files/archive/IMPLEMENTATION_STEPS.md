> Inherited baseline reference. This variant has now been tested independently; see its TEST_RESULTS.md. Its current inference policy, required models and setup are defined in the [variant README](../../README.md).

> Historical record. For current behavior and instructions, start at [the project README](../../README.md).

> Integration update (2026-12-06): See [FLORA_RUNBOOK.md](FLORA_RUNBOOK.md) for the implemented FLoRA bridge, automatic camera modes, and current run instructions. Earlier future-work statements below describe the pre-integration baseline.

# Completion plan

1. Install Webots R2025a and run `worlds/unified_perimeter.wbt`. Confirm both controllers start and the camera sample hotkeys produce YOLO output.
2. Confirm the Accelerometer controller gets stable samples in the Webots run. Save raw timestamped windows for normal and stimulated events.
3. Couple the existing Webots actuator to a Supervisor-triggered object event so one action creates both a visible camera event and measurable vibration. Avoid synthesizing the CNN input in Python once the physical simulation is wired.
4. Record Webots accelerometer windows for normal, person, vehicle, animal, and combined scenarios. A vibration sensor cannot identify these visual classes by itself; the vibration labels should instead describe vibration conditions such as normal/impact/anomaly. Join the sensor-specific events using a scenario correlation ID.
5. Retrain/evaluate the 1D CNN on those recorded windows and document held-out split strategy. The checked-in checkpoint currently comes from synthetic vibration data and may not classify Webots accelerometer output correctly.
6. Add a controller communication layer between each Webots edge and the selected LoRaWAN simulator. Keep inference in Webots controllers, send compact detection/vibration results over simulated LoRaWAN, and use an IP path for images.
7. Forward decoded events from the simulator/network server to the current Flask/MQTT application. Reuse its persistence and dashboard where practical; add event correlation and device health fields as needed.
8. Validate that one scene event creates distinct camera and vibration event IDs, a common correlation ID, timestamped inferences, gateway/network-server reception, database records, and dashboard presentation.

## Feasibility boundary

Webots can run the scene, Camera and Accelerometer devices, controllers, and inference process. It does not emulate Jetson Nano CPU/GPU performance or power merely because the device is represented in the world. LoRaWAN protocol/radio behavior requires a separate simulator or real radio stack; Webots' generic Emitter/Receiver devices alone are not LoRaWAN.
