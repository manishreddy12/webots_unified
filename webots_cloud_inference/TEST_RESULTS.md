# Verification results

Verified on 7 December 2026 using this application's own `.venv`, services, models, database and dedicated FLoRA copy. Tests used Webots R2025a without the 3D view, FLoRA 1.3.2, INET 4.6.0 and OMNeT++ 6.5.0.

## Results

- Eight automated tests passed, including real image/storage behavior, enforced inference location, controller readiness, stale-heartbeat expiry, command deduplication, payload/correlation mapping and bounded retry behavior.
- All five services started; the dashboard status API reported both devices ONLINE.
- A real dashboard paired request triggered the camera controller and physical Webots vibration actuator. Both events passed through the FLoRA radio, gateway and network server, then MQTT and the local database.
- A separate normal-image command also passed through the actual camera controller and radio path. Its first radio attempt was lost; the bounded application retry delivered the same UUID.
- Inference placement was checked against database fields and the available checkpoint files. Edge YOLO11n is absent; camera status reports capture only, and both camera events executed cloud YOLO11m.

| Observation | Value |
|---|---|
| Correlation ID | `1845efb2-138b-4bf1-9ec2-1898f4fb748b` |
| Camera event ID | `6e2f28b9333b4bacae2695235d146f59` |
| Vibration event ID | `2f6e940762484c0b959d950c5e4fe574` |
| Camera final summary | `person` |
| Vibration final classification | `vibration_anomaly` |
| Camera execution location | `cloud` |
| Person edge / cloud inference time | 0.00 / 4675.39 ms |
| Normal camera event ID | `819606b4937b4dc6ba3b8d2b9bd13e67` |
| Normal execution location | `cloud` |
| Normal edge / cloud inference time | 0.00 / 273.61 ms |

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
