#!/usr/bin/env bash
# Gate 5 review stills (one per asset). Full sequences: render_all.sh
set -e
cd "$(dirname "$0")/.."
python3 blender/plates.py --plate A
python3 blender/plates.py --plate B --still
python3 blender/plates.py --plate C
python3 blender/bubble.py --asset bubble --still 0
python3 blender/bubble.py --asset shards --still 22
python3 blender/bot_head.py
python3 blender/phone_bed.py --still night
echo ALL_STILLS_DONE
