"""Live integration check. Start this folder's run_all.py in manual mode first."""
import json
from pathlib import Path
import sqlite3
import sys
import time
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_LOCATION = 'cloud'
BASE = 'http://127.0.0.1:8000'

def get(path):
    with urllib.request.urlopen(BASE+path, timeout=5) as response:
        return json.load(response)

def await_result(callback, timeout):
    deadline = time.monotonic()+timeout
    while time.monotonic()<deadline:
        try:
            result = callback()
            if result:
                return result
        except OSError:
            pass
        time.sleep(2)
    raise TimeoutError('Live integration check timed out')

def ready():
    state = get('/api/status')
    return state if state['edge']['status']=='online' and state['vibration_edge']['status']=='online' else None

def camera_row(eid):
    with sqlite3.connect(ROOT/'perimeter_events.db') as db:
        db.row_factory=sqlite3.Row
        row=db.execute('SELECT * FROM events WHERE event_id=?',(eid,)).fetchone()
    return dict(row) if row else None

def assert_policy(row):
    assert row['execution_location']==EXPECTED_LOCATION, row
    if EXPECTED_LOCATION=='edge':
        assert row['cloud_latency_ms']==0
        assert row['edge_summary']==row['final_summary']
        assert row['edge_detections']==row['final_detections']
        assert not (ROOT/'yolo11m.pt').exists()
    else:
        assert row['edge_latency_ms']==0
        assert row['edge_summary']=='pending'
        assert json.loads(row['edge_detections'])==[]
        assert row['cloud_latency_ms']>0
        assert not (ROOT/'yolo11n.pt').exists()

def main():
    status=await_result(ready,300)
    print('Both devices ONLINE:', status['edge']['model'],flush=True)
    request=urllib.request.Request(BASE+'/api/scenario',data=b'{"scenario":"person_at_gate"}',
                                  headers={'Content-Type':'application/json'},method='POST')
    with urllib.request.urlopen(request,timeout=5) as response:
        queued=json.load(response)
    corr=queued['correlation_id']
    print('Paired request:',corr,flush=True)
    pair=await_result(lambda:next((e for e in get('/api/correlations')['events'] if e['correlation_id']==corr),None),125)
    row=camera_row(pair['camera_event_id'])
    assert_policy(row)
    assert pair['camera_event_id']!=pair['vibration_event_id']
    assert pair['classification']=='vibration_anomaly'
    print('Paired cloud rows verified:',pair,flush=True)
    # A normal capture exercises the policy even when no threat is detected.
    # Control enters the real camera controller; no result is injected into cloud/FLoRA output.
    import paho.mqtt.client as mqtt
    eid=uuid.uuid4().hex
    command=dict(event_id=eid,correlation_id=uuid.uuid4().hex,image_url=BASE+'/static/demo_normal.jpg',
                 image_name='Normal integration fixture',source='live-validation',zone='north-gate')
    client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id='variant-live-probe-'+eid[:8])
    client.connect('127.0.0.1',1883)
    client.loop_start()
    try:
        info=client.publish('perimeter/camera/rgb-camera-01/image',json.dumps(command),qos=1)
        info.wait_for_publish(timeout=5)
        assert info.is_published()
    finally:
        client.disconnect()
        client.loop_stop()
    normal=await_result(lambda:camera_row(eid),125)
    assert_policy(normal)
    print('Normal image inference location verified:',normal['execution_location'],flush=True)
    logs=max((ROOT/'.runtime/logs').iterdir(),key=lambda p:p.stat().st_mtime)
    def radio_deliveries_flushed():
        radio=(logs/'flora.log').read_text(errors='replace')
        delivered=[line for line in radio.splitlines() if '[flora-network-delivered]' in line]
        return all(any(event_id in line for line in delivered)
                   for event_id in (pair['camera_event_id'],pair['vibration_event_id'],eid))
    await_result(radio_deliveries_flushed,60)
    cloud_log=(logs/'cloud.log').read_text(errors='replace')
    if EXPECTED_LOCATION=='edge':
        assert '[cloud-inference]' not in cloud_log
    else:
        assert '[cloud-inference] model=YOLO11m' in cloud_log
    evidence=dict(variant=ROOT.name,status=status,pair=pair,camera=row,normal=normal,logs=str(logs),
                  checked_at=time.strftime('%Y-%m-%d %H:%M:%S'))
    (ROOT/'.runtime/live_validation.json').write_text(json.dumps(evidence,indent=2))
    print('LIVE CHECK PASSED:', ROOT.name,flush=True)

if __name__=='__main__':
    main()
