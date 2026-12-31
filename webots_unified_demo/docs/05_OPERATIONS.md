# Logs and troubleshooting

## Where logs are written

`run_all.py` mirrors each service's output live in the launcher terminal with a service prefix, and saves the unprefixed output to `.runtime/logs/<timestamp>-<run-id>/`. It writes one log per process (`broker.log`, `cloud.log`, `adapter.log`, `flora.log`, `webots.log`) and a `processes.json` file with process IDs. These logs are local and ignored by Git. The launcher prints the run log directory at startup and shutdown.

Follow a single event UUID through these stages:

```text
[webots-edge-1] ...                    camera controller ran YOLO11n
[edge-tx] ... payload_hex=...           controller wrote a compact event
[flora-edge-tx] ... payload_hex=...     FLoRA node took the event
[flora-network-delivered] ...           FLoRA server accepted a radio delivery
[network-rx] ... payload_hex=...        adapter read the delivered frame
[adapter-mqtt-tx] ... payload=...       adapter sent JSON to MQTT broker
[cloud-mqtt-rx] ... payload=...         cloud received the MQTT JSON
[cloud-http-rx] ... payload_bytes=...   cloud fetched camera evidence over HTTP
[cloud-inference] model=YOLO11m ...    cloud verification for a selected event
[cloud] ...                            cloud processed/stored the event
```

Exact log wording can change. A line saying `edge-tx` or `network-mqtt` is not proof of a database write. Confirm the UUID in `http://127.0.0.1:8000/api/events` or the dashboard. YOLO11m only runs for selected camera events. Vibration results are final from the edge.

FLoRA result/scalar files are written in WSL under `/home/opp_env/flora-perimeter/simulations/results`. They are not the cloud's SQLite database. Gateway and radio activity is in FLoRA's OMNeT++ log; this bridge does not have a separate physical gateway process.

## Inspect the running system

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health
Invoke-RestMethod http://127.0.0.1:8000/api/events
Invoke-RestMethod http://127.0.0.1:8000/api/vibration-events
Get-ChildItem .\.runtime\bridge\in1
Get-ChildItem .\.runtime\bridge\in2
Get-ChildItem .\.runtime\bridge\out
```

The health endpoint reports cloud/MQTT state; it does not prove that Webots or FLoRA delivered an event. Queue files can disappear quickly when consumed. Growing `in1`/`in2` queues suggest FLoRA is stopped or polling more slowly than events are produced. A growing `out` queue suggests the adapter is stopped or cannot publish/process events.

## Common problems

| Symptom | Check |
|---|---|
| Webots cannot import Torch or Ultralytics | Start it through `run_all.py` or `start_webots.ps1`; install requirements in this folder's `.venv`. |
| No camera event | Press Play. Use fixture mode for repeatable events; live mode may not see an object. |
| WSL cannot see queues | Verify the Windows drive is mounted inside `opp_env` at the path used by the scripts. |
| FLoRA starts but input files remain | Confirm the bridge-enabled `/home/opp_env/flora-perimeter` copy is running and its spool resolves to this folder's `.runtime/bridge`. |
| `opp_env` cannot find the build | Run shell scripts through `bash -l` and build the modified FLoRA copy first. |
| Port 1883, 8000, 8091 or 1245 is in use | Stop a previous variant. All three use the same ports; do not run together. |
| Camera image fetch fails | Check `adapter.log`, port 8091 and `.runtime/images/<image-id>.jpg`. |
| Event reaches `out` but not the database | Check `adapter.log`, `cloud.log`, MQTT connectivity and the image HTTP request. MQTT broker acknowledgement is not cloud storage acknowledgement. |
| No YOLO11m log for an event | Normal/confident events can remain at edge. Person/vehicle and low-confidence cases should request cloud verification. |
| Paired scenario is pending | Check that both controller heartbeat logs report ready, Webots is playing, and the shared UUID appears in `flora.log`, `adapter.log` and `cloud.log`. Paired retries are bounded. |
| Dashboard shows a device offline | Controller heartbeats are sent over MQTT and expire after 20 seconds. Check model startup and broker connection. |

## Runtime data care

Stop the processes before archiving queue data. Keep `.runtime/bridge`, `.runtime/images` and `.runtime/deliveries.db` together if an event's image evidence must remain resolvable. The cloud DB `perimeter_events.db` is separate. There is no automatic queue/image retention policy. A later run can consume old queue files. Avoid deleting runtime state during a live run.
