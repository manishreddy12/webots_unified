# Unified Webots perimeter-security demo

This project combines edge camera and vibration inference with a simulated LoRa path and a local dashboard. Webots controllers run YOLO11n on camera images and a small CNN on vibration windows. FLoRA simulates transmission through end-device nodes, a radio medium, gateway and network server. The Flask application can verify selected camera results with YOLO11m, then records and displays the results.

"Cloud" means the Flask application on the same computer; it is not an internet-hosted service. The LoRa link is simulated; the project does not include physical radio hardware or a production LoRaWAN server.

## Data path

```mermaid
flowchart LR
  W[Webots camera] --> Y[Edge YOLO11n]
  A[Webots accelerometer] --> V[Edge vibration CNN]
  Y --> Q[Shared event files]
  V --> Q
  Q --> F[FLoRA node, radio, gateway and network server]
  F --> O[Delivered event file]
  O --> P[Python adapter]
  P --> M[MQTT broker]
  M --> S[Flask cloud]
  Y -. JPEG over HTTP .-> S
  S -->|selected camera events| L[YOLO11m]
  S --> D[SQLite + dashboard]
  L --> D
```

Only compact 36-byte event frames go through FLoRA. Camera images and detection boxes use separate host files and HTTP. See [Architecture and data flow](docs/02_ARCHITECTURE.md) for the complete process diagram and explanation of each queue.

## Inference policy

| Input | Edge | Local cloud |
|---|---|---|
| Camera | YOLO11n at 416 px | YOLO11m at 640 px for person/vehicle summaries and low-confidence detections; other results stay at edge |
| Vibration | 1D CNN on 64-sample windows | Stores the edge classification |

## How to read the docs

Start with [Project overview](docs/01_PROJECT_OVERVIEW.md), then read [Architecture and data flow](docs/02_ARCHITECTURE.md) from its diagrams through the numbered queue steps. This explains the two paths: compact results pass through FLoRA, while images and controller commands use separate HTTP/MQTT paths.

Next read [Setup and running](docs/03_SETUP_AND_RUN.md), [Events and cloud](docs/04_EVENTS_AND_CLOUD.md), then [Operations](docs/05_OPERATIONS.md). Use [Dashboard controls](docs/11_DASHBOARD_CONTROL.md) for readiness and paired commands, and the FLoRA/radio guides for simulator details. To compare this architecture with the other project folders, read their README inference tables and architecture diagrams.

## Quick start

Prerequisites: Windows, Webots R2025a, Python, WSL 2 with the `opp_env` distribution, OMNeT++ 6.5.0, INET 4.6.0 and FLoRA 1.3.2. See [Setup and running](docs/03_SETUP_AND_RUN.md) for fresh-machine setup and the five-terminal alternative.

From this folder, create the Python environment:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup_environment.ps1
```

After WSL and the simulator dependencies are installed, prepare this project's modified FLoRA copy once. Then start all five services and Webots:

```powershell
.\.venv\Scripts\python.exe .\run_all.py --camera-mode fixtures --auto-vibration
```

Open http://127.0.0.1:8000. Press Ctrl+C in the launcher terminal to stop the services. Use `--camera-mode live` for Webots camera frames or `manual` for keyboard-triggered captures. Fixture mode cycles offline images; it does not move scene objects. Use `--check` for local preflight checks or `--duration 60` for a bounded run.

## Guides

- [Project overview](docs/01_PROJECT_OVERVIEW.md)
- [Architecture and event transfer](docs/02_ARCHITECTURE.md)
- [Setup and running](docs/03_SETUP_AND_RUN.md)
- [Event format, queues and cloud schema](docs/04_EVENTS_AND_CLOUD.md)
- [Logs and troubleshooting](docs/05_OPERATIONS.md)
- [Validation and limitations](docs/06_VALIDATION.md)
- [Dashboard controls and paired scenarios](docs/11_DASHBOARD_CONTROL.md)
- [Development entry points](docs/07_DEVELOPMENT.md)
- [OMNeT++ and FLoRA](docs/08_OMNETPP_AND_FLORA.md), [radio settings](docs/09_LORAWAN_CONFIGURATION.md), [physical LoRaWAN mapping](docs/10_PHYSICAL_LORAWAN_MAPPING.md)

## Logs and known limits

The launcher writes one log per service under `.runtime/logs/<run-id>/`. Bridge queues and adapter retry state live under `.runtime/bridge/`; the cloud database is `perimeter_events.db`. These are local runtime files and are ignored by Git. See [Operations](docs/05_OPERATIONS.md) for what each log proves.

The radio is simulated, not physical LoRaWAN. FLoRA's installed transmitter has a hardcoded airtime payload length that does not match this 36-byte frame. The vibration model uses synthetic training data. Webots and FLoRA are not lockstep synchronized. The remaining limits and validation scope are in [Validation](docs/06_VALIDATION.md) and [Radio configuration](docs/09_LORAWAN_CONFIGURATION.md).
