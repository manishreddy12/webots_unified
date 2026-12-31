# Logs and troubleshooting

## Where logs are written

`run_all.py` mirrors each service's output live in the launcher terminal with a service prefix, and saves the unprefixed output to `.runtime/logs/<timestamp>-<run-id>/`. It writes one file per process (`broker.log`, `cloud.log`, `adapter.log`, `flora.log`, `webots.log`) and a `processes.json` file with process IDs. These logs are local and ignored by Git. The launcher prints the log directory at startup and shutdown.

For one event, search the same UUID through these messages:

```text
[webots-edge-1] ...                    camera capture (not detector inference in this variant)
[edge-tx] ... payload_hex=...           controller wrote a compact event
[flora-edge-tx] ... payload_hex=...     FLoRA node took the event
[flora-network-delivered] ...           FLoRA server accepted a radio delivery
[network-rx] ... payload_hex=...        adapter read the delivered frame
[adapter-mqtt-tx] ... payload=...       adapter sent JSON to MQTT broker
[cloud-mqtt-rx] ... payload=...         cloud received MQTT JSON
[cloud-http-rx] ... payload_bytes=...   cloud fetched camera evidence over HTTP
[cloud-inference] model=YOLO11m ...    cloud ran camera inference
[cloud] ...                            cloud processed/stored the event
```

Exact log wording can change. A line saying `edge-tx` or `network-mqtt` is not proof of a database write. Confirm the UUID in `http://127.0.0.1:8000/api/events` or the dashboard. In this variant every delivered camera event should produce cloud inference; vibration should be stored as the edge result.

FLoRA result/scalar files are written in WSL under `/home/opp_env/flora-perimeter-cloud-inference/simulations/results`. They are not the cloud's SQLite database. Gateway and radio activity is in FLoRA's OMNeT++ log; this bridge does not have a separate physical gateway process.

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
| FLoRA starts but input files remain | Confirm this variant's modified FLoRA copy is running and its spool resolves to this folder's `.runtime/bridge`. |
| `opp_env` cannot find the build | Run shell scripts through `bash -l` and complete `flora/setup_flora.sh` first. |
| Port 1883, 8000, 8091 or 1245 is in use | Stop a previous variant. All three use the same ports; do not run together. |
| Camera image fetch fails | Check `adapter.log`, port 8091 and `.runtime/images/<image-id>.jpg`. |
| Event reaches `out` but not the database | Check `adapter.log`, `cloud.log`, MQTT connectivity and the image HTTP request. MQTT broker acknowledgement is not cloud storage acknowledgement. |
| Camera event has no YOLO11m log | In this project every delivered capture is sent to cloud inference. Check the UUID in `adapter.log` and `cloud.log`. |
| A radio transmission has no server-delivery line | Radio loss is possible. Regular events have one attempt; paired-command retries are bounded. |

## Runtime data care

Stop the processes before archiving queue data. Keep `.runtime/bridge`, `.runtime/images` and `.runtime/deliveries.db` together if an event's image evidence must remain resolvable. The cloud DB `perimeter_events.db` is separate. There is no automatic queue/image retention policy. A later run can consume old queue files. Avoid deleting runtime state during a live run.
