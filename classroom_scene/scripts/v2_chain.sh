#!/bin/bash
# v2_chain.sh: resumable, strictly sequential: finish render -> clay -> wire -> wipe+encode
set -e
cd /tmp/claude-0/s/353660454631/scratchpad
B=blend/scene_cloth.blend; CW=out/wipe2/cw
if [ ! -f out/seq2/final_0240.jpg ] || ! grep -q SEQ_FINISHED out/seq2/render.log; then
  ./venv/bin/python scripts/render_seq.py -- $B out/seq2 32 180,72,216,1-240 1280x720 >> out/seq2/render.log 2>&1
fi
for f in $(seq 1 240); do [ -f out/seq2/final_$(printf %04d $f).jpg ] || { echo "MISSING frame $f"; exit 2; }; done
missing() { local m=""; for f in $(seq 217 240); do [ -f ${CW}_$1_$(printf %03d $f).png ] || m="$m,$f"; done; echo ${m#,}; }
M=$(missing clay); [ -n "$M" ] && CW_MODE=clay ./venv/bin/python scripts/clay_wire.py -- $B 67 $CW $M >> out/wipe2/clay_wire.log 2>&1
M=$(missing wire); [ -n "$M" ] && CW_MODE=wire ./venv/bin/python scripts/clay_wire.py -- $B 67 $CW $M >> out/wipe2/clay_wire.log 2>&1
M=$(missing clay)$(missing wire); [ -n "$M" ] && { echo "WIPE FRAMES MISSING: $M"; exit 3; }
bash scripts/finish_v.sh out/seq2 $CW out/classroom_v2.mp4
echo CHAIN_DONE
