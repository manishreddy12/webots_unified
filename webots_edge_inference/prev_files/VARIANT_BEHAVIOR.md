# Variant behavior and source changes

The camera controller runs YOLO11n and the vibration controller runs the 1D CNN. Both results are final. The cloud stores, annotates and displays the edge results; it never imports, loads or executes YOLO11m.

## Enforced behavior

`cloud_adapter.py::camera_decision` forces camera execution to edge and `cloud/app.py::process_edge_result` enforces that selection again. Vibration messages retain the existing insert/log/alert path. Mixed camera labels are retained as final and treated as alerts.

`run_all.py` requires only `yolo11n.pt` and `tiny_vibration_cnn.pt`; its camera readiness marker is YOLO11n ready. The omitted `yolo11m.pt` checkpoint is not copied and is not a launcher requirement.

The dashboard model cards and health metadata reflect this policy. Database tables and MQTT result topics retain the baseline contract. No shared mutable runtime data, environments or application code links are used.

## Simulator isolation

`flora/setup_flora.sh` creates `/home/opp_env/flora-perimeter-edge-inference` from the installed stock FLoRA source and invokes the local build script. The local run/smoke scripts use that target and derive the spool from their own application folder. `flora/managed_run.sh` retains process-group cleanup. The radio topology and bridge implementation stay the same.

## Verification

Created through file copying and source edits only. Eight tests and live paired/normal checks passed; see [TEST_RESULTS.md](../TEST_RESULTS.md). Environment and simulator build setup must be performed before first startup. See [the README](../README.md) for exact commands and inherited limitations.
