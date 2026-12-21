# Setup and running

## Prerequisites

The configured machine uses Windows, Webots R2025a and WSL 2 with an `opp_env` distribution. FLoRA 1.3.2, INET 4.6.0 and OMNeT++ 6.5.0 are installed under `/home/opp_env`. Docker Desktop is not used by this pipeline.

The standalone application is at `D:\IIITB\Sems\20CrdProject\Perimeter_Sec\webots_unified_demo`. It contains its own services, models and database and uses a local `.venv`. The run/smoke scripts derive the application directory from their own location. If relocating the simulator installation, update the model/INET paths in the FLoRA scripts. `run_all.py` supports `WEBOTS_HOME`; otherwise Webots is found under Program Files.

Open PowerShell in the application folder:

```powershell
Set-Location D:\IIITB\Sems\20CrdProject\Perimeter_Sec\webots_unified_demo
```

The environment is already prepared on this machine. On a fresh clone, install the complete requirements:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup_environment.ps1
```

Or create the environment manually (the tested runtime is Python 3.13.4):

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The setup script defaults to the Windows `py` command; `-PythonCommand python` selects an alternative. Environments are not versioned and must be recreated on a new machine. `requirements-tested.txt` records installed versions from the standalone Windows/Python validation environment. `requirements.txt` includes both cloud and edge dependencies.

All three checkpoints (`yolo11n.pt`, `yolo11m.pt`, `tiny_vibration_cnn.pt`) and fixture/dashboard assets are local. The cloud creates `perimeter_events.db` in this folder; old project database history is separate and is not copied.

## WSL and FLoRA setup

The current installation and modified copy already exist. Skip copying/building for routine runs. To inspect distributions:

```powershell
wsl --list --verbose
```

If the project drive is absent in `opp_env`, mount it:

```powershell
wsl -d opp_env -u root -- bash -c 'mkdir -p /d; mount -t drvfs D: /d'
```

For a new installation, first install the official opp_env WSL distribution and install `flora-latest` from its Linux opp_env shell. That alias may resolve to a different version in future; the bridge installer was developed against FLoRA 1.3.2. Confirm the installed versions and paths before proceeding. This guide does not claim compatibility with arbitrary future releases.

To create the bridge copy from the installed working FLoRA source, run the following in the opp_env Linux shell. The target must not already exist; the installer deliberately refuses to overwrite an existing copy.

```bash
python3 /d/IIITB/Sems/20CrdProject/Perimeter_Sec/webots_unified_demo/flora/install_bridge.py \
  /home/opp_env/flora-1.3.2 \
  /home/opp_env/flora-perimeter \
  /d/IIITB/Sems/20CrdProject/Perimeter_Sec/webots_unified_demo/.runtime/bridge
```

Build from PowerShell:

```powershell
wsl -d opp_env -- bash -l /d/IIITB/Sems/20CrdProject/Perimeter_Sec/webots_unified_demo/flora/build.sh
```

Successful output ends with creation of `libflora_dbg.so`. Do not launch the original stock FLoRA example for this integrated demo: only the modified copy contains the input/output hooks. Run the shell scripts through `bash -l` to load opp_env. Preserve Linux LF line endings when editing them.

## Start everything with one command

After the prerequisites and modified FLoRA copy are ready, open PowerShell in `webots_unified_demo` and run:

```powershell
.\.venv\Scripts\python.exe .\run_all.py --camera-mode fixtures --auto-vibration
```

From `Perimeter_Sec`, the equivalent is:

```powershell
.\webots_unified_demo\.venv\Scripts\python.exe .\webots_unified_demo\run_all.py --camera-mode fixtures --auto-vibration
```

The launcher checks local files, Python dependencies and free ports 1883/8000/8091 and Webots controller port 1245. It starts the broker, waits for its listener, starts the cloud and waits for MQTT-connected health, starts the adapter and waits for its HTTP listener, starts FLoRA and waits for simulation startup, then opens Webots on controller port 1245 with batch startup dialogs disabled and waits for both controller readiness messages. Allow several minutes for the first FLoRA environment initialization. Readiness is not proof that a newly generated event has already reached the database.

Use `--no-rendering` to disable the Webots 3D view for an automated run while retaining controllers and sensor processing.

The selected mode defaults to `live`; choose `fixtures` for repeatable offline image events or `manual` for hotkeys. `--auto-vibration` enables the initial actuator pulse. The launcher overrides legacy auto-fixture and local broker/cloud address settings to keep this run consistent, and uses the default shared spool. It does not install/build dependencies, mount drives, clear queues, or delete previous database rows.

Press Ctrl+C in the launcher terminal for shutdown. Each service has one log file in `.runtime/logs/<timestamp>-<id>/`, together with its process IDs. If any tracked service exits, the launcher stops the rest and reports an error. Closing Webots also ends the run. The inherited FLoRA one-hour limit ends a long launcher run when reached. Shutdown targets only the Windows process trees and Linux process group created for this run; it does not terminate the entire WSL distribution.

Additional commands from `webots_unified_demo`:

```powershell
# Local prerequisites only; does not start services or validate WSL
.\.venv\Scripts\python.exe .\run_all.py --check

