# Cloud-inference variant

## Inference behavior

| Event | Edge controller | Cloud application |
|---|---|---|
| Camera | Captures the image and writes a `camera_capture` event. It does not import or run YOLO11n. | Runs YOLO11m at 640 px for every delivered camera capture and stores the final result. |
| Vibration | Runs the 1D CNN on a 64-sample accelerometer window. | Stores the edge class as final; no vibration cloud inference. |

`cloud_adapter.py::camera_decision` selects cloud inference, and `cloud/app.py::process_edge_result` applies the same policy when processing the event. The edge camera latency is zero because no edge detector runs. A capture event's zero confidence means “not classified yet”, not a detector confidence.

## Models and startup checks

This folder includes `yolo11m.pt` and `tiny_vibration_cnn.pt`. It does not include or require `yolo11n.pt`. The camera controller reports capture readiness; the cloud reports its YOLO11m health. The root README has the run command.

## Independent runtime

The Python environment, runtime queues, image files, database and logs belong to this folder. Its FLoRA build target is `/home/opp_env/flora-perimeter-cloud-inference`; its shared spool resolves to this folder's `.runtime/bridge`. The project uses the same host ports as the other variants, so only run one variant at a time.

## Verification and limits

The automated and live checks recorded in [TEST_RESULTS.md](../TEST_RESULTS.md) cover the listed camera and vibration paths. They do not establish radio performance under all modeled conditions or detector accuracy. Regular radio events have one attempt; paired requests have bounded application retries. See [Architecture](02_ARCHITECTURE.md) and [Radio configuration](09_LORAWAN_CONFIGURATION.md) for transport details and simulator limits.
