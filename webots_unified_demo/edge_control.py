"""MQTT control/status only. Inference results still travel through FLoRA."""
import atexit
from collections import OrderedDict
from datetime import datetime, timezone
import json
import queue
import threading

import paho.mqtt.client as mqtt
from config import MQTT_HOST, MQTT_PORT, status_topic


class EdgeControl:
    def __init__(self, device_id, model, source, command_topic):
        self.device_id = device_id
        self.model = model
        self.source = source
        self.command_topic = command_topic
        self.commands = queue.Queue(maxsize=32)
        self.seen = OrderedDict()
        self.connected = threading.Event()
        self.stopping = threading.Event()
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                                  client_id=f'unified-control-{device_id}')
        self.client.on_connect = self._connect
        self.client.on_disconnect = self._disconnect
        self.client.on_message = self._message
        self.client.will_set(status_topic(device_id), json.dumps(self.status('offline')),
                             qos=1, retain=True)

    def status(self, state):
        return dict(status=state, component='edge', edge_id=self.device_id,
                    model=self.model, source=self.source,
                    timestamp=datetime.now(timezone.utc).isoformat())

    def _connect(self, client, userdata, flags, reason_code, properties):
        if reason_code == 0:
            client.subscribe(self.command_topic, qos=1)
            self.connected.set()
            self._publish_status('online')
            print(f'[edge-control] device={self.device_id} connected topic={self.command_topic}', flush=True)

    def _disconnect(self, client, userdata, flags, reason_code, properties):
        self.connected.clear()

    def _message(self, client, userdata, message):
        try:
            command = json.loads(message.payload.decode('utf-8'))
            if not isinstance(command, dict):
                raise ValueError('Command must be an object')
            key = command.get('event_id') or command.get('correlation_id')
            if not isinstance(key, str) or not key:
                raise ValueError('Command needs an event or correlation ID')
            if self.source == 'webots-camera-edge' and not isinstance(command.get('image_url'), str):
                raise ValueError('Camera command needs image_url')
            if self.source == 'webots-vibration-sensor' and not isinstance(command.get('correlation_id'), str):
                raise ValueError('Vibration command needs correlation_id')
            if key in self.seen:
                return
            self.commands.put_nowait(command)
            self.seen[key] = True
            if len(self.seen) > 256:
                self.seen.popitem(last=False)
        except (ValueError, UnicodeError, queue.Full) as exc:
            print(f'[edge-command-error] device={self.device_id} error={exc}', flush=True)

    def get_command(self):
        try:
            return self.commands.get_nowait()
        except queue.Empty:
            return None

    def _publish_status(self, state):
        return self.client.publish(status_topic(self.device_id), json.dumps(self.status(state)),
                                   qos=1, retain=True)

    def _heartbeat(self):
        while not self.stopping.wait(5):
            if self.connected.is_set():
                self._publish_status('online')

    def start(self):
        self.client.connect_async(MQTT_HOST, MQTT_PORT, keepalive=15)
        self.client.loop_start()
        threading.Thread(target=self._heartbeat, daemon=True).start()
        atexit.register(self.close)

    def close(self):
        if self.stopping.is_set():
            return
        self.stopping.set()
        if self.connected.is_set():
            try:
                self._publish_status('offline').wait_for_publish(timeout=2)
            except RuntimeError:
                pass
        self.client.disconnect()
        self.client.loop_stop()
