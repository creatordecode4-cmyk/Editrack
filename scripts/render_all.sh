#!/bin/bash
# render_all.sh - renders every scene of the NECTARA ad in order. Safe to re-run: finished frames are skipped.
#   SCALE   resolution percentage of 1920x1080 for the animated scenes (default 50 = 960x540, CPU budget)
#   S_*     samples per scene.  On a GPU machine:  SCALE=100 S_A=128 S_B=128 bash scripts/render_all.sh
cd "$(dirname "$0")/.." || exit 1
SCALE=${SCALE:-50}; S_A=${S_A:-14}; S_B=${S_B:-12}
F=output/frames
mkdir -p $F/s12 $F/s3 $F/s4 $F/s6 $F/s7 output/logs
run() { echo "=== $(date +%T) $*"; python3 "$@" 2>&1 | grep -E "RENDERED|Traceback|Error|error" ; }
run scripts/s4_flower.py -- --frames 336-455 --scale $SCALE --samples $S_A --out $F/s4 --save
run scripts/s3_tunnel.py -- --frames 208-335 --scale $SCALE --samples $S_A --out $F/s3 --save
run scripts/s12_drop.py  -- --frames 0-192   --scale $SCALE --samples $S_A --out $F/s12 --save
run scripts/s67_jar.py   -- --frames 528-647 --scale $SCALE --samples $S_B --out $F/s6 --save
[ -f $F/s7/s7_plate.png ] || run scripts/s67_jar.py -- --plate --samples 128 --out $F/s7
run scripts/s67_jar.py   -- --frames 648-719 --border --scale 100 --samples 24 --out $F/s7 --save
echo "=== $(date +%T) ALL DONE"
