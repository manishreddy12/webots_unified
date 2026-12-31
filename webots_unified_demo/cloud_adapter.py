"""Consume only FLoRA network-server deliveries, publish existing cloud schema."""
import argparse, json, time, sqlite3, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from event_bridge import ROOT, SPOOL, decode

def camera_decision(event, meta):
    """Apply the application's priority and cloud verification policy."""
    detections = meta.get('detections', [])
    classes = {item['class'] for item in detections}
    if classes & {'car', 'motorcycle', 'bus', 'truck'}:
        summary = 'vehicle'
    elif 'person' in classes:
        summary = 'person'
    else:
        summary = event['classification']
    if summary in {'person', 'vehicle', 'combination'}:
        return summary, 'cloud', f'{summary} is security-sensitive and needs stronger verification'
    if detections and max(float(item['confidence']) for item in detections) < .50:
        return summary, 'cloud', 'edge detections have low confidence'
    return summary, 'edge', 'edge result is sufficient for this event'

def cloud_payload(event, meta, image_base):
    eid = event['event_id']
    if event['device'] == 2:
        return dict(event_id=eid, event_type='vibration', edge_id='vibration-edge-01', zone=meta.get('zone','north-gate'),
                    correlation_id=meta.get('correlation_id'),
                    classification=event['classification'], confidence=event['confidence'],
                    rms_g=event['rms']/9.80665, peak_g=event['peak']/9.80665, latency_ms=meta.get('latency_ms',0),
                    model='Tiny 1D CNN', model_parameters=meta.get('model_parameters',482), sample_rate_hz=meta.get('sample_rate_hz',31.25),
                    window_samples=64, resource_profile={'device':'Low-power vibration edge', 'simulation':'Webots functional simulation', 'execution_host':'Webots host CPU'})
    if 'image_id' not in meta:
        raise ValueError('Camera image metadata missing')
    label, location, reason = camera_decision(event, meta)
    return dict(event_id=eid, camera_event=dict(image_name=meta.get('image_name') or meta['image_id']+'.jpg',
                image_url=image_base+'/'+meta['image_id']+'.jpg', source=meta.get('source','webots-camera'),
                zone=meta.get('zone','north-gate'), correlation_id=meta.get('correlation_id')),
                edge_result=dict(summary=label, detections=meta.get("detections",[]), latency_ms=meta.get('latency_ms',0)),
                offload=dict(selected_location=location, reason=reason))

def retry_paired_uplinks(db, now=None):
    """Bounded application retries; every repeated frame still goes through FLoRA."""
    now = time.time() if now is None else now
    for path in (SPOOL/'pending').glob('*.json'):
        try:
            state = json.loads(path.read_text(encoding='utf-8'))
            event = decode(state['frame'])
            eid = event['event_id']
            queued = SPOOL/f"in{event['device']}"/f'priority-{eid}.pkt'
            if path.stem != eid:
                raise ValueError('Pending event ID mismatch')
            if db.execute('SELECT 1 FROM delivered WHERE id=?',(eid,)).fetchone():
                queued.unlink(missing_ok=True)
                path.unlink()
                continue
            if queued.exists() or (SPOOL/'out'/f'{eid}.pkt').exists():
                continue
            if now - float(state['last_queued']) < 20:
                continue
            if int(state['attempts']) >= 5:
                path.replace(path.with_suffix('.failed'))
                print(f'[network-retry-exhausted] event={eid} attempts=5',flush=True)
                continue
            queued.parent.mkdir(parents=True, exist_ok=True)
            temp = queued.with_suffix('.tmp')
            temp.write_text(state['frame'],encoding='ascii')
            temp.replace(queued)
            state.update(attempts=int(state['attempts'])+1,last_queued=now)
            temp = path.with_suffix('.tmp')
            temp.write_text(json.dumps(state),encoding='utf-8')
            temp.replace(path)
            print(f"[network-retry] event={eid} attempt={state['attempts']}",flush=True)
        except (KeyError, ValueError, OSError) as exc:
            print(f'[network-retry-error] file={path.name} error={exc}',flush=True)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--mqtt-host',default='127.0.0.1')
    parser.add_argument('--mqtt-port',type=int,default=1883)
    parser.add_argument('--image-port',type=int,default=8091)
    parser.add_argument('--image-base',default='http://127.0.0.1:8091')
    args=parser.parse_args()
    import paho.mqtt.client as mqtt
    client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id='webots-flora-cloud-adapter')
    client.connect(args.mqtt_host,args.mqtt_port)
    client.loop_start()
    images=ROOT/'.runtime'/'images'; images.mkdir(parents=True,exist_ok=True)
    server=ThreadingHTTPServer(('0.0.0.0',args.image_port),partial(SimpleHTTPRequestHandler,directory=str(images)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    output=SPOOL/'out'; output.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(ROOT/'.runtime'/'deliveries.db')
    db.execute('CREATE TABLE IF NOT EXISTS delivered (id TEXT PRIMARY KEY, payload TEXT)'); db.commit()
    try:
        while True:
            for path in sorted(output.glob('*.pkt')):
                try:
                    event=decode(path.read_text())
                    print(f"[network-rx] protocol=FLoRA-spool->adapter packet=1 source=flora-network-server event={event['event_id']} device={event['device']} payload_bytes=36 payload_hex={path.read_text().strip()}",flush=True)
                    if db.execute('SELECT 1 FROM delivered WHERE id=?',(event['event_id'],)).fetchone():
                        path.unlink(); continue
                    meta_path=SPOOL/'metadata'/f"{event['event_id']}.json"
                    meta=json.loads(meta_path.read_text()) if meta_path.exists() else {}
                    payload=cloud_payload(event,meta,args.image_base)
                    print(f"[network-decode] event={event['event_id']} class={event['classification']} location={payload.get('offload',{}).get('selected_location','vibration')}",flush=True)
                    topic=f"perimeter/edge/{'simulated-edge-01' if event['device']==1 else 'vibration-edge-01'}/result"
                    wire_payload=json.dumps(payload,separators=(',',':'))
                    print(f"[adapter-mqtt-tx] protocol=MQTT-3.1.1/TCP packet=1 event={event['event_id']} topic={topic} qos=1 payload_bytes={len(wire_payload.encode('utf-8'))} payload={wire_payload}",flush=True)
                    info=client.publish(topic,wire_payload,qos=1)
                    info.wait_for_publish(timeout=10)
                    if not info.is_published():
                        continue
                    db.execute('INSERT INTO delivered VALUES (?,?)',(event['event_id'],json.dumps(payload))); db.commit()
                    path.unlink()
                    print(f"[network-mqtt] protocol=MQTT-3.1.1/TCP packet=1 event={event['event_id']} topic={topic} qos=1 publish_ack=received",flush=True)
                except (ValueError, OSError, RuntimeError) as exc:
                    print(f'[adapter-error] file={path.name} error={exc}',flush=True)
            retry_paired_uplinks(db)
            time.sleep(.1)
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown(); client.disconnect(); client.loop_stop(); db.close()
if __name__=='__main__': main()
