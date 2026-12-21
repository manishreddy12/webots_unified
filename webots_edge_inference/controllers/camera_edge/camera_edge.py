"""Webots camera-edge controller running YOLO11n on Webots camera/sample frames."""

from pathlib import Path
import os
import sys
import time
import uuid

from controller import Robot

import cv2
import numpy as np
import requests
from ultralytics import YOLO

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
    model = YOLO(str(ROOT / "yolo11n.pt"))
    control = EdgeControl(EDGE_ID, 'YOLO11n', 'webots-camera-edge', SENSOR_TOPIC)
    control.start()
    names = {ord("1"): "normal", ord("2"): "person", ord("3"): "vehicle", ord("4"): "animal", ord("5"): "combination"}
    last_key = -1
    print("[webots-edge-1] YOLO11n ready; keys 1-5 infer fixtures, C infers live Camera frame", flush=True)

    interval = max(10., float(os.getenv("PERIMETER_CAMERA_INTERVAL", "15")))
    mode = os.getenv("PERIMETER_CAMERA_MODE", "live")
    next_inference = 1.0
    fixture_index = 0

    def infer(image, source, command=None):
        command = command or {}
        if image is None:
            print(f"[webots-edge-1] cannot read image source={source}", flush=True)
            return
        started = time.perf_counter()
        led.set(1)
        result = model.predict(image, imgsz=416, conf=0.25, device="cpu", verbose=False)[0]
        found = []
        detections = []
        labels = set()
        confidence = 0.0
        for box in result.boxes:
            cls = int(box.cls[0])
            name = result.names[cls]
            category = "person" if name == "person" else "vehicle" if name in {"car", "truck", "bus", "motorcycle"} else "animal" if name in {"dog", "cat", "bird", "horse", "sheep", "cow", "elephant", "bear", "zebra", "giraffe"} else None
            if category:
                detections.append({"class": name, "confidence": float(box.conf[0]), "bbox": box.xyxy[0].tolist()})
                labels.add(category)
                confidence = max(confidence, float(box.conf[0]))
            found.append(f"{result.names[cls]}:{float(box.conf[0]):.2f}")
        print(f"[webots-edge-1] source={source} detections={','.join(found) if found else 'normal'}", flush=True)

        label = "combination" if len(labels) > 1 else next(iter(labels), "normal")
        image_id = uuid.uuid4().hex
        image_dir = ROOT / ".runtime" / "images"
        image_dir.mkdir(parents=True, exist_ok=True)
        if not cv2.imwrite(str(image_dir / f"{image_id}.jpg"), image):
            raise RuntimeError('Could not save camera evidence')
        emit(1, label, confidence, event_id=command.get('event_id'),
             metadata={"image_id": image_id, "detections": detections, "source": source,
                       "image_name": command.get('image_name'),
                       "latency_ms": (time.perf_counter()-started)*1000,
                       "zone": command.get('zone','north-gate'),
                       "correlation_id": command.get('correlation_id')})

    if os.environ.get("PERIMETER_WEBOTS_AUTO_FIXTURES") == "1":
        for label in names.values():
            infer(cv2.imread(str(SAMPLES / f"{label}.jpg")), f"fixture:{label}")

    while robot.step(timestep) != -1:
        command = control.get_command()
        if command:
            try:
                response = requests.get(command['image_url'], timeout=10)
                response.raise_for_status()
                image = cv2.imdecode(np.frombuffer(response.content, dtype=np.uint8), cv2.IMREAD_COLOR)
                infer(image, command.get('source','dashboard'), command)
                print(f"[edge-command] device={EDGE_ID} event={command['event_id']} pair={command.get('correlation_id')}", flush=True)
            except (KeyError, ValueError, requests.RequestException) as exc:
                print(f'[edge-command-error] device={EDGE_ID} error={exc}', flush=True)
        if mode != "manual" and robot.getTime() >= next_inference:
            if mode == "fixtures":
                label = list(names.values())[fixture_index % 5]
                fixture_index += 1
                infer(cv2.imread(str(SAMPLES / f"{label}.jpg")), f"fixture:{label}")
            else:
                raw = camera.getImage()
                if raw:
                    image = np.frombuffer(raw, dtype=np.uint8).reshape(camera.getHeight(), camera.getWidth(), 4)
                    infer(cv2.cvtColor(image, cv2.COLOR_BGRA2BGR), "webots-camera")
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
        infer(image, source)
    control.close()


if __name__ == "__main__":
    main()
