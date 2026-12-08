#!/usr/bin/env bash
# Render every animatic shot (resumable: existing frames are skipped), then assemble the MP4.
set -u
cd "$(dirname "$0")/.."
for n in $(seq 1 13); do
  python3 anim/run_shot.py --shot "$n" --render --samples "${SAMPLES:-8}" 2>&1 | grep -E "SHOT_DONE|Error|Traceback" || true
done
python3 anim/assemble_animatic.py
echo ANIMATIC_DONE
