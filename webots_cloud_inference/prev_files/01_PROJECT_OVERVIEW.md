> Inherited baseline reference. This variant has now been tested independently; see its TEST_RESULTS.md. Its current inference policy, required models and setup are defined in the [variant README](../README.md).

# Project overview

## Purpose

The prototype demonstrates perimeter monitoring with two different edge sensors and a shared communications path. An edge device analyzes its local input, sends a compact result over simulated LoRa radio, and the cloud records and displays the result. For selected camera events, a larger cloud model verifies the smaller edge model's result.

An edge is a process close to a sensor. A gateway receives radio traffic and forwards it toward a network server. The network server handles FLoRA's modeled network processing. MQTT is the application messaging protocol used after that server. The cloud here is a local laptop service, not a remotely hosted service.

## Current demonstration

- Camera: YOLO11n analyzes live Webots camera frames or included JPEG fixtures.
- Vibration: a small 1D convolutional neural network analyzes rolling Webots accelerometer windows.
- Communications: two FLoRA nodes send application payloads through its simulated radio, gateway and network server.
- Integration: shared files cross the Windows/WSL boundary; Python translates delivered events to the existing cloud schema.
- Cloud: Flask, YOLO11m, SQLite and the existing dashboard provide verification, storage, annotations and alerts.

Camera and vibration inference are independent. Pressing a fixture hotkey does not automatically vibrate the actuator. Common scenario IDs and a coupled moving-object scenario are future work.

## Project layout

```text
webots_cloud_inference/
  broker/app.py                local MQTT broker
  cloud/app.py                 Flask, MQTT consumer, YOLO11m and persistence
  cloud/templates/             dashboard HTML
  cloud/static/                JavaScript, CSS and dashboard sample images
  config.py                    local service/model/database settings
  requirements.txt             complete application dependencies
  setup_environment.ps1        create/install the local environment
  .venv/                       independent local Python packages (ignored)
  yolo11n.pt                   camera edge model
  yolo11m.pt                   cloud verification model
  tiny_vibration_cnn.pt         vibration checkpoint
  perimeter_events.db          generated local cloud database (ignored)
  run_all.py                   five-service supervisor
  start_webots.ps1             Webots-only launcher
  controllers/                 camera and vibration controllers
  worlds/                      shared Webots world
  sample_data/                 fixtures and manifest
  event_bridge.py              payload codec and input producer
  cloud_adapter.py             FLoRA output to application MQTT
  vibration_model.py           482-parameter CNN definition
  flora/                       bridge installer, build/run scripts
  tests/                       codec, cloud/model and persistence checks
  prev_files/                  current guides and historical archive
  .runtime/                    generated queues, images, ledger and logs
```

The executable FLoRA copy is in WSL at `/home/opp_env/flora-perimeter-cloud-inference`. The unchanged installed example is `/home/opp_env/flora-1.3.2`. The installer in this repository creates the modified copy; C++ build output lives in WSL.

## Reading the results

A successful transfer proves the integration path delivered an event. It does not prove a detector's accuracy or a radio model's agreement with physical hardware. Fixture names describe sample content; they are not independent evaluation labels. The vibration checkpoint was trained on synthetic waveforms and needs calibration against captured sensor data.

Continue with [Architecture](02_ARCHITECTURE.md) and [Setup and running](03_SETUP_AND_RUN.md).
