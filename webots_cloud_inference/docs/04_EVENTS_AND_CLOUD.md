# Events and cloud data

## Compact event sent through FLoRA

`event_bridge.py` packs each radio event using network-order format `!BB16sQBBff`. Its total size is 36 bytes. The `.pkt` file stores this binary frame as 72 hexadecimal characters for the shared-file handoff.

| Field | Size | Meaning |
|---|---:|---|
| Version | 1 byte | Currently 1 |
| Device | 1 byte | 1 = camera, 2 = vibration |
| Event ID | 16 bytes | UUID, shown as 32 hex characters |
| Timestamp | 8 bytes | UTC milliseconds since Unix epoch |
| Category | 1 byte | Encoded result category |
| Confidence | 1 byte | Probability scaled to 0–255 |
| RMS | 4 bytes | Float32 acceleration summary in m/s²; zero for camera |
| Peak | 4 bytes | Float32 absolute acceleration peak in m/s²; zero for camera |

The category table is: 0 normal, 1 person, 2 vehicle, 3 animal, 4 combination, 5 vibration_anomaly and 6 camera_capture. For this version camera uses camera_capture with confidence zero because inference has not happened yet. Detection boxes and JPEG bytes are kept out of the radio payload.

The simulated application chunk length is 36 bytes. The installed FLoRA `LoRaTransmitter` airtime calculation instead has hardcoded node/gateway payload lengths of 20 and 15 bytes. Delivery tests remain useful, but payload-dependent airtime, duty-cycle and energy results are not reliable until that model is corrected and checked.

## Files and ownership

Bridge queues are under this project's `.runtime/bridge` unless `PERIMETER_SPOOL` overrides the spool. Images and the adapter ledger are stored separately:

| File or directory | Written by | Read by | Purpose |
|---|---|---|---|
| `.runtime/bridge/in1/<id>.pkt` | Camera controller | FLoRA node 0 | Camera event waiting for radio transmission |
| `.runtime/bridge/in2/<id>.pkt` | Vibration controller | FLoRA node 1 | Vibration event waiting for radio transmission |
| `.runtime/bridge/metadata/<id>.json` | Controller | Python adapter | Image ID, boxes, zone and other host-only values |
| `.runtime/images/<image-id>.jpg` | Camera controller | Adapter HTTP service/cloud | Camera evidence; separate from LoRa |
| `.runtime/bridge/out/<id>.pkt` | FLoRA network-server hook | Python adapter | Event that completed the modeled radio/server path |
| `.runtime/deliveries.db` | Python adapter | Python adapter | UUID ledger for already published MQTT events |

Writers rename temporary files to `.pkt` so readers do not see partially written events. FLoRA removes an input file when it takes it for transmission. A radio loss therefore loses a regular event; regular events are not automatically retried. Paired commands use priority files and bounded retry state. MQTT QoS 1 means the broker received a publication; it does not prove that Flask stored the event. A matching cloud database row is stronger confirmation.

Transport logs are printed live and included in `adapter.log`, `flora.log`, `cloud.log`, and `webots.log` under each `.runtime/logs/<run-id>/` directory. `[edge-tx]` records the 36-byte frame as hex plus decoded fields. `[flora-edge-tx]` and `[flora-network-delivered]` record the same simulated LoRa application payload. `[network-rx]` records the FLoRA output frame. `[adapter-mqtt-tx]` and `[cloud-mqtt-rx]` record the complete MQTT JSON, topic, QoS, and UTF-8 payload byte count. `[cloud-http-rx]` records image fetch status and response body size.

The `packet=1` field counts one application frame or MQTT publish, not TCP segments or physical link frames. The 36-byte radio frame excludes host-side image metadata; image evidence is served separately over HTTP. Rebuild each bridge-enabled FLoRA copy after applying `flora/install_bridge.py` changes. Use a packet capture and state link overhead/retransmission assumptions for wire-level SCI packet counts.

## MQTT and cloud payload

The adapter publishes camera events to `perimeter/edge/simulated-edge-01/result` and vibration events to `perimeter/edge/vibration-edge-01/result`. The broker listens on TCP 1883. The cloud subscribes to `perimeter/edge/+/result`.

Camera results carry an `event_id`, `camera_event` image URL/source/zone, `edge_result` summary/detections/latency and an `offload` location/reason. For this variant the controller emits a pending camera capture. The cloud fetches the image from the adapter's HTTP server (default port 8091), runs YOLO11m at 640 px and stores the final result for every delivered camera event. The image and boxes are host-side evidence, not LoRa fields.

Vibration results carry the event ID, class, confidence, RMS and peak converted from m/s² to g, latency, CNN metadata and sample rate. The adapter divides acceleration by 9.80665. The cloud stores the edge result as final.

The frame timestamp is decoded by the adapter, but the current cloud schema mainly records its own receipt time; it does not persist the original radio timestamp as a separate event field.

## Local storage and dashboard

`perimeter_events.db` is the cloud database. `events` stores camera summaries, bounding boxes, offload decision, latency and image/annotation fields. `vibration_events` stores vibration classifications and related values. The adapter's separate `.runtime/deliveries.db` is a publication ledger, not the dashboard database. The cloud API exposes `/api/events`, `/api/vibration-events` and `/api/health`; see `cloud/app.py` for the full API contract.

Both databases and all spool data are local and ignored by Git. Tests use temporary databases and do not clear the application database. Resetting dashboard history does not clean bridge files, image files or the adapter ledger.

## Dashboard commands

Readiness heartbeats and supported dashboard commands use MQTT directly between the cloud and Webots controllers. They are control messages and do not go through the FLoRA radio. Inference results continue through FLoRA before they reach the cloud. Paired requests correlate one camera event and one vibration event; each event has its own UUID. The retry and correlation behavior is recorded in [TEST_RESULTS.md](../TEST_RESULTS.md).
