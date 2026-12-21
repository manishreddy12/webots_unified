# Webots edge-inference demo

This project demonstrates a camera and vibration sensor sending compact results through a simulated LoRa network. Webots controllers run YOLO11n on camera images and a small CNN on vibration windows. The local Flask application stores and displays those results; it does not run YOLO11m. The dashboard and database run on the same computer; "cloud" here does not mean an internet-hosted service.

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
  M --> S[Flask cloud; stores edge result]
  Y -. JPEG over HTTP .-> S
  S --> D[SQLite + dashboard]
```

The 36-byte event frame travels through FLoRA. Images and bounding boxes use separate host files and HTTP. Details and sequence diagrams are in [Architecture and data flow](docs/02_ARCHITECTURE.md).

## Inference policy

| Input | Edge | Local cloud |
|---|---|---|
| Camera | YOLO11n at 416 px; final result | Stores and annotates the edge result; no YOLO11m |
| Vibration | 1D CNN; final result | Stores the edge result |

## How to read the docs

Start with [Project overview](docs/01_PROJECT_OVERVIEW.md), then read [Architecture and data flow](docs/02_ARCHITECTURE.md) from its diagram through the numbered queue steps. This is the quickest way to understand what runs in Webots, what crosses FLoRA, and what reaches the cloud.

Next read [Setup and running](docs/03_SETUP_AND_RUN.md), then [Events and cloud](docs/04_EVENTS_AND_CLOUD.md) and [Operations](docs/05_OPERATIONS.md). The FLoRA and radio guides explain simulator internals and limits. For a comparison with the other folders, read their README inference tables and architecture diagrams: this project runs both models at the edge, the cloud project runs camera inference in the cloud, and the unified project selectively offloads camera events.

## Quick start

Prerequisites: Windows, Webots R2025a, Python, WSL 2 with the `opp_env` distribution, OMNeT++ 6.5.0, INET 4.6.0 and FLoRA 1.3.2. See [Setup and running](docs/03_SETUP_AND_RUN.md) for a fresh-machine walkthrough.

From this folder, create the Python environment:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup_environment.ps1
```

Build the dedicated FLoRA copy once:

```powershell
$floraScript = (wsl -d opp_env -- wslpath -a "$PWD\flora\setup_flora.sh").Trim()
wsl -d opp_env -- bash -l $floraScript
```

Each project has its own FLoRA build and queue directory.

Start all services and Webots:

```powershell
.\.venv\Scripts\python.exe .\run_all.py --camera-mode fixtures --auto-vibration
```

Open http://127.0.0.1:8000. Press Ctrl+C in the launcher terminal to stop the services. Run only one of the three variants at a time because they use the same local ports.

## Guides

- [Project overview](docs/01_PROJECT_OVERVIEW.md)
- [Architecture and event transfer](docs/02_ARCHITECTURE.md)
- [Setup and running](docs/03_SETUP_AND_RUN.md)
- [Event format, queues and cloud schema](docs/04_EVENTS_AND_CLOUD.md)
- [Logs and troubleshooting](docs/05_OPERATIONS.md)
- [Validation record and limits](docs/06_VALIDATION.md) and [test results](TEST_RESULTS.md)
- [OMNeT++ and FLoRA](docs/08_OMNETPP_AND_FLORA.md), [radio settings](docs/09_LORAWAN_CONFIGURATION.md), [physical LoRaWAN mapping](docs/10_PHYSICAL_LORAWAN_MAPPING.md)
- [Variant behavior](docs/VARIANT_BEHAVIOR.md)

## Logs and known limits

The launcher writes one log per service under `.runtime/logs/<run-id>/`. Bridge queues and adapter retry state live under `.runtime/bridge/`; the cloud database is `perimeter_events.db`. These are local runtime files and are ignored by Git. See [Operations](docs/05_OPERATIONS.md) for what each log proves.

The radio is simulated, not physical LoRaWAN. FLoRA's installed transmitter has a hardcoded airtime payload length that does not match this 36-byte frame. The vibration model uses synthetic training data. The clocks are not lockstep synchronized. More limits are documented in the radio and validation guides.
