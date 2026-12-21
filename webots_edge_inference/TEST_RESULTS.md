# Verification results

Verified on 7 December 2026 using this application's own `.venv`, services, models, database and dedicated FLoRA copy. Tests used Webots R2025a without the 3D view, FLoRA 1.3.2, INET 4.6.0 and OMNeT++ 6.5.0.

## Results

- Eight automated tests passed, including real image/storage behavior, enforced inference location, controller readiness, stale-heartbeat expiry, command deduplication, payload/correlation mapping and bounded retry behavior.
- All five services started; the dashboard status API reported both devices ONLINE.
- A real dashboard paired request triggered the camera controller and physical Webots vibration actuator. Both events passed through the FLoRA radio, gateway and network server, then MQTT and the local database.
- A separate normal-image command also passed through the actual camera controller and radio path. Its first radio attempt was lost; the bounded application retry delivered the same UUID.
- Inference placement was checked against database fields and the available checkpoint files. Cloud YOLO11m is absent and no cloud-inference log was produced.

| Observation | Value |
|---|---|
| Correlation ID | `757727d1-6acb-4a09-bc07-e36b19471090` |
| Camera event ID | `a8f3f01563ef4c6180df2997eb33f61a` |
| Vibration event ID | `961754feb8864dccb61e6c20d8175ef0` |
| Camera final summary | `person` |
| Vibration final classification | `vibration_anomaly` |
| Camera execution location | `edge` |
| Person edge / cloud inference time | 18761.68 / 0.00 ms |
| Normal camera event ID | `48ded192240d442289e1e50d0fd5537b` |
| Normal execution location | `edge` |
| Normal edge / cloud inference time | 78.67 / 0.00 ms |

Times are observations from this laptop run, not device performance guarantees. Simulator log buffering initially delayed the final radio marker beyond database storage; the completed markers were checked after flushing. The checker now allows buffered output to catch up, and run scripts enable Cmdenv autoflush.

## Changes made before testing

Brought the unified demo's controller MQTT heartbeats, dashboard command handling, correlated actuator windows, priority queues, paired retries, correct `app[0]` timing, dynamic WSL application paths and clean-queue startup into this variant. Its requested inference policy is enforced both in the adapter and in cloud processing. Each variant has independent runtime directories and simulator build targets.

## Repeat

From this application folder:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

For a live check, start the five services in one terminal:

```powershell
.\.venv\Scripts\python.exe .\run_all.py --camera-mode manual --no-rendering
```

Then use a second terminal in this same application folder:

```powershell
.\.venv\Scripts\python.exe .\tests\live_dashboard_check.py
```

The live check writes `.runtime/live_validation.json`; service logs and process IDs are under `.runtime/logs`. Stop the launcher with Ctrl+C afterward. The two variants retain the same ports and should be run one at a time. Our verification instances were stopped after completion; stopping Webots causes the current supervisor to log its child exit while cleaning up the remaining services.

## Limits

This validates the exercised paths, not long-duration reliability, every possible radio condition or detector accuracy. Paired uplinks have up to five application attempts; regular uplinks are single-attempt. The inherited transmitter airtime calculation, synthetic vibration training and loose simulator clock coordination remain documented model limitations. No physical LoRaWAN hardware was tested.
