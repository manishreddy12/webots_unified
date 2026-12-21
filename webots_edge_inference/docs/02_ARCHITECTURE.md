# Architecture and data flow

## One event from sensor to dashboard

The diagram shows the camera and vibration result paths. “Cloud” is the local Flask service. FLoRA simulates the wireless and network-server stages; the shared files connect Windows processes to FLoRA running in WSL.

```mermaid
flowchart LR
  subgraph Win[Windows: this project]
    Cam[Webots camera] --> YOLO[Camera controller runs YOLO11n]
    Acc[Webots accelerometer] --> CNN[Vibration controller runs 1D CNN]
    YOLO --> Image[(.runtime/images JPEG)]
    YOLO --> In1[bridge/in1 event file]
    CNN --> In2[bridge/in2 event file]
    In1 -. matching UUID metadata .-> Meta[(bridge/metadata JSON)]
    In2 -. matching UUID metadata .-> Meta
    Out[bridge/out delivery file] --> Adapter[Python application adapter]
    Meta --> Adapter
    Image --> HTTP[Image HTTP server :8091]
    Adapter --> MQTT[MQTT broker :1883]
    MQTT --> Cloud[Flask cloud :8000; no YOLO11m]
    HTTP --> Cloud
    Cloud --> DB[(SQLite database)] --> UI[Dashboard]
  end
  subgraph WSL[WSL: OMNeT++ with INET and FLoRA]
    Node[FLoRA end-device nodes] --> Radio[Simulated LoRa radio]
    Radio --> Gateway[FLoRA gateway]
    Gateway --> NS[FLoRA network server]
  end
  In1 --> Node
  In2 --> Node
  NS --> Out
```

The camera controller runs YOLO11n before it creates a compact event. The vibration controller runs the CNN on an accelerometer window. Each result frame goes through the same FLoRA path. Camera JPEGs are stored separately and fetched by the local cloud over HTTP; they are not sent over the simulated radio. The cloud stores and annotates edge results without running YOLO11m.

## The FLoRA handoff, step by step

1. A Webots controller calls `event_bridge.emit`. It creates a versioned 36-byte event frame, encodes it as 72 hexadecimal characters and writes a temporary file under `.runtime/bridge/in1` (camera) or `in2` (vibration). It renames the temporary file to `.pkt` so the reader does not see a partial event.
2. The controller also writes JSON metadata under `.runtime/bridge/metadata/<event-id>.json`. Camera JPEGs are stored under `.runtime/images`; image bytes and detection boxes are not placed in the radio frame.
3. The modified FLoRA `SimpleLoRaApp` polls the matching input directory. It removes one packet, copies its encoded frame into the FLoRA application message and sets the application chunk length to 36 bytes.
4. FLoRA/OMNeT++ models node transmission, radio propagation/reception, gateway forwarding and network-server processing. A node input file is not proof of a radio delivery.
5. After the network server accepts a delivered packet, the bridge hook writes the frame atomically to `.runtime/bridge/out/<event-id>.pkt`.
6. `cloud_adapter.py` reads only `out`, decodes the frame and joins its JSON sidecar. It publishes the existing cloud JSON schema over MQTT. It does not bypass the FLoRA radio by copying `in1` or `in2` directly to the cloud.
7. The Flask app processes the MQTT message, fetches camera evidence from the adapter's HTTP service if needed, writes SQLite records and updates the dashboard.

```mermaid
sequenceDiagram
  participant W as Webots controller
  participant Q as Shared queue on Windows drive
  participant F as FLoRA node/radio/gateway/server in WSL
  participant A as Python adapter
  participant B as MQTT broker
  participant C as Flask cloud
  W->>Q: .pkt frame + UUID metadata (+ camera JPEG)
  F->>Q: poll in1/in2 and consume one frame
  F->>F: simulate radio and network-server delivery
  F->>Q: atomically write delivered frame to out/
  A->>Q: read out/ and join metadata by UUID
  A->>B: publish result JSON (QoS 1)
  B->>C: deliver result
  C->>A: HTTP GET camera JPEG when required
  C->>C: store final edge classification
```

## Processes and responsibilities

| Process or component | Where it runs | Responsibility |
|---|---|---|
| Webots and its controllers | Windows | Simulate sensors and run YOLO11n or vibration inference |
| `run_all.py` | Windows | Starts services in dependency order, writes per-process logs, waits for readiness and stops its process group |
| MQTT broker | Windows, port 1883 | Delivers application messages between adapter, cloud and controller command/status handlers |
| Flask cloud | Windows, port 8000 | Stores edge results and serves the dashboard/API; it does not load YOLO11m |
| Application adapter | Windows; MQTT plus image HTTP on port 8091 | Reads FLoRA server output, joins sidecar data and publishes cloud events |
| OMNeT++ | WSL | Runs the discrete-event simulation and real-time scheduler |
| INET | WSL, inside OMNeT++ | Provides simulated network components for the FLoRA gateway/server backhaul |
| FLoRA | WSL, inside OMNeT++ | Models end devices, LoRa medium, gateway and network-server processing |
| Bridge hooks | Compiled into this project's FLoRA copy | Read `in1`/`in2` and write only accepted server deliveries to `out` |

## Dashboard commands and readiness

Controller status and dashboard commands use a separate direct MQTT path. Controllers publish readiness heartbeats after loading their models; the dashboard can send supported camera or paired-scenario commands to the controllers. Those control messages do not pass through FLoRA. Camera and vibration inference results still use the event-file, FLoRA and output-file path described above. See `edge_control.py` for runtime topics.

## Files, acknowledgements and timing

Bridge paths are relative to `.runtime/bridge`, unless `PERIMETER_SPOOL` overrides the location: `in1` and `in2` are input queues; `metadata` contains host-only details; `out` contains server-accepted deliveries. `pending` and `.failed` are used only for paired-event retry state. See [Events and cloud](04_EVENTS_AND_CLOUD.md) for the frame fields and retry limits.

The adapter's `.runtime/deliveries.db` ledger suppresses repeat MQTT publications for UUIDs already published. MQTT QoS 1 confirms broker receipt, not cloud database storage. Regular uplinks are single-attempt. Paired requests can be retried up to five times, with each attempt traversing FLoRA again. A matching database row or cloud log is stronger evidence than a transmission or MQTT log.

Webots uses a 32 ms basic step. FLoRA's real-time scheduler does not synchronize each step with Webots. Queues can accumulate backlog, and an input file does not mean the event is already stored. This prototype does not emulate Jetson timing/power or implement a full physical LoRaWAN deployment. See [Radio configuration](09_LORAWAN_CONFIGURATION.md) for the hardcoded airtime payload limitation.
