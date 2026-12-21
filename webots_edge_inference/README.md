# Edge inference with a logging cloud

The camera controller runs YOLO11n and the vibration controller runs the 1D CNN. Both results are final. The cloud stores, annotates and displays the edge results; it never imports, loads or executes YOLO11m.

This independent application was created from the unified baseline on 7 December 2026. Its services, model checkpoints, configuration, dashboard, setup scripts and launchers are local. Neither this folder nor its runtime reads another application folder. This variant now has its own successful automated and live verification; see [TEST_RESULTS.md](TEST_RESULTS.md).

## Inference policy

| Stage | This version |
|---|---|
| Camera at edge | YOLO11n inference at 416 px |
| Vibration at edge | 64-sample 1D CNN inference |
| Camera at cloud | No inference; edge detections and classification are final |
| Vibration at cloud | Log the final edge result |
| Included checkpoints | `yolo11n.pt` and `tiny_vibration_cnn.pt` |
| Omitted checkpoint | `yolo11m.pt` |

## Architecture

```text
Webots camera controller -----------+
                                   +-> local input queues -> FLoRA nodes
Webots Accelerometer -> edge CNN ---+   -> radio -> gateway -> network server
                                       -> local output queue -> Python adapter
                                       -> MQTT -> local Flask cloud -> local SQLite/dashboard
Camera image evidence -------------------- HTTP/IP ------------------^
```

The five services remain broker, cloud, application adapter, FLoRA and Webots. The simulator topology, radio settings, payload size and gateway/network-server roles remain the same as the baseline. Only camera inference placement changes. Images and bounding boxes use the HTTP/host side path; they are not transmitted as LoRa image payloads.

Camera classifications, confidence and detections come from the edge. The adapter preserves the classification, including combination, and forces selected_location=edge. The cloud also enforces edge acceptance regardless of the incoming location field. Cloud inference latency is zero.

## First time setup

The local environment and dedicated FLoRA build are now prepared on this machine. Use these steps on a fresh installation.

1. Open PowerShell in `webots_edge_inference`. Install a compatible Python runtime, Webots R2025a and the configured opp_env WSL distribution if needed. The baseline used Python 3.13.4, FLoRA 1.3.2, INET 4.6.0 and OMNeT++ 6.5.0.
2. Create this folder's own Python environment and install its complete requirements:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup_environment.ps1
```

3. Ensure the project drive is available as `/d` in opp_env. Create and build this variant's own FLoRA copy from the installed stock source:

```powershell
wsl -d opp_env -- bash -l /d/IIITB/Sems/20CrdProject/Perimeter_Sec/webots_edge_inference/flora/setup_flora.sh
```

This creates `/home/opp_env/flora-perimeter-edge-inference` from `/home/opp_env/flora-1.3.2` using this folder's bridge installer, then builds it. It does not use the baseline application's FLoRA build. The radio configuration is the same but simulator results are kept in this separate build directory. External simulator installations remain shared software prerequisites, not dependencies on another application folder.

## One command startup

From `webots_edge_inference`:

```powershell
.\.venv\Scripts\python.exe .\run_all.py --camera-mode fixtures --auto-vibration
```

Open http://127.0.0.1:8000. Ctrl+C in the launcher terminal stops its services. Use `--camera-mode live` for actual Webots frames or `--camera-mode manual` for keyboard-only capture/inference. Keys 1–5 select fixtures, C uses the live camera and V stimulates the vibration actuator. Fixture mode is an offline-image cycle, not a moving Webots scene.

The startup scripts use the application-relative queue path. The configured simulator installation and INET paths are machine-specific; update them if relocating or using other versions. A missing FLoRA build produces a setup message rather than silently using another application's simulator.

## Independence and retained behavior

- `.venv`, `.runtime`, images, `perimeter_events.db`, delivery ledger and logs belong to this folder. Generated state and source Git history were not cloned.
- `.gitignore` excludes generated environments, databases, queues/logs and build results. Model checkpoints and source assets remain versionable.
- No dependency on the baseline or the older perimeter project is needed for installation or runtime.
- All versions deliberately retain ports 1883, 8000, 8091 and 1245. Run one version at a time. Independent operation does not mean simultaneous operation on the same ports.
- Dashboard, annotation/storage schema, automatic events, logging, edge vibration behavior and MQTT integration remain based on the same implementation.
- Dashboard sample/upload and paired-scenario commands now reach the controllers. Device heartbeats update readiness; results continue to traverse FLoRA.
- Baseline limitations remain, including synthetic CNN training, loose clock coordination, single-attempt regular uplinks and bounded paired retries, no end-to-end storage acknowledgement, and the installed transmitter's hardcoded airtime payload lengths. See [radio configuration](prev_files/09_LORAWAN_CONFIGURATION.md).

## Documentation and verification status

This README and [variant behavior](prev_files/VARIANT_BEHAVIOR.md) are authoritative for this version. Other numbered guides are inherited architectural/operator references marked as baseline material; apply the policy and setup here where they differ. Historical baseline verification is separate from the current [variant test record](TEST_RESULTS.md).

Eight tests passed for this variant. Live paired and normal-image checks also passed through FLoRA and the local database, with the requested inference placement. See [verification results](TEST_RESULTS.md) for event IDs, scope and repeat commands.
