import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
import sys
import tempfile
import sqlite3
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cloud import app as cloud
from cloud_adapter import cloud_payload
import cloud_adapter as adapter
from edge_control import EdgeControl
import event_bridge as bridge


class DashboardControlTests(unittest.TestCase):
    def test_status_expiry_and_paired_command_publication(self):
        publications = []
        client = SimpleNamespace(publish=lambda topic, payload, **kw:
                                 (publications.append((topic, json.loads(payload))) or SimpleNamespace(rc=0)))
        camera = EdgeControl(cloud.EDGE_ID, 'YOLO11n', 'webots-camera-edge', 'camera')
        vibration = EdgeControl(cloud.VIBRATION_EDGE_ID, 'Tiny 1D CNN', 'webots-vibration-sensor', 'vibration')
        states = {cloud.EDGE_ID: camera.status('online'),
                  cloud.VIBRATION_EDGE_ID: vibration.status('online')}
        was_connected = cloud.broker_connected.is_set()
        try:
            cloud.broker_connected.set()
            with patch.object(cloud, 'mqtt_client', client), patch.object(cloud, 'component_status', states):
                http = cloud.app.test_client()
                status = http.get('/api/status').get_json()
                self.assertEqual(status['edge']['status'], 'online')
                self.assertEqual(status['vibration_edge']['status'], 'online')
                response = http.post('/api/scenario', json={'scenario':'person_at_gate'})
                self.assertEqual(response.status_code, 202)
                corr = response.get_json()['correlation_id']
                self.assertEqual(len(publications), 2)
                self.assertTrue(all(p['correlation_id'] == corr for _,p in publications))
                states[cloud.VIBRATION_EDGE_ID]['timestamp'] = (datetime.now(timezone.utc)-timedelta(seconds=60)).isoformat()
                self.assertEqual(http.get('/api/status').get_json()['vibration_edge']['status'], 'unreachable')
                self.assertEqual(http.post('/api/scenario',json={'scenario':'person_at_gate'}).status_code,409)
                self.assertEqual(len(publications), 2)
        finally:
            if not was_connected:
                cloud.broker_connected.clear()

    def test_command_deduplication(self):
        control = EdgeControl('test', 'YOLO11n', 'webots-camera-edge', 'camera')
        command = {'event_id':'a'*32, 'image_url':'http://localhost/test.jpg'}
        message = SimpleNamespace(payload=json.dumps(command).encode())
        control._message(None,None,message)
        control._message(None,None,message)
        self.assertEqual(control.get_command(),command)
        self.assertIsNone(control.get_command())

    def test_correlated_radio_events_keep_ids_and_cloud_correlation(self):
        corr = 'scenario-test'
        with tempfile.TemporaryDirectory() as tmp, patch.object(bridge,'SPOOL',Path(tmp)):
            for device,label in ((1,'person'),(2,'vibration_anomaly')):
                meta = {'correlation_id':corr, 'image_id':'test', 'zone':'test-zone'}
                expected = ('a' if device==1 else 'b')*32
                eid = bridge.emit(device,label,.9,metadata=meta,event_id=expected)
                self.assertEqual(eid,expected)
                path = Path(tmp)/f'in{device}'/f'priority-{eid}.pkt'
                payload = cloud_payload(bridge.decode(path.read_text()),meta,'http://localhost')
                self.assertEqual(payload['event_id'],expected)
                target = payload['camera_event'] if device==1 else payload
                self.assertEqual(target['correlation_id'],corr)
                self.assertEqual(target['zone'],'test-zone')

    def test_paired_radio_retry_keeps_event_and_stops_after_delivery(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(bridge,'SPOOL',Path(tmp)), patch.object(adapter,'SPOOL',Path(tmp)):
            db = sqlite3.connect(':memory:')
            db.execute('CREATE TABLE delivered (id TEXT PRIMARY KEY, payload TEXT)')
            eid = bridge.emit(1,'person',.9,metadata={'correlation_id':'pair'})
            packet = Path(tmp)/'in1'/f'priority-{eid}.pkt'
            original = packet.read_text()
            pending = Path(tmp)/'pending'/f'{eid}.json'
            queued_at = json.loads(pending.read_text())['last_queued']
            packet.unlink()  # Model consumed the transmission but no delivery arrived.
            adapter.retry_paired_uplinks(db, now=queued_at+21)
            self.assertEqual(packet.read_text(),original)
            self.assertEqual(json.loads(pending.read_text())['attempts'],2)
            db.execute('INSERT INTO delivered VALUES (?,?)',(eid,'{}'))
            adapter.retry_paired_uplinks(db,now=queued_at+50)
            self.assertFalse(pending.exists())
            eid = bridge.emit(1,'person',.9,metadata={'correlation_id':'lost-pair'})
            packet = Path(tmp)/'in1'/f'priority-{eid}.pkt'
            pending = Path(tmp)/'pending'/f'{eid}.json'
            state = json.loads(pending.read_text())
            state['attempts'] = 5
            pending.write_text(json.dumps(state))
            packet.unlink()
            adapter.retry_paired_uplinks(db,now=state['last_queued']+21)
            self.assertFalse(packet.exists())
            self.assertTrue(pending.with_suffix('.failed').exists())
            db.close()
