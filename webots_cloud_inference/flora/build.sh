#!/usr/bin/env bash
set -eu
cd /home/opp_env
opp_env run flora-latest -c 'cd /home/opp_env/flora-perimeter-cloud-inference; make makefiles && make MODE=debug -j4'
