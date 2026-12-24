#!/bin/bash
# Final render: 08_final.sh <work_dir with bl/, img/, assets/> [minutes to run]
# 1280x720, 28 samples, full bounces. Resumable: finished frames are skipped, and every finished block of
# 30 frames is saved to final_blocks/ as a near-lossless clip and pushed.
# To get frames back from a block: ffmpeg -i S1_0000.mp4 -start_number 0 f%04d.png
K=$1; export KIWI_ASSETS=$K/assets; END=$(( $(date +%s) + ${2:-110}*60 )); cd "$(dirname "$0")"; B=../final_blocks; mkdir -p $B
LEN=(0 120 150 150 150 180 120 180 150)
save() {  # shot first last
  o=$B/S$1_$(printf %04d $2).mp4; n=$(($3-$2+1)); [ -s $o ] && return
  for ((f=$2; f<=$3; f++)); do [ -s $K/final/S$1/$(printf 'f%04d.png' $f) ] || return; done
  ffmpeg -v error -y -framerate 30 -start_number $2 -i $K/final/S$1/f%04d.png -frames:v $n -c:v libx264 -crf 8 -preset medium -pix_fmt yuv444p $o.tmp.mp4 && mv $o.tmp.mp4 $o || return
  git add $o && git commit -q -m "Final render: shot $1, frames $2-$3" -m "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01DNhVAFMozoKCmvwyRF2cob" -- $o
  for i in 1 2 3 4; do git push -q -u origin claude/amazing-albattani-v3l9sa && break; sleep $((2**i)); done; echo "SAVED $o $(du -h $o | cut -f1)"
}
for s in 1 8 6 7 4 5 3 2; do for ((a=0; a<LEN[s]; a+=30)); do z=$((a+29)); [ $z -ge ${LEN[s]} ] && z=$((LEN[s]-1))
  [ $(date +%s) -ge $END ] && { echo "TIME UP"; exit 0; }
  m=0; for ((f=a; f<=z; f++)); do [ -s $K/final/S$s/$(printf 'f%04d.png' $f) ] || m=1; done
  [ $m = 1 ] && { $K/bl/bin/python 05_animate.py $s 1280 720 28 $K/final/S$s --frames $a-$z --until $END 2>&1 | grep --line-buffered -E "FRAME|Error|line [0-9]" | grep --line-buffered -v CUEW; }
  save $s $a $z
done; done
n=$(ls $K/final/S*/f????.png | wc -l); [ $n -ge 1200 ] && echo "ALL DONE" || echo "TIME UP ($n of 1200 frames)"
