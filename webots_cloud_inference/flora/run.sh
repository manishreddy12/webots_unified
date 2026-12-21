#!/usr/bin/env bash
set -eu
script_dir=$(cd -- "$(dirname -- "$0")" && pwd)
app_root=$(cd -- "$script_dir/.." && pwd)
model_dir=/home/opp_env/flora-perimeter-cloud-inference
if [ ! -f "$model_dir/src/libflora_dbg.so" ]; then
    echo "Build this variant first using flora/setup_flora.sh" >&2
    exit 1
fi
mkdir -p "$app_root/.runtime/bridge/in1" "$app_root/.runtime/bridge/in2" "$app_root/.runtime/bridge/out"
printf -v simulation_command 'export PERIMETER_SPOOL=%q; cd %q; opp_run_dbg -u Cmdenv -n ../src:.:/home/opp_env/inet-4.6.0/src -l ../src/flora -l /home/opp_env/inet-4.6.0/src/INET omnetpp.ini --cmdenv-autoflush=true --cmdenv-express-mode=false --cmdenv-log-level=warn --sim-time-limit=3600s' "$app_root/.runtime/bridge" "$model_dir/simulations"
cd /home/opp_env
opp_env run flora-latest -c "$simulation_command"
