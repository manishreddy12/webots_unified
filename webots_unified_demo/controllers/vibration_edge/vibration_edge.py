"""Webots vibration-edge controller: Accelerometer windows into the tiny 1D CNN."""

from pathlib import Path
import math
import os
import sys
import time

import numpy as np
import torch
from controller import Robot

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from event_bridge import emit
from edge_control import EdgeControl
from config import VIBRATION_EDGE_ID, VIBRATION_SCENARIO_TOPIC
from vibration_model import CLASS_NAMES, TinyVibrationCNN, WINDOW_SIZE


def main():
    torch.set_num_threads(1)
    robot = Robot()
    timestep = int(robot.getBasicTimeStep())
    sensor = robot.getDevice("gate_accelerometer")
    sensor.enable(timestep)
    led = robot.getDevice("vibration_edge_led")
    actuator = robot.getDevice("vibration_actuator")
    actuator.setVelocity(0.7)
    keyboard = robot.getKeyboard()
    keyboard.enable(timestep)
    model = TinyVibrationCNN()
    model.load_state_dict(torch.load(ROOT / "tiny_vibration_cnn.pt", map_location="cpu", weights_only=True))
    model.eval()
    control = EdgeControl(VIBRATION_EDGE_ID, 'Tiny 1D CNN', 'webots-vibration-sensor', VIBRATION_SCENARIO_TOPIC)
    control.start()
    window = []
    step_index = 0
    next_send = 0.0
    scenario = None
    anomaly_until = round(3.0 * 1000 / timestep) if os.environ.get("PERIMETER_WEBOTS_AUTO_VIBRATION") == "1" else -1
    print("[webots-edge-2] Accelerometer + Tiny 1D CNN ready; press V for a simulated vibration event", flush=True)
    while robot.step(timestep) != -1:
        if scenario is None:
            command = control.get_command()
            if command:
                scenario = command
                window.clear()
                anomaly_until = step_index + round(3.0 * 1000 / timestep)
                print(f"[edge-command] device={VIBRATION_EDGE_ID} pair={scenario['correlation_id']} actuator=started", flush=True)
        key = keyboard.getKey()
        if key in (ord("V"), ord("v")):
            anomaly_until = step_index + round(3.0 * 1000 / timestep)
        active = step_index < anomaly_until
        actuator.setPosition(0.015 * math.sin(2.0 * math.pi * 6.0 * step_index * timestep / 1000.0) if active else 0.0)
        values = sensor.getValues()
        # The z-axis follows the slider-mounted vibration direction; it has no gravity offset.
        window.append(float(values[2]))
        if len(window) < WINDOW_SIZE:
            step_index += 1
            continue
        signal = np.asarray(window, dtype=np.float32)
        signal -= signal.mean()
        started = time.perf_counter()
        with torch.no_grad():
            probs = torch.softmax(model(torch.from_numpy(signal.copy()).view(1, 1, WINDOW_SIZE)), dim=1)[0]
        index = int(probs.argmax())
        led.set(1 if index else 0)
        print(f"[webots-edge-2] class={CLASS_NAMES[index]} confidence={float(probs[index]):.3f} rms={float(np.sqrt(np.mean(signal ** 2))):.4f}m/s2", flush=True)
        if scenario is not None or robot.getTime() >= next_send:
            emit(2, CLASS_NAMES[index], float(probs[index]), float(np.sqrt(np.mean(signal ** 2))), float(np.max(np.abs(signal))),
                 metadata={'latency_ms': (time.perf_counter()-started)*1000,
                           'model_parameters': sum(p.numel() for p in model.parameters()),
                           'sample_rate_hz': 1000.0/timestep,
                           'correlation_id': (scenario or {}).get('correlation_id'),
                           'zone': (scenario or {}).get('zone','north-gate')})
            next_send = robot.getTime() + 15.0
            scenario = None
        window.clear()
        step_index += 1
    control.close()


if __name__ == "__main__":
    main()
