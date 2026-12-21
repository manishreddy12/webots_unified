# Variant behavior and source changes

The camera controller captures images without importing or running YOLO11n. Every camera event requests YOLO11m inference at the cloud. The vibration controller still runs its 1D CNN at the edge, and the cloud stores that result as final.

## Enforced behavior

`cloud_adapter.py::camera_decision` forces camera execution to cloud and `cloud/app.py::process_edge_result` enforces that selection again. Vibration messages retain the existing insert/log/alert path. Capture notifications are pending observations until YOLO11m produces their final classification.

`run_all.py` requires only `yolo11m.pt` and `tiny_vibration_cnn.pt`; its camera readiness marker is Camera capture ready. The omitted `yolo11n.pt` checkpoint is not copied and is not a launcher requirement.

The dashboard model cards and health metadata reflect this policy. Database tables and MQTT result topics retain the baseline contract. No shared mutable runtime data, environments or application code links are used.

## Simulator isolation

`flora/setup_flora.sh` creates `/home/opp_env/flora-perimeter-cloud-inference` from the installed stock FLoRA source and invokes the local build script. The local run/smoke scripts use that target and derive the spool from their own application folder. `flora/managed_run.sh` retains process-group cleanup. The radio topology and bridge implementation stay the same.

## Verification

Created through file copying and source edits only. Eight tests and live paired/normal checks passed; see [TEST_RESULTS.md](../TEST_RESULTS.md). Environment and simulator build setup must be performed before first startup. See [the README](../README.md) for exact commands and inherited limitations.
