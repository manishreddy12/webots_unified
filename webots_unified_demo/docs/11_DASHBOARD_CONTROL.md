# Dashboard readiness and paired scenarios

## Cause and fix

The unified controllers previously emitted inference events but did not publish the MQTT statuses expected by the dashboard or subscribe to its command topics. The cloud therefore reported devices as unavailable and rejected paired requests. Those checks now receive real controller heartbeats and both controllers handle the dashboard commands.

The live radio trace also exposed an incorrect timing override: `app.timeToFirstPacket` did not address the actual `app[0]` modules. Both simulated nodes started together and their uplinks collided. The installed unified model and bridge installer now use the correct vector paths, placed before wildcard assignments, to start camera polls at 10 seconds and vibration polls at 15 seconds. Both continue at 10-second intervals.

## Control and result paths

`edge_control.py` provides MQTT status and command handling. It starts after each controller loads its model, subscribes to the appropriate command topic, publishes a retained online status every five seconds, and sets an offline last will. The cloud treats online heartbeats older than 20 seconds as unreachable. It does not force status to online when a controller is absent.

| Direction | MQTT topic | Purpose |
|---|---|---|
| Camera to cloud | `perimeter/status/simulated-edge-01/state` | Camera readiness |
| Vibration to cloud | `perimeter/status/vibration-edge-01/state` | Vibration readiness |
| Cloud to camera | `perimeter/camera/+/image` | Dashboard sample, upload or scenario command |
| Cloud to vibration | `perimeter/commands/vibration/scenario` | Paired actuator request |

Control/status uses the IP/MQTT path. Inference results still use Webots -> file bridge -> FLoRA node/radio -> gateway -> FLoRA network server -> application adapter -> MQTT -> cloud storage. Adding command handling does not bypass the radio for results.

## Paired request behavior

1. The dashboard submits `/api/scenario`. The cloud checks fresh readiness for both controllers.
2. It creates one correlation ID, a camera event ID and two MQTT commands.
3. The camera downloads the selected fixture, runs YOLO11n, saves its evidence and emits the requested camera event ID.
4. The vibration controller starts the actual Webots actuator and clears its sample window. It runs the CNN on the next complete 64-sample Accelerometer window and emits that result immediately, regardless of the regular 15-second summary throttle. It does not manufacture an anomaly classification.
5. Both edge events carry separate UUIDs. Their shared correlation ID is stored in the existing host metadata sidecar and joined after radio delivery. The binary radio payload remains 36 bytes.
6. Paired input files use `priority-<UUID>.pkt`; the updated bridge selects them ahead of regular traffic, oldest first within each group.
7. After both radio results arrive and cloud processing completes, `/api/correlations` and the paired-scenario table show the joined record. The camera may also run YOLO11m according to the normal offloading policy.

Requests are deduplicated in each controller's bounded command history. Commands remain queued while Webots is paused; press Play to allow inference and actuator sampling. Several simultaneous paired requests are processed in order at the vibration controller. The camera fixture and physical actuator are coordinated by the request, not by a moving person model in the scene.

## Run after updating

On the configured machine, the unified installed bridge was already updated and rebuilt. Restart the five services to load the controller/cloud changes:

```powershell
.\.venv\Scripts\python.exe .\run_all.py --camera-mode fixtures
```

Hard-refresh the dashboard at http://127.0.0.1:8000 to load the updated JavaScript. Wait for ONLINE, then select Run paired scenario. Allow the radio poll intervals, server reception window and inference time before expecting the paired row; queue acceptance alone is not storage confirmation.

For an existing unified WSL installation, update the bridge and timing before rebuilding. From PowerShell in this project folder, convert the current folder path first:

```powershell
$wslApp = (wsl -d opp_env -- wslpath -a "$PWD").Trim()
wsl -d opp_env -- python3 "$wslApp/flora/update_bridge.py" /home/opp_env/flora-perimeter
wsl -d opp_env -- bash -l "$wslApp/flora/build.sh"
```

Fresh copies created with the current bridge installer already contain the updated header and timing. Paired events now have bounded application-level retries: when a priority input has been consumed and no FLoRA output arrives after 20 seconds, the adapter queues the same UUID/payload for another real radio transmission, up to five total attempts. Delivery acknowledgement here means the adapter observed the FLoRA output and broker publication; it is not a LoRaWAN MAC acknowledgement or a cloud-storage acknowledgement. Ordinary periodic events retain their single-attempt behavior. Radio loss can still exhaust retries; guaranteed delivery is not claimed. Device readiness is separate from radio-delivery success. Inspect the common UUID/correlation logs when a request stays pending.

## Verification

Eight automated tests passed for cloud inference/storage, payload mapping, command deduplication, readiness freshness, paired command publication correlation propagation, bounded retry behavior and retry termination. Live verification checks `/api/status`, submits a real paired request and looks for both distinct UUIDs in the cloud correlation table. The completed live result is recorded below.

The simulator scripts derive the Windows application path from their own location in WSL. This works with the distribution's `/d` drive mount and avoids hardcoded `/mnt/d` queues. The launcher and simulator scripts create empty input queues before polling, so a clean `.runtime` folder is supported.

## Completed live verification on 7 December 2026

The final live dashboard request completed with both controllers ONLINE and correlation ID `45790675-febb-4e3a-bc43-2af3c30cdd50`. Camera event `303c17df3f0c445ab0d9351e38218997` produced final class `person`; vibration event `0910fd076be3427a88092d909be432ac` produced `vibration_anomaly` with confidence 1.0. Both distinct event IDs were observed in FLoRA network delivery logs, MQTT adapter logs and matching local database rows. YOLO11m ran on the camera event. The `/api/correlations` response returned the completed pair. Eight automated tests passed.
