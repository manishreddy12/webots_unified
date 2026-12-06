# Validation and limitations

## What is confirmed

As of 6 December 2026, the main transport path has delivered a Webots camera event and a Webots vibration event through FLoRA and MQTT into the existing cloud database. Separate tests have executed actual YOLO11m verification after the adapter offload fix. This supports a working functional path, not an unconditional claim that every feature or failure case is correct.

| Check | Observed result | Scope |
|---|---|---|
| Modified FLoRA build | `libflora_dbg.so` built against FLoRA 1.3.2, INET 4.6.0, OMNeT++ 6.5.0 | Compilation of bridge hooks |
| Webots controller startup | Both controllers loaded models; fixture cycle and Accelerometer inference produced events | Actual controller execution |
| Live radio/network run | A 35-second real-time run completed normally | Short live integration, before the latest per-node timing precedence correction |
| Camera persistence | UUID `0e537129fea64e86b310d5dfebd32854` found in cloud `events` | Camera delivery via FLoRA output and MQTT |
| Vibration persistence | UUID `20e01da04e314acf95a55fb9b8f8b158` found in `vibration_events` | Vibration delivery; stored class was normal |
| Cloud parity tests | Person/vehicle and low-confidence policies matched original edge rules in tested cases | Policy compatibility |
| Actual cloud model test | YOLO11m ran on person fixture; measured 2182.60 ms in that run | Real inference, HTTP evidence retrieval, temporary DB and annotated image storage |
| Vibration/cloud UI test | Anomaly storage/alert, unit conversion and dashboard HTTP 200 passed | Direct cloud behavior, not a radio-delivered anomaly test |
| Contract tests | Both device payload round trips and malformed frame rejection passed | Codec and basic cloud mapping |

Both live event IDs were subsequently rechecked in the adapter publication ledger and original cloud database. The live transport run initially accepted camera results at the edge. The adapter's always-edge policy was then corrected, and actual YOLO11m behavior was tested independently. A new full live Webots ? FLoRA ? MQTT ? YOLO11m run after that correction has not yet been recorded. The separate checks should not be described as one new all-stage run.

The four current automated tests are `test_malformed`, `test_radio_roundtrip_and_cloud_mapping`, `test_original_policy` and `test_real_yolom_and_storage`. A passing cloud test uses a temporary database, starts an HTTP server on a free local port and loads the existing model checkpoint. It does not start MQTT, Webots or FLoRA.

## Repeat the automated tests

From the project root:

```powershell
Set-Location .\webots_unified_demo
..\perimeter_security-main\myenv\Scripts\python.exe -m unittest discover -s tests -v
```

Expect four passing tests. CPU inference time varies; the recorded timing is an observation, not a performance guarantee. Tests import the sibling cloud/edge modules and need their dependencies.

For a bounded simulator run with real queued input:

```powershell
wsl -d opp_env -- bash -l /mnt/d/IIITB/Sems/20CrdProject/Perimeter_Sec/webots_unified_demo/flora/smoke.sh
```

This stops at 35 simulated seconds. It is a launcher, not an automated pass/fail harness. Start the rest of the pipeline and correlate fresh UUIDs with cloud rows to establish delivery; normal simulator exit alone is insufficient.

## Remaining limits

- No sustained throughput, restart recovery, broker outage, missing-image recovery or radio-loss test campaign has been completed.
- Real-time scheduling paces FLoRA; it does not synchronize Webots and OMNeT++ in lockstep.
- Radio locations are configured independently from Webots robot positions.
- Camera fixture labels are descriptive, and model accuracy has not been evaluated on an independent perimeter dataset.
- The vibration checkpoint is synthetic; classification on the physical Webots actuator is exploratory.
- Vibration uplinks are throttled, so short anomalies can be missed between summaries.
- Radio transmission loss is not retried; MQTT acknowledgement does not guarantee cloud persistence.
- Full LoRaWAN join/security/regional behavior and physical gateway compatibility are not established.
- Jetson Nano performance/power is not emulated. SCI/energy/carbon comparisons are not implemented by this integration.
- Original dashboard device health, capture/upload commands and paired scenarios are not fully integrated with the unified controllers.
- Shared correlation IDs, coupled camera/vibration scenes and long-term retention are unfinished.

[Archived verification notes](archive/FLORA_RUNBOOK.md) preserve the development record. Current behavior and commands are described in the numbered guides.

## Radio source audit

A later source inspection found that the installed transmitter hardcodes airtime payload sizes (20 bytes for nodes, 15 for gateways), despite the bridge setting its application chunk to 36 bytes. Payload-sensitive airtime, energy and duty-cycle claims are therefore not validated. Node ADR is asymmetric and the inherited fixed-interval scheduling can fail at higher SF. See [Radio configuration](09_LORAWAN_CONFIGURATION.md). These findings do not invalidate the recorded application-delivery UUIDs.
