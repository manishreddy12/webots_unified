"""Webots camera capture controller; all image inference runs at cloud."""

from pathlib import Path
import os
import sys
import time
import uuid

from controller import Robot

import cv2
import numpy as np
import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from event_bridge import emit
from edge_control import EdgeControl
from config import EDGE_ID, SENSOR_TOPIC
SAMPLES = ROOT / "sample_data" / "images"


def main():
    robot = Robot()
    timestep = int(robot.getBasicTimeStep())
    camera = robot.getDevice("perimeter_camera")
    camera.enable(timestep)
    keyboard = robot.getKeyboard()
    keyboard.enable(timestep)
    led = robot.getDevice("camera_edge_led")
    control = EdgeControl(EDGE_ID, 'Camera capture (no inference)', 'webots-camera-edge', SENSOR_TOPIC)
    control.start()
    names = {ord("1"): "normal", ord("2"): "person", ord("3"): "vehicle", ord("4"): "animal", ord("5"): "combination"}
    last_key = -1
    print("[webots-edge-1] Camera capture ready; keys 1-5 capture fixtures, C captures live Camera frame", flush=True)

    interval = max(10., float(os.getenv("PERIMETER_CAMERA_INTERVAL", "15")))
    mode = os.getenv("PERIMETER_CAMERA_MODE", "live")
    next_inference = 1.0
    fixture_index = 0

    def capture(image, source, command=None):
        command = command or {}
        if image is None:
            print(f"[webots-edge-1] cannot read image source={source}", flush=True)
            return
        led.set(1)
        print(f"[webots-edge-1] source={source} captured; awaiting cloud inference", flush=True)
        image_id = uuid.uuid4().hex
        image_dir = ROOT / ".runtime" / "images"
        image_dir.mkdir(parents=True, exist_ok=True)
        if not cv2.imwrite(str(image_dir / f"{image_id}.jpg"), image):
            raise RuntimeError('Could not save camera evidence')
        emit(1, "camera_capture", 0.0, event_id=command.get('event_id'),
             metadata={"image_id": image_id, "detections": [], "source": source,
                       "image_name": command.get('image_name'),
                       "latency_ms": 0.0,
                       "zone": command.get('zone','north-gate'),
                       "correlation_id": command.get('correlation_id')})

    if os.environ.get("PERIMETER_WEBOTS_AUTO_FIXTURES") == "1":
        for label in names.values():
            capture(cv2.imread(str(SAMPLES / f"{label}.jpg")), f"fixture:{label}")

    while robot.step(timestep) != -1:
        command = control.get_command()
        if command:
            try:
                response = requests.get(command['image_url'], timeout=10)
                response.raise_for_status()
                image = cv2.imdecode(np.frombuffer(response.content, dtype=np.uint8), cv2.IMREAD_COLOR)
                capture(image, command.get('source','dashboard'), command)
                print(f"[edge-command] device={EDGE_ID} event={command['event_id']} pair={command.get('correlation_id')}", flush=True)
            except (KeyError, ValueError, requests.RequestException) as exc:
                print(f'[edge-command-error] device={EDGE_ID} error={exc}', flush=True)
        if mode != "manual" and robot.getTime() >= next_inference:
            if mode == "fixtures":
                label = list(names.values())[fixture_index % 5]
                fixture_index += 1
                capture(cv2.imread(str(SAMPLES / f"{label}.jpg")), f"fixture:{label}")
            else:
                raw = camera.getImage()
                if raw:
                    image = np.frombuffer(raw, dtype=np.uint8).reshape(camera.getHeight(), camera.getWidth(), 4)
                    capture(cv2.cvtColor(image, cv2.COLOR_BGRA2BGR), "webots-camera")
            next_inference = robot.getTime() + interval
        key = keyboard.getKey()
        if key == last_key:
            continue
        last_key = key
        if key in names:
            label = names[key]
            image = cv2.imread(str(SAMPLES / f"{label}.jpg"))
            source = f"fixture:{label}"
        elif key in (ord("C"), ord("c")):
            raw = np.frombuffer(camera.getImage(), dtype=np.uint8)
            image = cv2.cvtColor(raw.reshape(camera.getHeight(), camera.getWidth(), 4), cv2.COLOR_BGRA2BGR)
            source = "webots-camera"
        else:
            continue
        capture(image, source)
    control.close()


if __name__ == "__main__":
    main()
