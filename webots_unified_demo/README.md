# Unified perimeter security demo

Two Webots edge controllers run camera and vibration inference. Compact events pass through FLoRA's simulated LoRa radio network and network server, then a Python adapter sends MQTT results to the existing Flask cloud. The dashboard runs at http://127.0.0.1:8000.

The main path has been demonstrated with camera and vibration events stored in the cloud database. Real YOLO11m verification was tested separately after restoring the original offloading policy. This is a functional research prototype; the remaining validation limits are recorded below.

## Read the documentation

| Guide | Purpose |
|---|---|
| [Project overview](prev_files/01_PROJECT_OVERVIEW.md) | Start here: purpose, vocabulary, folder map and current capabilities |
| [Architecture](prev_files/02_ARCHITECTURE.md) | Component ownership, simulator boundaries and complete data path |
| [Setup and running](prev_files/03_SETUP_AND_RUN.md) | Prerequisites, installation, five process startup sequence and shutdown |
| [Events and cloud](prev_files/04_EVENTS_AND_CLOUD.md) | Radio format, sidecar data, MQTT, models and databases |
| [Operations and troubleshooting](prev_files/05_OPERATIONS.md) | Logs, diagnosis, queues and presentation workflow |
| [Validation and limitations](prev_files/06_VALIDATION.md) | What passed, what each check proves and what is still unverified |
| [Dashboard controls](prev_files/11_DASHBOARD_CONTROL.md) | Device readiness, paired scenarios and result correlation |
| [Development roadmap](prev_files/07_DEVELOPMENT.md) | Code entry points and remaining work |
| [OMNeT++ and FLoRA](prev_files/08_OMNETPP_AND_FLORA.md) | Engine, modules, bridge hooks, build and recording |
| [Radio configuration](prev_files/09_LORAWAN_CONFIGURATION.md) | Inspected SF, power, bandwidth, ADR, propagation and limitations |
| [Physical LoRaWAN mapping](prev_files/10_PHYSICAL_LORAWAN_MAPPING.md) | Hardware correspondence and configuration checklist |

The documentation directory is named `prev_files`; it contains the current numbered guides as well as a separate historical `archive`.

Read guides 1–3 first. Use guides 4–7 when inspecting behavior or developing the project. Documents describe the checked-in implementation as of 6 December 2026. Paths and shell scripts currently target this Windows/WSL machine.

## Run the complete application

From `webots_unified_demo`, start all five services with one command:

```powershell
.\.venv\Scripts\python.exe .\run_all.py --camera-mode fixtures --auto-vibration
```

The launcher waits for readiness, opens Webots and prints the dashboard URL. Open http://127.0.0.1:8000. Press Ctrl+C in the launcher terminal to stop the run. Service logs are saved in `.runtime/logs/<run>/`.

Use `--camera-mode live` for actual Webots frames or `--camera-mode manual` for hotkeys only. Fixture mode cycles offline images; it does not move scene objects. For local preflight checks use `--check`. For a bounded run add `--duration 60` (seconds after all five services become ready).

Prerequisites and the alternative five-terminal sequence are in [Setup and running](prev_files/03_SETUP_AND_RUN.md).

## Standalone application

This repository contains its own broker, cloud application, templates/static assets, configuration, three model checkpoints, tests and Python dependency manifest. It no longer reads source, models, environments or databases from another project folder. The cloud creates `perimeter_events.db` here on first startup. Historical records from the older project are not copied.

The local `.venv` is ignored by Git. On a fresh clone, install a compatible Python runtime and run `powershell -ExecutionPolicy Bypass -File .\setup_environment.ps1`, then use the launcher command above. Webots and the WSL OMNeT++/INET/FLoRA installation remain external software dependencies. Current FLoRA scripts still contain this machine's absolute project paths.

[Archived plans and verification notes](prev_files/archive/) preserve earlier decisions and test records. Their proposed Webots radio gateway and separate Python network server are historical alternatives; use the current architecture and run guide above.
