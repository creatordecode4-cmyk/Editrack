#!/usr/bin/env bash
# Phase 6 final render: 1920x1080, 32 samples (OIDN denoise), all 13 shots, then the can matte for shot 9.
# Two workers share every shot (even / odd frames, 2 threads each): scene evaluation is single-threaded,
# so 2 x 2 threads keeps all 4 cores busier than 1 x 4.
# Resumable: run_shot.py skips frames that already exist, so just run this script again after a stop.
#   bash scripts/final_render.sh            (from MAC/)    log: renders/final/render.log
set -u
cd "$(dirname "$0")/.."
OUT=renders/final/frames_16x9
MATTE=renders/final/matte_16x9
LOG=renders/final/render.log
SPP=${SPP:-32}
SHOTS=${SHOTS:-"1 2 3 4 5 6 7 8 9 10 11 12 13"}
mkdir -p "$OUT" "$MATTE" renders/final/logs
echo "START $(date -u +%FT%TZ) spp $SPP shots $SHOTS" >> "$LOG"
for s in $SHOTS; do
  t0=$(date +%s)
  for off in 0 1; do
    extra=""; [ $off = 0 ] && extra="--save"          # worker 0 also saves the shot's .blend
    python3 anim/run_shot.py --shot $s --render --res 1920 1080 --samples $SPP --threads 2 \
      --step 2 --offset $off --frames-dir "$OUT" $extra > renders/final/logs/s${s}_w${off}.log 2>&1 &
  done
  wait
  ok=$(grep -c SHOT_DONE renders/final/logs/s${s}_w0.log renders/final/logs/s${s}_w1.log | awk -F: '{n+=$2} END {print n}')
  echo "SHOT $s done=$ok/2 $(( $(date +%s) - t0 ))s frames_total $(ls "$OUT" | wc -l) $(date -u +%T)" >> "$LOG"
done
# Can matte (shot 9 only, the frames where the can flies in front of THROUGH), same samples as the beauty pass.
if [ ! -f "$MATTE/s09_f1120.png" ]; then
  t0=$(date +%s)
  python3 anim/run_shot.py --shot 9 --matte --stills $(seq 1032 1120) --res 1920 1080 --samples $SPP --threads 4 \
    --stills-dir "$MATTE" > renders/final/logs/s9_matte.log 2>&1
  echo "MATTE s9 $(ls "$MATTE" | wc -l) frames $(( $(date +%s) - t0 ))s" >> "$LOG"
fi
echo "ALL_DONE $(date -u +%FT%TZ) frames $(ls "$OUT" | wc -l)" >> "$LOG"
