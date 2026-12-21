# Setup and running

## Prerequisites

- Windows, Python and Webots R2025a.
- WSL 2 with the `opp_env` distribution.
- In `opp_env`: OMNeT++ 6.5.0, INET 4.6.0 and FLoRA 1.3.2. The bridge setup targets this FLoRA version.
- Internet access for the first Python environment setup and enough disk space for model files and the FLoRA build.

This application has its own models, Python environment, queues, database and logs. Webots, WSL and the simulator dependencies are installed separately. The paths to OMNeT++ and INET are set in `flora/build.sh` and `flora/run.sh`; update those scripts if your installation uses different locations.

## First-time setup

Open PowerShell in `webots_unified_demo` and create the local Python environment:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup_environment.ps1
```

Make sure the project drive is mounted inside `opp_env`. The example below converts the current project path to its WSL path, creates a bridge-enabled copy of the stock FLoRA source, then builds it. The target `/home/opp_env/flora-perimeter` must not already exist; the installer will not overwrite an existing copy.

```powershell
$wslApp = (wsl -d opp_env -- wslpath -a "$PWD").Trim()
wsl -d opp_env -- python3 "$wslApp/flora/install_bridge.py" `
  /home/opp_env/flora-1.3.2 `
  /home/opp_env/flora-perimeter `
  "$wslApp/.runtime/bridge"
wsl -d opp_env -- bash -l "$wslApp/flora/build.sh"
```

If WSL cannot see the project path, confirm the drive mount inside `opp_env`. The installed stock example does not contain this project's input/output bridge hooks; the integrated demo must use `/home/opp_env/flora-perimeter`.

## Start the complete application

From the project folder:

```powershell
.\.venv\Scripts\python.exe .\run_all.py --camera-mode fixtures --auto-vibration
```

The launcher checks local files, dependencies and ports 1883, 8000, 8091 and 1245. It starts the broker, cloud, adapter and FLoRA, waits for each to become ready, then opens Webots and waits for both controllers. First startup can take several minutes while WSL initializes. Readiness means the processes started; it does not prove a new event has reached the database.

Open http://127.0.0.1:8000. Press Ctrl+C in the launcher terminal to stop the processes it started. The launcher writes service logs and process IDs under `.runtime/logs/<run-id>/`. It stops its own process group and does not shut down the whole WSL distribution.

Useful options:

```powershell
# Check local prerequisites without starting services
.\.venv\Scripts\python.exe .\run_all.py --check

# Use the live Webots camera
.\.venv\Scripts\python.exe .\run_all.py --camera-mode live

# Use keyboard-triggered camera captures
.\.venv\Scripts\python.exe .\run_all.py --camera-mode manual

# End the run 60 seconds after readiness
.\.venv\Scripts\python.exe .\run_all.py --camera-mode fixtures --duration 60
```

Fixture mode cycles offline images; it does not move scene objects. Live mode analyzes the current camera view and does not create pedestrians or vehicles. In the Webots window, keys 1-5 select fixtures, C captures a live camera frame and V stimulates the vibration actuator. Keyboard controls need focus in the simulation window.

## Manual five-terminal workflow

Use this to diagnose startup or inspect a specific process. Open five PowerShell terminals in this folder:

1. Broker: `.\.venv\Scripts\python.exe -m broker.app`
2. Cloud: `.\.venv\Scripts\python.exe -m cloud.app`
3. Adapter: `.\.venv\Scripts\python.exe .\cloud_adapter.py`
4. FLoRA:

   ```powershell
   $floraRun = (wsl -d opp_env -- wslpath -a "$PWD\flora\run.sh").Trim()
   wsl -d opp_env -- bash -l $floraRun
   ```

5. Webots: `.\start_webots.ps1 -CameraMode fixtures`.

Use Ctrl+C in each terminal to stop it. Do not run another project variant at the same time; all three use the same local ports. A running Webots window should be closed before restarting if the controller port remains occupied.

## Troubleshooting and data

If a service fails, inspect its log in `.runtime/logs/<run-id>/`. `flora.log` shows simulator startup and radio/network-server activity; `adapter.log` shows output queue reads and MQTT publication; `cloud.log` shows inference and storage. The `in1`/`in2` queues are inputs to FLoRA, while `out` contains network-server deliveries. See [Architecture](02_ARCHITECTURE.md), [Events and cloud](04_EVENTS_AND_CLOUD.md) and [Operations](05_OPERATIONS.md) for the full data path and what each log proves.

Queues, images, adapter ledger and the cloud database persist across runs. A later run can encounter pending queue files from an earlier run. The dashboard reset action affects cloud event records only; it does not clear bridge state. Follow [Operations](05_OPERATIONS.md) before archiving or cleaning runtime files.
