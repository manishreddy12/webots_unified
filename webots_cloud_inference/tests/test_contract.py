import unittest, tempfile
from pathlib import Path
from unittest.mock import patch
import event_bridge as bridge
from cloud_adapter import cloud_payload
class ContractTests(unittest.TestCase):
    def test_radio_roundtrip_and_cloud_mapping(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(bridge,'SPOOL',Path(tmp)):
            for device,label in ((1,'person'),(2,'vibration_anomaly')):
                eid=bridge.emit(device,label,.8,2.,3.,{'image_id':'abc'})
                text=(Path(tmp)/f'in{device}'/f'{eid}.pkt').read_text()
                self.assertEqual(len(bytes.fromhex(text)),36)
                event=bridge.decode(text)
                self.assertEqual(event['event_id'],eid)
                self.assertEqual(event['classification'],label)
                payload=cloud_payload(event,{'image_id':'abc'},'http://localhost:8091')
                self.assertEqual(payload['event_id'],eid)
    def test_malformed(self):
        for text in ('zz','00','00'*36):
            with self.assertRaises(ValueError): bridge.decode(text)
if __name__=='__main__': unittest.main()
