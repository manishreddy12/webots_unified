"""Consume only FLoRA network-server deliveries, publish existing cloud schema."""
import argparse, json, time, sqlite3, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from event_bridge import ROOT, SPOOL, decode

def camera_decision(event, meta):
    """Match perimeter_security-main/edge/app.py's priority and offload policy."""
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
        return dict(event_id=eid, event_type='vibration', edge_id='vibration-edge-01', zone='north-gate',
                    classification=event['classification'], confidence=event['confidence'],
                    rms_g=event['rms']/9.80665, peak_g=event['peak']/9.80665, latency_ms=meta.get('latency_ms',0),
                    model='Tiny 1D CNN', model_parameters=meta.get('model_parameters',482), sample_rate_hz=meta.get('sample_rate_hz',31.25),
                    window_samples=64, resource_profile={'device':'Low-power vibration edge', 'simulation':'Webots functional simulation', 'execution_host':'Webots host CPU'})
    if 'image_id' not in meta:
        raise ValueError('Camera image metadata missing')
    label, location, reason = camera_decision(event, meta)
    return dict(event_id=eid, camera_event=dict(image_name=meta['image_id']+'.jpg',
                image_url=image_base+'/'+meta['image_id']+'.jpg', source=meta.get('source','webots-camera'), zone='north-gate'),
                edge_result=dict(summary=label, detections=meta.get("detections",[]), latency_ms=meta.get('latency_ms',0)),
                offload=dict(selected_location=location, reason=reason))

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
                    print(f"[network-rx] source=flora-network-server event={event['event_id']} device={event['device']} bytes=36",flush=True)
                    if db.execute('SELECT 1 FROM delivered WHERE id=?',(event['event_id'],)).fetchone():
                        path.unlink(); continue
                    meta_path=SPOOL/'metadata'/f"{event['event_id']}.json"
                    meta=json.loads(meta_path.read_text()) if meta_path.exists() else {}
                    payload=cloud_payload(event,meta,args.image_base)
                    print(f"[network-decode] event={event['event_id']} class={event['classification']} location={payload.get('offload',{}).get('selected_location','vibration')}",flush=True)
                    topic=f"perimeter/edge/{'simulated-edge-01' if event['device']==1 else 'vibration-edge-01'}/result"
                    info=client.publish(topic,json.dumps(payload),qos=1)
                    info.wait_for_publish(timeout=10)
                    if not info.is_published():
                        continue
                    db.execute('INSERT INTO delivered VALUES (?,?)',(event['event_id'],json.dumps(payload))); db.commit()
                    path.unlink()
                    print(f"[network-mqtt] event={event['event_id']} topic={topic}",flush=True)
                except (ValueError, OSError, RuntimeError) as exc:
                    print(f'[adapter-error] file={path.name} error={exc}',flush=True)
            time.sleep(.1)
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown(); client.disconnect(); client.loop_stop(); db.close()
if __name__=='__main__': main()
