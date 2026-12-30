#!/bin/sh
# Integração Godot <-> servidor: sobe o servidor com um banco descartável, dois bots e o cliente em modo headless.
# Requer o Postgres do docker-compose em execução. GODOT_BIN pode apontar para o executável.
set -eu
cd "$(dirname "$0")/.."
engine=${GODOT_BIN:-godot}
port=${PORT:-3055}
log=$(mktemp)
pids=""
cleanup() {
    for pid in $pids; do kill "$pid" 2>/dev/null || true; done
    rm -f "$log"
}
trap cleanup EXIT
(cd server && PORT=$port exec node --import tsx scripts/test-server.ts </dev/null >"$log" 2>&1) &
pids="$pids $!"
for _ in $(seq 1 60); do
    grep -q READY "$log" && break
    sleep 0.5
done
grep -q READY "$log" || { cat "$log"; echo "Servidor não iniciou."; exit 1; }
(cd server && exec node --import tsx scripts/bots.ts "ws://127.0.0.1:$port/ws" 2 </dev/null >/dev/null 2>&1) &
pids="$pids $!"
"$engine" --headless tests/multiplayer.tscn -- --server="ws://127.0.0.1:$port/ws"
