"""Launch and supervise the five local demo services on Windows."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parent

# All apps done
def port_open(port):
    try:
        with socket.create_connection(('127.0.0.1', port), timeout=.3):
            return True
    except OSError:
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--camera-mode', choices=('live', 'fixtures', 'manual'), default='live')
    parser.add_argument('--auto-vibration', action='store_true')
    parser.add_argument('--no-rendering', action='store_true', help='Disable the Webots 3D view during automated runs')
    parser.add_argument('--duration', type=float, help='Stop after this many seconds once all services start')
    parser.add_argument('--check', action='store_true', help='Check local prerequisites without starting services')
    args = parser.parse_args()
    if os.name != 'nt':
        parser.error('Run this launcher in Windows, using the configured opp_env WSL distribution.')
    if args.duration is not None and args.duration <= 0:
        parser.error('--duration must be positive')
    python = ROOT / '.venv/Scripts/python.exe'
    webots = Path(os.environ.get('WEBOTS_HOME', str(Path(os.environ['ProgramFiles']) / 'Webots'))) / 'msys64/mingw64/bin/webots.exe'
    required = [python, webots, ROOT/'cloud/app.py', ROOT/'broker/app.py',
                ROOT/'yolo11m.pt', ROOT/'yolo11n.pt', ROOT/'tiny_vibration_cnn.pt']
    missing = [str(p) for p in required if not p.is_file()]
    if missing:
        parser.error('Missing prerequisites: ' + ', '.join(missing))
    # The launcher deliberately uses one consistent local configuration.
    env = os.environ.copy()
    env.update(PERIMETER_MQTT_HOST='127.0.0.1', PERIMETER_MQTT_PORT='1883',
               PERIMETER_CLOUD_HOST='127.0.0.1', PERIMETER_CLOUD_PORT='8000',
               PERIMETER_CAMERA_MODE=args.camera_mode,
               PERIMETER_WEBOTS_AUTO_VIBRATION='1' if args.auto_vibration else '0',
               PYTHONUNBUFFERED='1')
    env.pop('PERIMETER_WEBOTS_AUTO_FIXTURES', None)
    env.pop('PERIMETER_SPOOL', None)
    env['PATH'] = str(python.parent) + os.pathsep + env['PATH']
    occupied = [str(p) for p in (1883, 8000, 8091, 1245) if port_open(p)]
    if occupied:
        parser.error('Ports already in use: ' + ', '.join(occupied) + '. Stop previous demo services first.')
    probe = subprocess.run([str(python), '-c', 'import flask, amqtt, paho.mqtt.client, torch, cv2, ultralytics'],
                           env=env, capture_output=True, text=True)
    if probe.returncode:
        parser.error('Python dependencies are unavailable: ' + probe.stderr)
    if args.check:
        print('Local files, Python dependencies and ports checked. WSL/FLoRA readiness is checked during startup.')
        return 0

    run_id = uuid.uuid4().hex
    logs = ROOT / '.runtime' / 'logs' / (time.strftime('%Y%m%d-%H%M%S') + '-' + run_id[:8])
    logs.mkdir(parents=True)
    # FLoRA starts before the controllers and must be able to poll empty queues.
    for folder in ('in1', 'in2', 'out', 'metadata'):
        (ROOT / '.runtime' / 'bridge' / folder).mkdir(parents=True, exist_ok=True)
    processes = []
    handles = []
    readers = []
    console_lock = threading.Lock()
    flora_attempted = False
    flora_script = None
    manifest = logs / 'processes.json'

    def start(name, command, cwd):
        handle = (logs / (name + '.log')).open('wb')
        handles.append(handle)
        process = subprocess.Popen(command, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
        def capture():
            with process.stdout:
                for line in process.stdout:
                    handle.write(line)
                    handle.flush()
                    # Mirror the exact service output live while preserving per-service files.
                    decoded = line.decode('utf-8', errors='replace')
                    with console_lock:
                        sys.stdout.write(f'[{name}] {decoded}')
                        if not decoded.endswith('\n'):
                            sys.stdout.write('\n')
                        sys.stdout.flush()
        reader = threading.Thread(target=capture, daemon=True)
        reader.start()
        readers.append(reader)
        processes.append((name, process))
        manifest.write_text(json.dumps({'run_id': run_id, 'services': {n:p.pid for n,p in processes}}, indent=2), encoding='utf-8')
        print(f'[launcher] started {name} pid={process.pid}', flush=True)

    def alive():
        for name, process in processes:
            if process.poll() is not None:
                raise RuntimeError(f'{name} exited ({process.returncode}); see {logs / (name + ".log")}')

    def wait_for(label, predicate, timeout=90):
        deadline = time.monotonic() + timeout
        next_notice = time.monotonic() + 20
        while time.monotonic() < deadline:
            alive()
            if predicate():
                print(f'[launcher] {label} ready', flush=True)
                return
            if time.monotonic() >= next_notice:
                print(f'[launcher] waiting for {label}; logs: {logs}', flush=True)
                next_notice += 20
            time.sleep(.25)
        raise RuntimeError(f'Timed out waiting for {label}; inspect logs in {logs}')

    def cloud_ready():
        try:
            with urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=1) as response:
                data = json.load(response)
            return data.get('status') == 'ok' and data.get('mqtt') is True
        except (OSError, ValueError):
            return False

    try:
        print(f'[launcher] logs: {logs}', flush=True)
        # Resolve the WSL mount path through WSL rather than interpolating a shell command.
        translated = subprocess.run(['wsl', '-d', 'opp_env', '--', 'wslpath', '-a', ROOT.as_posix()],
                                    capture_output=True, text=True, timeout=30)
        if translated.returncode:
            raise RuntimeError('Could not resolve the project in opp_env: ' + translated.stderr)
        wsl_root = translated.stdout.strip()
        flora_script = wsl_root + '/flora/managed_run.sh'
        start('broker', [str(python), '-m', 'broker.app'], ROOT)
        wait_for('MQTT broker', lambda: port_open(1883))
        start('cloud', [str(python), '-m', 'cloud.app'], ROOT)
        wait_for('cloud and MQTT subscription', cloud_ready)
        start('adapter', [str(python), str(ROOT/'cloud_adapter.py')], ROOT)
        wait_for('adapter image server', lambda: port_open(8091))
        flora_attempted = True
        start('flora', ['wsl', '-d', 'opp_env', '--', 'bash', flora_script, 'start', run_id], ROOT)
        wait_for('FLoRA simulation', lambda: b'Running simulation' in (logs/'flora.log').read_bytes(), timeout=240)
        webots_command = [str(webots), '--batch', '--port=1245', '--stdout', '--stderr', '--mode=realtime']
        if args.no_rendering:
            webots_command.append('--no-rendering')
        start('webots', webots_command + [str(ROOT/'worlds/unified_perimeter.wbt')], ROOT)
        wait_for('Webots controllers', lambda: b'YOLO11n ready' in (logs/'webots.log').read_bytes()
                 and b'Accelerometer + Tiny 1D CNN ready' in (logs/'webots.log').read_bytes())
        print('[launcher] All five services ready. Dashboard: http://127.0.0.1:8000', flush=True)
        print('[launcher] Press Ctrl+C here to stop this run.', flush=True)
        deadline = time.monotonic() + args.duration if args.duration else float('inf')
        while time.monotonic() < deadline:
            alive()
            time.sleep(.5)
        return 0
    except KeyboardInterrupt:
        print('\n[launcher] Stopping services...', flush=True)
        return 0
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(f'[launcher] ERROR: {exc}', file=sys.stderr, flush=True)
        return 1
    finally:
        # WSL children need Linux process-group cleanup, not just termination of wsl.exe.
        if flora_attempted and flora_script:
            try:
                subprocess.run(['wsl', '-d', 'opp_env', '--', 'bash', flora_script, 'stop', run_id],
                               timeout=20, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except (OSError, subprocess.TimeoutExpired):
                print('[launcher] Could not confirm FLoRA cleanup; inspect WSL before restarting.', flush=True)
        for name, process in reversed(processes):
            if process.poll() is None:
                subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    print(f'[launcher] Could not confirm shutdown of {name}', flush=True)
        for reader in readers:
            reader.join(timeout=2)
        for handle in handles:
            handle.close()
        print(f'[launcher] Run ended. Logs preserved at {logs}', flush=True)


if __name__ == '__main__':
    sys.exit(main())
