#!/usr/bin/env bash
# Final render of every Blender scene (resumable: finished frames are skipped).
# Usage: scripts/render_all.sh [pct] [samples]      e.g. scripts/render_all.sh 50 32
set -e
cd "$(dirname "$0")/.."
PCT=${1:-50}; SAMPLES=${2:-32}
for n in 01 02 03 04 05 06 07 08; do
  echo "== scene $n ($PCT %, $SAMPLES spp) =="
  python3 scripts/scene_$n.py --final --pct "$PCT" --samples "$SAMPLES" 2>&1 | grep -E "^\[scene|Error" || true
done
