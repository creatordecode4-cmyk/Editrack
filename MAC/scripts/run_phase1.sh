#!/usr/bin/env bash
# Phase 1 render batch (resumable: skips images that already exist)
set -e
cd "$(dirname "$0")/.."
R=renders/phase1
mkdir -p $R/turnaround
go() { out=$1; shift; [ -f "$out" ] && { echo "skip $out"; return; }; s=$(date +%s); python3 scripts/render_phase1.py "$@" --out "$out" 2>&1 | grep -E "RENDERED|Error" ; echo "  $(( $(date +%s)-s )) s"; }
go $R/MAC_hero_packshot_4x5.png --mode hero --res 1080 1350 --samples 128 --save
go $R/MAC_hero_clay_4x5.png     --mode clay --res 1080 1350 --samples 64
for v in front q34 side back top lid; do
  if [ $v = lid ]; then res="800 640"; else res="640 800"; fi
  go $R/turnaround/view_$v.png --mode turn --view $v --res $res --samples 128
done
echo PHASE1_DONE
