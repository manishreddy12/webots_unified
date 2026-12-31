# Events and cloud

## Radio payload

`event_bridge.py` defines a 36-byte network-order binary struct, `!BB16sQBBff`.

| Field | Bytes | Meaning |
|---|---:|---|
| Version | 1 | Currently 1 |
| Device | 1 | 1 for camera; 2 for vibration |
| Event UUID | 16 | Unique event identity, displayed as 32 hexadecimal characters |
| Timestamp | 8 | Host UTC milliseconds since Unix epoch |
| Category | 1 | Index into the category table |
| Confidence | 1 | Rounded probability multiplied by 255 |
| RMS | 4 | Float32 acceleration summary in m/s²; zero for camera |
| Peak | 4 | Float32 absolute peak acceleration in m/s²; zero for camera |

Category indices are 0 normal, 1 person, 2 vehicle, 3 animal, 4 combination, 5 vibration_anomaly. Camera inference preserves the mixed-category label on radio, while the application adapter applies vehicle/person priority when building the cloud summary.

The bridge stores the 36 bytes as 72 hex characters in a `.pkt` file. FLoRA keeps that hex in a simulation message field and sets the simulated application chunk length to 36 bytes. Hex file size is not an RF payload length. The application chunk is set to 36 bytes, but the installed LoRaTransmitter hardcodes 20-byte node and 15-byte gateway payload values in its airtime formula. Payload-sensitive airtime and duty-cycle studies require correcting and validating that model first.

## Files crossing the boundary

All paths below are under `webots_unified_demo/.runtime` unless `PERIMETER_SPOOL` overrides the bridge directory.

| Path | Producer and consumer |
|---|---|
| `bridge/in1/<UUID>.pkt` | Camera emits; FLoRA node 0 consumes |
| `bridge/in2/<UUID>.pkt` | Vibration emits; FLoRA node 1 consumes |
| `bridge/metadata/<UUID>.json` | Edge emits; Python adapter joins after radio delivery |
| `bridge/out/<UUID>.pkt` | FLoRA NetworkServerApp exports; Python adapter consumes |
| `images/<image UUID>.jpg` | Camera writes; adapter HTTP server exposes |
| `deliveries.db` | Adapter records acknowledged MQTT publications |

Input and output packet producers write temporary files and rename them to `.pkt`. The FLoRA input reader consumes one available packet at each node's poll; paired priority packets are selected before periodic traffic, with oldest-file order within each group (updated bridge build required). It removes the input before radio transmission. Regular events are single-attempt. Paired events retain retry state under `bridge/pending` and are requeued after 20 seconds without observed delivery, for up to five total attempts. Exhausted state is preserved as `.failed`. Each attempt traverses the simulated radio again with the same application UUID. Metadata and images persist separately.

The adapter suppresses routine duplicate UUID publications using its SQLite ledger. MQTT QoS 1 acknowledges broker receipt; it is not an acknowledgement that Flask stored the event. Image-fetch or cloud-processing failures after publication do not currently trigger application-level retry. A crash between publication and ledger commit can still produce duplicates.

## Transport logging for SCI work

The unified demo prints one trace record per application event boundary:

| Log prefix | Boundary and logged data |
|---|---|
| `[edge-tx]` | Edge to local FLoRA input spool: protocol label, one application frame, 36-byte binary frame as hex, decoded fields, and metadata sidecar byte count. The sidecar itself is not radio payload. |
| `[flora-edge-tx]` | FLoRA node application send: simulated LoRa application payload size (36 bytes) and hex. |
| `[flora-network-delivered]` | FLoRA network-server application delivery: same payload size and hex, after simulated radio delivery. |
| `[network-rx]` | Python adapter reads the network-server output frame and its 36-byte size. |
| `[adapter-mqtt-tx]` | Adapter to MQTT broker: MQTT 3.1.1 over TCP, topic, QoS 1, compact JSON byte count and complete JSON payload. |
| `[cloud-mqtt-rx]` | Cloud subscriber receives the MQTT application message: topic, QoS, retained flag, byte count and complete JSON payload. |
| `[cloud-http-rx]` | Cloud fetches the camera image URL over HTTP: status and response body byte count. Image bytes are not printed. |

