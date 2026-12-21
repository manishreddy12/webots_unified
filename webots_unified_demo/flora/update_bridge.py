"""Update an existing unified FLoRA bridge header, then rebuild with build.sh."""
import argparse
import ast
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model_dir', type=Path)
    args = parser.parse_args()
    target = args.model_dir.resolve()
    app = target / 'src/LoRaApp/SimpleLoRaApp.cc'
    server = target / 'src/LoRa/NetworkServerApp.cc'
    if not app.is_file() or 'perimeter::take' not in app.read_text():
        parser.error('Target must already be a bridge-enabled FLoRA copy.')
    if not server.is_file() or 'perimeter::output' not in server.read_text():
        parser.error('Target network server is missing the output bridge hook.')
    installer = Path(__file__).with_name('install_bridge.py')
    for node in ast.parse(installer.read_text()).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'header' for t in node.targets):
            (target / 'src/PerimeterBridge.h').write_text(ast.literal_eval(node.value))
            break
    else:
        raise RuntimeError('Bridge header not found in installer')
    ini = target / 'simulations/omnetpp.ini'
    source = ini.read_text()
    # Remove previous timing overrides and insert the correct vector paths before wildcards.
    lines = [line for line in source.splitlines()
             if not (line.startswith('**.loRaNodes[') and '.timeToFirstPacket' in line)]
    source = '\n'.join(lines) + '\n'
    source = source.replace('[General]', '[General]\n**.loRaNodes[0].app[0].timeToFirstPacket = 10s\n**.loRaNodes[1].app[0].timeToFirstPacket = 15s', 1)
    ini.write_text(source)
    print(f'Updated bridge header and node timing in {target}. Rebuild before running.')


if __name__ == '__main__':
    main()
