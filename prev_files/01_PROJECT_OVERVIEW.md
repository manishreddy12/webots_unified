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
Perimeter_Sec/
  perimeter_security-main/       shared original services and assets
    broker/app.py                local MQTT broker
    cloud/app.py                 Flask service and MQTT consumer
    cloud/templates/             dashboard templates
    config.py                    service settings, model and DB paths
    myenv/                       current Windows Python environment
    yolo11m.pt                   cloud model
    perimeter_events.db          persistent cloud event records
  webots_unified_demo/           active simulation integration
    controllers/camera_edge/     YOLO11n controller
    controllers/vibration_edge/  accelerometer and CNN controller
    worlds/                      shared Webots world
    sample_data/                 fixture images and manifest
    event_bridge.py              payload codec and input producer
    cloud_adapter.py             FLoRA output to cloud MQTT
    vibration_model.py           482-parameter CNN definition
    flora/                       installer, build and run scripts
    tests/                       contract and cloud tests
    prev_files/                        current guides and archive
    .runtime/                    generated queues, images and ledger
```

The executable FLoRA copy is in WSL at `/home/opp_env/flora-perimeter`. The unchanged installed example is `/home/opp_env/flora-1.3.2`. The installer in this repository creates the modified copy; C++ build output lives in WSL.

## Reading the results

A successful transfer proves the integration path delivered an event. It does not prove a detector's accuracy or a radio model's agreement with physical hardware. Fixture names describe sample content; they are not independent evaluation labels. The vibration checkpoint was trained on synthetic waveforms and needs calibration against captured sensor data.

Continue with [Architecture](02_ARCHITECTURE.md) and [Setup and running](03_SETUP_AND_RUN.md).
