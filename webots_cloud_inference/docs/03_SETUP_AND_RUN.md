# Setup and running

## Prerequisites

- Windows with Python and Webots R2025a.
- WSL 2 with the `opp_env` distribution.
- In `opp_env`: OMNeT++ 6.5.0, INET 4.6.0 and FLoRA 1.3.2 (the bridge installer targets this FLoRA version).
- Enough free disk space for this folder's Python environment, model checkpoint and FLoRA build.

The three project folders are independent applications and have separate Python environments, queues and FLoRA build targets. They use the same local ports, so only run one at a time.

## First-time setup

Open PowerShell in this folder. Create the Python environment and install the declared project requirements:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup_environment.ps1
```

Make sure this project folder is visible inside `opp_env`. Then use `wslpath` to convert the Windows path to `flora/setup_flora.sh`, and run the resulting WSL path. From this folder in PowerShell:

```powershell
$floraScript = (wsl -d opp_env -- wslpath -a "$PWD\flora\setup_flora.sh").Trim()
wsl -d opp_env -- bash -l $floraScript
```

The setup script creates `/home/opp_env/flora-perimeter-cloud-inference` from `/home/opp_env/flora-1.3.2`, applies this project's bridge changes and builds the modified copy. It refuses to overwrite an existing target. If `/d` is not mounted in `opp_env`, mount the drive first and confirm that the resulting WSL path is accessible.

## Start all services

From this application folder:

```powershell
.\.venv\Scripts\python.exe .\run_all.py --camera-mode fixtures --auto-vibration
```

The launcher starts broker, cloud, adapter, FLoRA and Webots in readiness order. It writes service logs under `.runtime/logs/<run-id>/`. Open http://127.0.0.1:8000. Press Ctrl+C in the launcher terminal to shut down the processes it started.

Camera modes: `fixtures` cycles saved images; `live` analyzes the Webots camera; `manual` waits for key presses. Fixture mode does not move objects in the Webots scene. Add `--check` to check local prerequisites without starting services. Add `--duration 60` to stop 60 seconds after readiness.

## Manual five-terminal workflow

The launcher is recommended for ordinary runs. For diagnosis, start the same components manually from five PowerShell terminals in this folder:

1. Broker: `.\.venv\Scripts\python.exe -m broker.app`
2. Cloud: `.\.venv\Scripts\python.exe -m cloud.app`
3. Adapter: `.\.venv\Scripts\python.exe .\cloud_adapter.py`
4. FLoRA: in that terminal, convert the path to this folder's `flora/run.sh` and start it:

   ```powershell
   $floraRun = (wsl -d opp_env -- wslpath -a "$PWD\flora\run.sh").Trim()
   wsl -d opp_env -- bash -l $floraRun
   ```

5. Webots: `.\start_webots.ps1 -CameraMode fixtures`.

Use Ctrl+C in each terminal to stop it. Do not start a second project variant on the same ports. For the service roles, queue files and log interpretation, see [Architecture](02_ARCHITECTURE.md), [Events and cloud](04_EVENTS_AND_CLOUD.md) and [Operations](05_OPERATIONS.md).

## Fresh-install limits

The setup script installs Windows Python packages. Webots, WSL, OMNeT++, INET and FLoRA are external prerequisites. Paths to INET and OMNeT++ are defined in the FLoRA scripts and may need adjustment for a different installation. The local database is created on first cloud start; database contents are not part of setup.
