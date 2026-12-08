#!/usr/bin/env bash
# Pass 1: even frames of every shot (quick 15 fps animatic), assemble. Pass 2: odd frames, assemble 30 fps.
set -u
cd "$(dirname "$0")/.."
for n in $(seq 1 13); do
  python3 anim/run_shot.py --shot "$n" --render --step 2 --offset 0 2>&1 | grep -E "Error|Traceback" ; echo "PASS1_SHOT_DONE $n $(date +%T)"
done
ANIMATIC_NAME=MAC_animatic_v1_15fps.mp4 python3 anim/assemble_animatic.py; echo "PASS1_DONE $(date +%T)"
for n in $(seq 1 13); do
  python3 anim/run_shot.py --shot "$n" --render --step 2 --offset 1 2>&1 | grep -E "Error|Traceback" ; echo "PASS2_SHOT_DONE $n $(date +%T)"
done
ANIMATIC_NAME=MAC_animatic_v1.mp4 python3 anim/assemble_animatic.py; echo "ANIMATIC_DONE $(date +%T)"
