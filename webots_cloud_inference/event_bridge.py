"""Atomic shared-file transport. Only FLoRA server output is consumed by Python."""
from pathlib import Path
import os, struct, time, uuid, json
ROOT = Path(__file__).resolve().parent
SPOOL = Path(os.environ.get('PERIMETER_SPOOL', str(ROOT / '.runtime' / 'bridge')))
WIRE = struct.Struct('!BB16sQBBff')
LABELS = ('normal', 'person', 'vehicle', 'animal', 'combination', 'vibration_anomaly', 'camera_capture')

def emit(device, label, confidence, rms=0., peak=0., metadata=None, event_id=None):
    event_id = uuid.UUID(event_id).hex if event_id else uuid.uuid4().hex
    data = WIRE.pack(1, device, bytes.fromhex(event_id), time.time_ns() // 1000000,
                     LABELS.index(label), round(max(0., min(1., confidence))*255), rms, peak)
    folder = SPOOL / f'in{device}'
    folder.mkdir(parents=True, exist_ok=True)
    meta = SPOOL / 'metadata'
    meta.mkdir(exist_ok=True)
    (meta / f'{event_id}.json').write_text(json.dumps(metadata or {}), encoding='utf-8')
    prefix = 'priority-' if (metadata or {}).get('correlation_id') else ''
    if prefix:
        pending = SPOOL / 'pending'
        pending.mkdir(exist_ok=True)
        state = dict(event_id=event_id, device=device, frame=data.hex(), attempts=1,
                     last_queued=time.time())
        state_temp = pending / f'{event_id}.tmp'
        state_temp.write_text(json.dumps(state), encoding='utf-8')
        state_temp.replace(pending / f'{event_id}.json')
    temp = folder / f'{prefix}{event_id}.tmp'
    temp.write_text(data.hex(), encoding='ascii')
    temp.replace(folder / f'{prefix}{event_id}.pkt')
    decoded = decode(data.hex())
    print(f'[edge-tx] protocol=local-spool->FLoRA-LoRaApp packet=1 event={event_id} '
          f'device={device} payload_bytes={len(data)} payload_hex={data.hex()} '
          f'fields={json.dumps(decoded,separators=(",",":"))} metadata_sidecar_bytes='
          f'{len(json.dumps(metadata or {},separators=(",",":" )).encode("utf-8"))}', flush=True)
    return event_id

def decode(text):
    data = bytes.fromhex(text.strip())
    if len(data) != WIRE.size:
        raise ValueError("Invalid frame length")
    version, device, eid, timestamp, label, confidence, rms, peak = WIRE.unpack(data)
    if version != 1 or device not in (1,2) or label >= len(LABELS):
        raise ValueError('Invalid event contract')
    return dict(event_id=eid.hex(), device=device, timestamp_ms=timestamp,
                classification=LABELS[label], confidence=confidence/255, rms=rms, peak=peak)
