# Project overview

## What this project does

This project simulates a perimeter sensor system. Webots supplies camera and vibration inputs. Both are analyzed on the edge: YOLO11n classifies camera images, and a small 1D CNN classifies vibration windows. FLoRA simulates the LoRa radio, gateway and network-server path used by compact event summaries. The local Flask application records and displays the edge results; it does not run YOLO11m.

Here, “cloud” means the Flask application running on the same computer. It is not a hosted cloud service. “Edge” means the Webots controller process that reads a sensor close to where the data is produced.

## Inference policy in this version

| Input | Where analysis runs | Result sent through the simulated radio |
|---|---|---|
| Camera | YOLO11n in the Webots controller | Final class, confidence and compact event summary |
| Vibration | 1D CNN in the Webots controller | Final class, confidence and acceleration summary |

Camera images and detection boxes do not travel over the simulated LoRa link. The image is served separately over HTTP so the cloud can annotate and store the result.

## Main folders and files

```text
webots_edge_inference/
  controllers/       Webots camera and vibration programs
  worlds/            Webots scene and device definitions
  flora/             FLoRA bridge installer, build and run scripts
  cloud/             Flask app, database and dashboard
  broker/            local MQTT broker
  docs/              guides, configuration notes and historical archive
  tests/             automated checks and live dashboard checker
  sample_data/       offline camera fixtures
  run_all.py         starts and supervises the complete demo
  config.py          ports, paths, model and device settings
  event_bridge.py    compact event format and input queue writer
  cloud_adapter.py   reads FLoRA deliveries and publishes MQTT results
  .runtime/          generated queues, images, ledgers and logs (ignored)
```

## Where to start

1. Read the root [README](../README.md) for the quick start and inference policy.
2. Read [Architecture and data flow](02_ARCHITECTURE.md) to see how an event moves between processes.
3. Follow [Setup and running](03_SETUP_AND_RUN.md) to install dependencies and launch it.
4. Use [Operations and troubleshooting](05_OPERATIONS.md) to find logs and diagnose a run.

The [FLoRA guide](08_OMNETPP_AND_FLORA.md) and [radio configuration](09_LORAWAN_CONFIGURATION.md) explain simulator details and known modeling limits.

## What a successful run proves

A matching event in the local database proves that the exercised application path reached storage. It does not prove detector accuracy, physical radio performance or physical-device energy use. The vibration model was trained on synthetic signals and needs calibration against recorded sensor data.
