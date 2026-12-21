# Architecture

## Complete path

```mermaid
flowchart TD
  WC[Webots camera] --> YN[Camera controller and YOLO11n]
  WA[Webots actuator and Accelerometer] --> CNN[Vibration controller and 1D CNN]
  YN --> IN[Shared input queue on Windows drive]
  CNN --> IN
  IN --> FN[FLoRA simulated nodes in WSL]
  FN --> RF[FLoRA LoRa radio medium]
  RF --> GW[FLoRA gateway]
  GW --> NS[FLoRA NetworkServerApp]
  NS --> OUT[Shared output queue]
  OUT --> PY[Python application adapter]
  PY --> MQ[MQTT broker on port 1883]
  MQ --> CL[Local Flask cloud on port 8000]
  CL --> YM[YOLO11m when verification is requested]
  CL --> DB[SQLite event database]
  DB --> UI[Local dashboard]
  YN --> IMG[Image files and metadata sidecar]
  IMG --> PY
  PY --> HTTP[Image HTTP service on port 8091]
  HTTP --> CL
```

Images and bounding boxes use the host filesystem and HTTP side path. The simulated application payload is 36 bytes; the installed transmitter uses a hardcoded payload size for airtime, as explained in the radio configuration guide. Python consumes the output queue produced by the FLoRA network server; it does not publish input queue events directly.

## Responsibilities

| Component | Runs where | Handles |
|---|---|---|
| Webots R2025a | Windows | Scene, Camera, actuator mechanics, Accelerometer, controller lifecycle and simulation clock |
| Camera controller | Windows Python started by Webots | YOLO11n inference, automatic image selection, evidence capture and event generation |
| Vibration controller | Windows Python started by Webots | Sampling, 64-sample windows, CNN inference and actuator control |
| OMNeT++ 6.5.0 | WSL | Discrete event engine and real-time scheduling |
| INET 4.6.0 | WSL inside OMNeT++ | Network components used by FLoRA, including simulated IP transport |
| FLoRA 1.3.2 | WSL inside OMNeT++ | LoRa nodes, propagation/radio reception, gateway forwarding and simulated network-server processing |
| Bridge hooks | Compiled into modified FLoRA | Poll Windows input queues, attach event payloads to simulated packets, export completed network-server deliveries |
| cloud_adapter.py | Windows Python | Decode delivered payload, join metadata, choose cloud verification, publish MQTT and serve images |
| Local broker/cloud | Windows Python | MQTT delivery, stronger inference, annotations, database, dashboard and alerts |

The Python adapter is downstream of the network server. There is no additional Python LoRaWAN network server and no Webots radio gateway in this architecture. FLoRA's simulated gateway-to-server transport is distinct from the external filesystem bridge. The current bridge is not an external UDP packet forwarder.

## Timing

Webots uses a 32 ms basic step. Camera events default to every 15 Webots seconds after an initial frame; vibration windows are analyzed about every 2.048 seconds and uplink summaries are throttled to 15 seconds. The FLoRA nodes poll every 10 simulated seconds, starting at 10 and 15 seconds. The real-time OMNeT++ scheduler paces simulation against wall time.

This is loose live coordination, not a lockstep co-simulation. Webots can pause, lag during inference or run at a different rate. Queues decouple the processes, adding variable delay. Use real-time Webots mode for the live demo; fast mode can generate a backlog. Event payload timestamps are host UTC milliseconds, separate from both simulator clocks.

## Simulation boundaries

Webots represents devices and physics but does not emulate Jetson CPU/GPU timing, memory behavior, energy or power. Inference executes on the host CPU. FLoRA models LoRa radio/network behavior; the adapter does not establish full production LoRaWAN compatibility, activation, cryptography or regional compliance. The local cloud runs real Python inference and real SQLite/MQTT operations on the laptop.

FLoRA modules receive their own configured locations; Webots robot coordinates are not automatically synchronized into the radio model. A node's visible Webots position therefore does not by itself determine its FLoRA link distance.

See [Events and cloud](04_EVENTS_AND_CLOUD.md) for the data contracts.

## Dashboard control and health

The cloud sends camera and paired-scenario commands directly over MQTT. Controllers publish five-second readiness heartbeats on MQTT after model loading. These management messages are separate from inference-result uplinks, which still traverse FLoRA. The cloud expires stale online state after 20 seconds. See [Dashboard controls](11_DASHBOARD_CONTROL.md).
