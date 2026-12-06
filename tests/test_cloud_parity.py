"""Verify the shared cloud with real YOLO11m, HTTP evidence and temporary DB."""
import sys
import tempfile
import threading
import unittest
import uuid
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent / 'perimeter_security-main'))
from cloud import app as cloud
from edge.app import choose_location, summarize
from cloud_adapter import cloud_payload
from ultralytics import YOLO


class CloudParity(unittest.TestCase):
    def test_original_policy(self):
        for boxes in ([], [{'class':'person','confidence':.9}],
                      [{'class':'bus','confidence':.9}],
                      [{'class':'dog','confidence':.3}],
                      [{'class':'dog','confidence':.9}]):
            summary = summarize(boxes)
            event = dict(device=1,event_id=uuid.uuid4().hex,classification=summary)
            payload = cloud_payload(event,dict(image_id='test',detections=boxes),'http://localhost')
            self.assertEqual(payload['edge_result']['summary'], summary)
            self.assertEqual((payload['offload']['selected_location'], payload['offload']['reason']),
                             choose_location(summary, boxes))

    def test_real_yolom_and_storage(self):
        server = ThreadingHTTPServer(('127.0.0.1',0), partial(SimpleHTTPRequestHandler,
                                    directory=str(ROOT/'sample_data'/'images')))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with tempfile.TemporaryDirectory() as tmp, \
                 patch.object(cloud,'DATABASE_PATH',Path(tmp)/'cloud.db'), \
                 patch.object(cloud,'cloud_model',YOLO(str(ROOT.parent/'perimeter_security-main'/'yolo11m.pt'))):
                cloud.initialize_database()
                for label in ('person','normal'):
                    event = dict(device=1,event_id=uuid.uuid4().hex,classification=label)
                    payload = cloud_payload(event,dict(image_id=label),f'http://127.0.0.1:{server.server_port}')
                    result = cloud.process_edge_result(payload)
                    with cloud.connect_db() as db:
                        row = db.execute('SELECT * FROM events WHERE event_id=?',(event['event_id'],)).fetchone()
                    self.assertTrue(row['annotated_image'])
                    self.assertEqual(result['execution_location'],'cloud' if label=='person' else 'edge')
                    if label=='person':
                        self.assertGreater(row['cloud_latency_ms'],0)
                event = dict(device=2,event_id=uuid.uuid4().hex,classification='vibration_anomaly',
                             confidence=.9,rms=9.80665,peak=19.6133)
                result = cloud.insert_vibration_event(cloud_payload(event,{},''))
                self.assertTrue(result['alert'])
                self.assertAlmostEqual(result['rms_g'],1.)
                self.assertEqual(cloud.app.test_client().get('/').status_code,200)
        finally:
            server.shutdown()
            server.server_close()
