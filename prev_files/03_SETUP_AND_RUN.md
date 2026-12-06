# Setup and running

## Prerequisites

The configured machine uses Windows, Webots R2025a and WSL 2 with an `opp_env` distribution. FLoRA 1.3.2, INET 4.6.0 and OMNeT++ 6.5.0 are installed under `/home/opp_env`. Docker Desktop is not used by this pipeline.

Keep both project folders under `D:\IIITB\Sems\20CrdProject\Perimeter_Sec`. The existing scripts contain absolute WSL paths. If relocating, update `flora/build.sh`, `flora/run.sh` and `flora/smoke.sh`, including the spool, model and INET paths. `start_webots.ps1` assumes Webots is installed under `C:\Program Files\Webots`.

Open PowerShell at the project root:

```powershell
Set-Location D:\IIITB\Sems\20CrdProject\Perimeter_Sec
```

The Windows environment must contain the cloud and edge dependencies. Install both sets when preparing a machine:

```powershell
# Only if the existing environment does not exist:
py -3 -m venv .\perimeter_security-main\myenv

.\perimeter_security-main\myenv\Scripts\python.exe -m pip install -r .\perimeter_security-main\requirements.txt
.\perimeter_security-main\myenv\Scripts\python.exe -m pip install -r .\webots_unified_demo\requirements.txt
```

Confirm `yolo11n.pt`, `tiny_vibration_cnn.pt`, fixture images and the sibling `yolo11m.pt` are present. The demo requirements alone do not install the shared Flask/broker dependencies.

## WSL and FLoRA setup

The current installation and modified copy already exist. Skip copying/building for routine runs. To inspect distributions:

```powershell
wsl --list --verbose
```

If the project drive is absent in `opp_env`, mount it:

```powershell
wsl -d opp_env -u root -- bash -c 'mkdir -p /mnt/d; mount -t drvfs D: /mnt/d'
```

For a new installation, first install the official opp_env WSL distribution and install `flora-latest` from its Linux opp_env shell. That alias may resolve to a different version in future; the bridge installer was developed against FLoRA 1.3.2. Confirm the installed versions and paths before proceeding. This guide does not claim compatibility with arbitrary future releases.

To create the bridge copy from the installed working FLoRA source, run the following in the opp_env Linux shell. The target must not already exist; the installer deliberately refuses to overwrite an existing copy.

```bash
python3 /mnt/d/IIITB/Sems/20CrdProject/Perimeter_Sec/webots_unified_demo/flora/install_bridge.py \
  /home/opp_env/flora-1.3.2 \
  /home/opp_env/flora-perimeter \
  /mnt/d/IIITB/Sems/20CrdProject/Perimeter_Sec/webots_unified_demo/.runtime/bridge
```

Build from PowerShell:

```powershell
wsl -d opp_env -- bash -l /mnt/d/IIITB/Sems/20CrdProject/Perimeter_Sec/webots_unified_demo/flora/build.sh
```

Successful output ends with creation of `libflora_dbg.so`. Do not launch the original stock FLoRA example for this integrated demo: only the modified copy contains the input/output hooks. Run the shell scripts through `bash -l` to load opp_env. Preserve Linux LF line endings when editing them.

## Start the system

Use five separate PowerShell terminals, each initially at `Perimeter_Sec`. Do not start the older project's edge, vibration, gateway or `run_demo.py` processes alongside this stack: they can create unrelated events on the same topics.

Terminal 1 — broker:

```powershell
Set-Location .\perimeter_security-main
.\myenv\Scripts\python.exe -m broker.app
```

Wait for `[broker] MQTT 3.1.1 listening on 127.0.0.1:1883`.

Terminal 2 — original cloud:

```powershell
Set-Location .\perimeter_security-main
.\myenv\Scripts\python.exe -m cloud.app
```

Wait for the YOLO11m subscription and Flask listening on port 8000. It loads YOLO11m at startup but executes it only when an event requests cloud verification.

Terminal 3 — downstream application adapter:

```powershell
.\perimeter_security-main\myenv\Scripts\python.exe .\webots_unified_demo\cloud_adapter.py
```

Terminal 4 — modified FLoRA:

```powershell
wsl -d opp_env -- bash -l /mnt/d/IIITB/Sems/20CrdProject/Perimeter_Sec/webots_unified_demo/flora/run.sh
```

Allow environment initialization to complete. `opp_env run` may spend time resolving its environment before simulation starts. This script uses the command-line simulation environment and runs for at most 3600 simulated seconds.

Terminal 5 — Webots:

```powershell
$env:PERIMETER_WEBOTS_AUTO_VIBRATION = '1'
.\webots_unified_demo\start_webots.ps1 -CameraMode fixtures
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

The adapter accepts `--mqtt-host`, `--mqtt-port`, `--image-port` and `--image-base`. If changing the image port, change both `--image-port` and the port in `--image-base`. The original broker/cloud settings come from `perimeter_security-main/config.py`; keep their environment overrides consistent with adapter arguments. For the documented local setup, use defaults.

## Shutdown and restart

Close Webots first, then stop FLoRA, the adapter, cloud and broker with Ctrl+C in their terminals. Close the Webots window if the launcher terminal exits while its GUI remains open. Restart all five components for a new complete run.

Queues, images, the adapter ledger and the cloud database persist. A restarted FLoRA run may send old queued events. Follow [Operations](05_OPERATIONS.md) before cleaning or archiving data; the dashboard Reset button affects the shared cloud database.

Continue with [Operations](05_OPERATIONS.md) for expected logs and troubleshooting.
