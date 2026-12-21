#!/usr/bin/env bash
set -eu
script_dir=$(cd -- "$(dirname -- "$0")" && pwd)
app_root=$(cd -- "$script_dir/.." && pwd)
model_dir=/home/opp_env/flora-perimeter-cloud-inference
if [ ! -d "$model_dir" ]; then
    python3 "$script_dir/install_bridge.py" /home/opp_env/flora-1.3.2 "$model_dir" "$app_root/.runtime/bridge"
fi
python3 "$script_dir/update_bridge.py" "$model_dir"
bash -l "$script_dir/build.sh"
