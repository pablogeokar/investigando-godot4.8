#!/bin/sh
# GODOT_BIN pode apontar para um executável fora do PATH.
set -eu
cd "$(dirname "$0")/.."
engine=${GODOT_BIN:-godot}
log=$(mktemp)
trap 'unlink "$log"' EXIT

run_godot() {
    if ! "$engine" --headless "$@" >"$log" 2>&1; then
        cat "$log"
        exit 1
    fi
    if grep -E 'ERROR:|ObjectDB instance.*leaked' "$log"; then
        cat "$log"
        exit 1
    fi
}

run_godot --editor --import
run_godot --quit-after 2 tests/foundation.tscn
grep -F 'Fase 1 aprovada.' "$log"
run_godot --quit-after 2 tests/rules_self_test.tscn -- --extended
cat "$log"
grep -Fq 'Fase 2 aprovada.' "$log"
run_godot --fixed-fps 60 --quit-after 11000 tests/board_3d.tscn -- --extended
grep -F 'Fase 3 aprovada.' "$log"
run_godot --fixed-fps 60 --quit-after 4500 tests/rooms.tscn
grep -F 'Fase 4 aprovada.' "$log"
run_godot --fixed-fps 60 --quit-after 7000 tests/interface.tscn
grep -F 'Fase 5 aprovada.' "$log"
run_godot --fixed-fps 60 --quit-after 3000 tests/atmosphere.tscn
grep -F 'Fase 6 aprovada.' "$log"
run_godot --fixed-fps 60 --quit-after 2000 tests/mobile.tscn
grep -F 'Interface móvel aprovada' "$log"
