#!/bin/bash
# 3 hero stills, native 4:5 (1080x1350), 64 spp + OIDN, same scenes and cameras as the film (--keep-vfov keeps the
# 16:9 vertical field of view, so each still is a full-resolution centre crop of that film frame).
cd "$(dirname "$0")/.."
for s in "5 376" "6 560" "12 1680"; do
  set -- $s
  python3 anim/run_shot.py --shot $1 --stills $2 --res 1080 1350 --samples 64 --threads ${THREADS:-2} --keep-vfov \
    --stills-dir renders/final/stills_4x5_raw > renders/final/logs/still_s$1.log 2>&1
  echo "STILL s$1 f$2 $(date -u +%T)"
done
echo STILLS_DONE
