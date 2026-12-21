# Setup and running this variant

The authoritative [README](../README.md) contains setup and one-command startup for this independent application.

From `webots_cloud_inference`, first create the local environment:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup_environment.ps1
```

Then build its dedicated simulator copy:

```powershell
wsl -d opp_env -- bash -l /d/IIITB/Sems/20CrdProject/Perimeter_Sec/webots_cloud_inference/flora/setup_flora.sh
```

Start all five services:

```powershell
.\.venv\Scripts\python.exe .\run_all.py --camera-mode fixtures --auto-vibration
```

Run one application version at a time, because all versions retain the original ports. Use Ctrl+C for launcher shutdown. Logs are local under `.runtime/logs`.

Local setup/build, eight tests and live paired/normal checks have now completed; see [TEST_RESULTS.md](../TEST_RESULTS.md). Webots and the opp_env simulator installation remain external prerequisites. See [variant behavior](VARIANT_BEHAVIOR.md) and the README for camera inference placement and model requirements.