`packet=1` means one application frame or MQTT publish message at that log point. It does not count TCP segments, Ethernet/Wi-Fi frames, LoRa PHY symbols, retransmissions below the application layer, or MQTT control packets. FLoRA logs are emitted by hooks created through `flora/install_bridge.py`; regenerate and rebuild the isolated FLoRA copy to pick up changes. The current simulated frame byte count is an application chunk size, not proof of a physical LoRa packet size. For SCI calculations based on actual network packet counts or wire bytes, capture the relevant interfaces (and report capture point, link-layer overhead, retransmission treatment, and simulator assumptions) alongside these application logs.

## Cloud interface

The adapter publishes camera results to `perimeter/edge/simulated-edge-01/result` and vibration results to `perimeter/edge/vibration-edge-01/result`. The local broker uses TCP port 1883. The cloud subscribes to `perimeter/edge/+/result` and handles both result types.

Camera messages contain `event_id`, `camera_event` with image URL/source/zone, `edge_result` with summary/detections/latency, and `offload` with location/reason. Camera image references point to the adapter's HTTP service, normally `http://127.0.0.1:8091/<image UUID>.jpg`. Bounding boxes are joined from the host metadata sidecar. Their availability depends on the shared host filesystem; they did not travel over LoRa.

Vibration messages contain `event_type=vibration`, identity, class, confidence, RMS/peak in g, latency, model name/parameter count, sample rate, window size and resource profile. The adapter divides acceleration by 9.80665 to convert m/s² to g. Newly generated metadata records actual inference latency, sample rate and parameter count (482 for this model). Legacy events without metadata use defaults. Original event timestamps are present in decoded radio data; the current cloud schema primarily records its own receipt time and does not persist that radio timestamp as a separate field.

## Model and offloading behavior

YOLO11n uses CPU inference at image size 416 and confidence threshold 0.25 in Webots' camera controller. It retains person, car, motorcycle, bus, truck and the configured animal classes. The CNN uses centered z-axis acceleration windows with 64 samples, giving about 31.25 Hz at the 32 ms world step. It predicts normal or vibration_anomaly.

The application adapter selects cloud verification for person/vehicle summaries and for detections whose highest confidence is below 0.50. Mixed detections prioritize vehicle, then person. A mixed label without usable sidecar boxes also requests cloud verification. Other results are accepted at the edge.

The existing cloud executes YOLO11m at image size 640 only when `selected_location` is `cloud`. It loads the image over HTTP, filters detections, annotates results and stores the event. Accepted edge results are also annotated and stored without rerunning YOLO11m. RGB alerts follow final summary person/vehicle; vibration alerts follow vibration_anomaly. This is a fixed heuristic, not a measured energy/carbon optimizer.

## Local persistence and dashboard

The independent application database is `webots_unified_demo/perimeter_events.db`. `events` holds camera summaries, boxes, offload reason/location, inference latencies, image references and a Base64 annotated JPEG. `vibration_events` holds CNN summaries, confidence, acceleration, model/runtime metadata and alert state. The dashboard and `/api/events`, `/api/vibration-events` expose stored results; inspect the local cloud code for the full routes.

The separate `webots_unified_demo/.runtime/deliveries.db` contains only adapter publication records and is not the dashboard database. Tests use temporary databases and do not clear the local records.

The unified controllers now consume the dashboard's MQTT camera/scenario commands. Sample runs and uploads execute camera inference in Webots, and paired requests also stimulate the vibration actuator. Controllers publish status heartbeats after loading their models; the cloud expires online statuses after 20 seconds without a heartbeat. Results still travel through FLoRA before MQTT publication to the cloud. See [Dashboard controls](11_DASHBOARD_CONTROL.md).
