> Inherited baseline reference. This variant has now been tested independently; see its TEST_RESULTS.md. Its current inference policy, required models and setup are defined in the [variant README](../README.md).

# Operations and troubleshooting

## Expected log chain

Follow a single event UUID. Output formats vary by component:

```text
[webots-edge-1] source=fixture:person detections=...
[edge-tx] device=1 event=<UUID> class=person bytes=36
[flora-edge-tx] payload=<hex>
[flora-network-delivered] payload=<hex>
[network-rx] source=flora-network-server event=<UUID> device=1 bytes=36
[network-decode] event=<UUID> class=person location=cloud
[network-mqtt] event=<UUID> topic=perimeter/edge/simulated-edge-01/result
[cloud-inference] model=YOLO11m latency=... ms
[cloud] <UUID prefix> zone=north-gate -> cloud -> person ALERT ...
```

FLoRA's custom logs are emitted via OMNeT++ logging and may not appear in the default express-mode console. The UUID occupies hex characters 5–36 of the payload (zero-based slice `[4:36]`). Gateway activity is visible through the FLoRA simulation logs/results; there is no separate custom external gateway log at present. FLoRA result files are under `/home/opp_env/flora-perimeter-cloud-inference/simulations/results`.

The Python adapter logs network receipt and decoding once per attempt. An event left pending can produce repeated logs. `[network-mqtt]` means the broker acknowledged publication. The cloud's event log or a matching database row is stronger evidence of completed storage.

## Quick inspection

With the cloud running:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health
Invoke-RestMethod http://127.0.0.1:8000/api/events
Invoke-RestMethod http://127.0.0.1:8000/api/vibration-events
```

`/api/health` checks the cloud and MQTT state; it does not prove Webots or FLoRA is delivering. Results may include earlier runs because persistence is shared.

Look at the bridge without modifying it:

```powershell
Get-ChildItem .\webots_cloud_inference\.runtime\bridge\in1
Get-ChildItem .\webots_cloud_inference\.runtime\bridge\in2
Get-ChildItem .\webots_cloud_inference\.runtime\bridge\out
```

Short-lived files may be consumed before you inspect them. Growing input queues suggest a stopped/slow simulator or generation faster than polling. Growing output queues suggest an adapter/MQTT/metadata issue.

## Troubleshooting

| Symptom | Check and action |
|---|---|
| Webots cannot import torch/ultralytics | Launch through `start_webots.ps1`; install dependencies into the local `.venv`, not an unrelated Python |
| No camera events | Confirm Play and camera mode; live mode produces observations but may see no relevant objects; use fixtures for a repeatable demo |
| V does nothing | Focus the simulation window; inspect acceleration/CNN logs; keyboard and visual behavior need local interactive checking |
| WSL cannot find project files | Confirm `/d` is mounted inside `opp_env`, not only another distribution |
| `opp_env` not found | Use `bash -l` for repository shell scripts or enter the official opp_env shell |
| FLoRA runs but input files remain | Verify the modified `flora-perimeter` copy is running and both sides use the same spool |
| `PERIMETER_SPOOL is required` | Run the current `run.sh`; the variable must be exported inside the command passed to isolated `opp_env run` |
| Installer says target already exists | Use the existing copy or choose a fresh target and update build/run paths; do not overwrite a working source copy blindly |
| Port 1883/8000/8091 already used | Stop a previous demo instance; run only one broker, cloud and adapter |
| Cloud image download fails | Ensure adapter remains running and the referenced JPEG exists; on a remote cloud, localhost would refer to the remote machine, so change image-base/address |
| No YOLO11m log for an event | Normal and confident animal results can remain at edge; person/vehicle should request cloud verification with the corrected adapter |
| Dashboard Run/Upload produces no new unified event | Those controls belong to the older MQTT input path; use Webots controls/fixture cycling |
| Dashboard health says edge unreachable but rows arrive | Unified controllers have no original status heartbeat integration yet |
| A pulse is missed | Uplinks are throttled; classification changes are not sent immediately, so a short pulse between sends can be missed |
| A transmitted event never arrives | Radio loss is possible and there is no application retransmission policy; inspect simulator results, not just transmission logs |
| Invalid frame/metadata repeatedly logged | Preserve the file for diagnosis, stop processes, then move that individual item out of the live queue; malformed items are not automatically quarantined |
| OMNeT++ unused-entry warnings | The inherited example includes legacy configuration entries; check each warning before treating a new one as harmless |

## Data lifecycle

Stop all producers/consumers before archiving runtime files. Preserve `.runtime/bridge`, `.runtime/images` and `.runtime/deliveries.db` together if evidence references must remain usable. The main cloud DB is separate; back it up before resetting. No automatic queue/image retention or cleanup policy is implemented.

A new run can consume pending files from an older run. Conversely, removing the adapter ledger while keeping delivered queue files may cause repeat publication. Do not use a blanket cleanup command during a demonstration. The dashboard Reset action clears the local cloud event tables for this standalone application.

## Presentation sequence

1. Start the five components in [the run guide](03_SETUP_AND_RUN.md).
2. Use fixtures mode to produce repeatable camera observations automatically; describe them as offline images.
3. Show a person event, its UUID through the logs, YOLO11m verification and a new annotated dashboard record.
4. Trigger V and show the accelerometer/CNN output. The next throttled summary may arrive after the pulse; do not label an unrelated normal summary as the pulse result.
5. Show distinct camera and vibration records. Explain that automatic cross-sensor correlation is unfinished.
6. Explain the simulator roles and evidence limits using [Architecture](02_ARCHITECTURE.md) and [Validation](06_VALIDATION.md).
