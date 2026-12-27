#!/bin/sh
# Sem --fixed-fps. O intervalo entre quadros usa o relógio real.
set -eu
cd "$(dirname "$0")/.."
engine=${GODOT_BIN:-godot}
log=$(mktemp)
trap 'unlink "$log"' EXIT
status=0
window_options=""
if [ "${1:-}" = "--foreground" ]; then
    window_options="--always-on-top --position 12,60"
    shift
fi
"$engine" --headless --editor --import >"$log" 2>&1 || { cat "$log"; exit 1; }
for renderer in gl_compatibility forward_plus; do
    "$engine" --resolution 640x360 $window_options --disable-vsync --rendering-method "$renderer" \
        --quit-after 30000 tests/performance.tscn -- "$@" >"$log" 2>&1 || status=1
    cat "$log"
    grep -Fq "BENCH_DONE $renderer " "$log" || status=1
    if grep -Eq 'ERROR:|ObjectDB instance.*leaked' "$log"; then status=1; fi
done
exit "$status"
