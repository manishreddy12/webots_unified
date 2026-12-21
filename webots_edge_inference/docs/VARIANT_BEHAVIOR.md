# Edge-inference variant

## Inference behavior

| Event | Edge controller | Cloud application |
|---|---|---|
| Camera | Runs YOLO11n at 416 px and sends the final edge summary. | Stores and annotates the edge result. It does not load or run YOLO11m. |
| Vibration | Runs the 1D CNN on a 64-sample accelerometer window. | Stores the edge class as final. |

`cloud_adapter.py::camera_decision` selects edge inference, and `cloud/app.py::process_edge_result` applies the same policy when processing the event. Mixed camera labels are retained and treated as alerts.

## Models and startup checks

This folder includes `yolo11n.pt` and `tiny_vibration_cnn.pt`. It does not include or require `yolo11m.pt`. The camera controller reports YOLO11n readiness. The root README has the run command.

## Independent runtime

The Python environment, runtime queues, image files, database and logs belong to this folder. Its FLoRA build target is `/home/opp_env/flora-perimeter-edge-inference`; its shared spool resolves to this folder's `.runtime/bridge`. The project uses the same host ports as the other variants, so only run one variant at a time.

## Verification and limits

The automated and live checks recorded in [TEST_RESULTS.md](../TEST_RESULTS.md) cover the listed camera and vibration paths. They do not establish radio performance under all modeled conditions or detector accuracy. Regular radio events have one attempt; paired requests have bounded application retries. See [Architecture](02_ARCHITECTURE.md) and [Radio configuration](09_LORAWAN_CONFIGURATION.md) for transport details and simulator limits.
