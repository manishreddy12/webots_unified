# Validation and limits

## Verified behavior

The records below describe checks already completed for the unified demo. A successful check proves only the path it exercised; it is not a claim of production reliability or model accuracy.

| Check | Result | What it establishes |
|---|---|---|
| Automated suite | Eight tests passed after dashboard-control and retry changes | Payload mapping, inference/storage policy, command handling, readiness, correlation and bounded retry logic |
| Launcher checks | Fixture runs reached readiness for broker, cloud, adapter, FLoRA and Webots; timed shutdown completed | Startup sequencing and managed cleanup on the tested machine |
| Live paired scenario | Camera and vibration controller heartbeats were online; distinct UUIDs traversed FLoRA, MQTT and the local database | One exercised end-to-end paired path, including camera YOLO11m verification |
| Camera and vibration models | YOLO11m executed on the paired camera event; CNN result came from the Webots accelerometer window | The exercised inference placements and event storage |

The completed paired scenario is recorded in [Dashboard controls](11_DASHBOARD_CONTROL.md), including its correlation ID and event IDs. Earlier validation notes and observations are preserved in [the archive](archive/README.md); their old event IDs may refer to earlier application databases or policies.

## Repeat the checks

From `webots_unified_demo`:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

For an integrated run, use the quick start in the [README](../README.md), then correlate a fresh event UUID through `flora.log`, `adapter.log`, `cloud.log` and the database/API. A FLoRA transmission or MQTT broker acknowledgement alone does not prove the cloud stored the event.

## Known limits and work still needed

- Regular radio uplinks have one attempt. Paired-event uplinks can be retried up to five times, but neither path has a cloud-storage acknowledgement or guaranteed delivery.
- The 36-byte application event is represented correctly in the message, but the installed transmitter airtime formula hardcodes payload lengths of 20 bytes for nodes and 15 for gateways. Payload-sensitive airtime, duty-cycle and energy analysis needs a corrected and validated transmitter model.
- The model's ADR settings are asymmetric, and fixed polling can be unsuitable if the spreading factor increases. The current settings are demonstration settings, not a research-ready radio profile.
- FLoRA and Webots use separate clocks. The real-time scheduler paces FLoRA against wall time; it does not synchronize the simulators step by step.
- Webots camera fixtures are example images, not a labeled evaluation set. YOLO accuracy has not been measured on an independent perimeter dataset.
- The vibration CNN was trained on synthetic waveforms and needs validation/calibration with real sensor recordings.
- No long-duration throughput, systematic radio-loss, broker outage, restart-recovery or missing-image recovery campaign has been completed.
- No Jetson timing/power measurements or physical LoRaWAN hardware were tested. Physical gateway integration, activation, cryptographic security and regional compliance are out of scope.
- Runtime queues, images and database records have no automatic retention or cleanup policy. Correlation is limited to paired dashboard requests; no automatic scene-level multi-sensor correlation is implemented.

See [Radio configuration](09_LORAWAN_CONFIGURATION.md) for simulator settings and [physical LoRaWAN mapping](10_PHYSICAL_LORAWAN_MAPPING.md) for the work required before a hardware deployment.