# Stop 60 seconds after all five services report ready
.\.venv\Scripts\python.exe .\run_all.py --camera-mode fixtures --duration 60
```

Stop already-running demo services before launching; the launcher refuses occupied ports rather than reusing unrelated processes. A detached existing Webots instance may require closing before startup; inspect `webots.log` if controller readiness times out. The original dashboard's legacy sample and paired-scenario actions remain subject to the limitations in [Events and cloud](04_EVENTS_AND_CLOUD.md).

## Start the system manually

Use five separate PowerShell terminals, each initially at `webots_unified_demo`. Do not run another demo on the same ports/topics alongside this one.

Terminal 1 — broker:

```powershell
.\.venv\Scripts\python.exe -m broker.app
```

Wait for `[broker] MQTT 3.1.1 listening on 127.0.0.1:1883`.

Terminal 2 — local cloud:

```powershell
.\.venv\Scripts\python.exe -m cloud.app
```

Wait for the YOLO11m subscription and Flask listening on port 8000. It loads YOLO11m at startup but executes it only when an event requests cloud verification.

Terminal 3 — downstream application adapter:

```powershell
.\.venv\Scripts\python.exe .\cloud_adapter.py
```

Terminal 4 — modified FLoRA:

```powershell
wsl -d opp_env -- bash -l /d/IIITB/Sems/20CrdProject/Perimeter_Sec/webots_unified_demo/flora/run.sh
```

Allow environment initialization to complete. `opp_env run` may spend time resolving its environment before simulation starts. This script uses the command-line simulation environment and runs for at most 3600 simulated seconds.

Terminal 5 — Webots:

```powershell
$env:PERIMETER_WEBOTS_AUTO_VIBRATION = '1'
.\start_webots.ps1 -CameraMode fixtures
```

Press Play if necessary. Open http://127.0.0.1:8000. Allow tens of seconds for inference, polling and radio delivery. The initial vibration pulse may be complete before the UI is inspected; use V for another pulse.

## Camera modes and controls

| Setting | Behavior |
|---|---|
| `-CameraMode fixtures` | Repeated automatic normal/person/vehicle/animal/combination JPEG cycle |
| `-CameraMode live` | Periodic inference on actual Webots Camera images; default |
| `-CameraMode manual` | Only keyboard-triggered camera inference |
| Keys 1–5 | Infer one selected fixture in any mode |
| C | Infer one live camera frame |
| V | Stimulate the vibration actuator for about three simulation seconds |

Keyboard controls require focus in the Webots simulation window. Automatic fixtures do not require focus. Live mode does not create pedestrians or vehicles: it analyzes whatever the current world camera sees.

Set `PERIMETER_CAMERA_INTERVAL` before launching Webots to change automatic camera spacing (minimum 10 seconds). `PERIMETER_WEBOTS_AUTO_FIXTURES=1` is a separate legacy option that sends all five fixtures once at controller initialization; leave it unset for normal periodic operation. Remove the auto-vibration setting when no startup pulse is wanted:

```powershell
Remove-Item Env:PERIMETER_WEBOTS_AUTO_VIBRATION -ErrorAction SilentlyContinue
```

The adapter accepts `--mqtt-host`, `--mqtt-port`, `--image-port` and `--image-base`. If changing the image port, change both `--image-port` and the port in `--image-base`. The local broker/cloud settings come from local `config.py`; keep their environment overrides consistent with adapter arguments. For the documented local setup, use defaults.

## Shutdown and restart

Close Webots first, then stop FLoRA, the adapter, cloud and broker with Ctrl+C in their terminals. Close the Webots window if the launcher terminal exits while its GUI remains open. Restart all five components for a new complete run.

Queues, images, the adapter ledger and the cloud database persist. A restarted FLoRA run may send old queued events. Follow [Operations](05_OPERATIONS.md) before cleaning or archiving data; the dashboard Reset button affects the local cloud database.

Continue with [Operations](05_OPERATIONS.md) for expected logs and troubleshooting.
