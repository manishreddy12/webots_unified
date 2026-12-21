#!/usr/bin/env bash
# Scope stop requests to the Linux process group created for this launcher run.
set -eu
mode=${1:?start or stop required}
token=${2:?run token required}
case "$token" in *[!a-f0-9]*|'') echo 'Invalid run token' >&2; exit 2;; esac
pidfile="/tmp/perimeter-flora-$token.pid"
if [ "$mode" = stop ]; then
    if [ -f "$pidfile" ]; then
        read -r group < "$pidfile"
        case "$group" in *[!0-9]*|'') exit 2;; esac
        kill -TERM -- "-$group" 2>/dev/null || true
        for count in 1 2 3 4 5; do
            kill -0 -- "-$group" 2>/dev/null || break
            sleep 1
        done
        kill -KILL -- "-$group" 2>/dev/null || true
        rm -f -- "$pidfile"
    fi
    exit 0
fi
[ "$mode" = start ] || exit 2
script_dir=$(cd -- "$(dirname -- "$0")" && pwd)
setsid bash -l "$script_dir/run.sh" &
group=$!
printf '%s\n' "$group" > "$pidfile"
cleanup() {
    kill -TERM -- "-$group" 2>/dev/null || true
    rm -f -- "$pidfile"
}
trap cleanup EXIT INT TERM
wait "$group"
