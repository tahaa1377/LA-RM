#!/bin/bash
set -u
cd "$(dirname "$0")/.."
ROOT="$PWD"
RYU="${RYU:-$ROOT/venv39/bin/ryu-manager}"
OUT="${OUT:-runs_r4_event}"
mkdir -p "$OUT"
CAP=${CAP:-100}
ADVN=${ADVN:-85}
FLOWS=${FLOWS:-60}
DUR=${DUR:-60}
SEEDS=${SEEDS:-10}
K=${K:-3}
COUNT=${COUNT:-event}
REFUSE=${REFUSE:-0}
EXTRA=""
[ "$REFUSE" = "1" ] && EXTRA="--refuse"
[ "${HARD:-0}" = "1" ] && EXTRA="$EXTRA --hard"
POLICIES=${POLICIES:-"sp ecmp urm larm greedy sp_retry larm_retry larm2"}
for s in $(seq 1 "$SEEDS"); do
  for pol in $POLICIES; do
    out="$OUT/atk_${pol}_s${s}.json"
    [ -s "$out" ] && continue
    echo "== attack run: policy=$pol seed=$s count=$COUNT refuse=$REFUSE hard=${HARD:-0} =="
    mn -c >/dev/null 2>&1
    timeout 200 env LARM_ROOT="$ROOT" RYU="$RYU" python3 testbed/net.py \
      --topo fattree4 --policy "$pol" --seed "$s" --cap "$CAP" \
      --adv_n "$ADVN" --k "$K" --count "$COUNT" $EXTRA --attack --flows "$FLOWS" --dur "$DUR" --out "$out" \
      2>"$OUT/atk_${pol}_s${s}.err" | tail -1
    sleep 3
  done
done
echo "ATTACK_R4_DONE"
