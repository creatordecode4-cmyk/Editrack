#!/bin/bash
# Re-render only the talking-head scenes (after a change to the face footage or its titles) and lay them over a master.
#   edit/render_faces.sh MASTER.mp4 AUDIO.wav OUT.mp4
set -e
cd "$(dirname "$0")/.."
MASTER=$1; AUDIO=$2; OUT=$3
RANGES="1187:1253 2150:2249 9865:9968 14719:14823 18474:18553"
k=0; INS=(-i "$MASTER"); FC=""; CUR="0:v"
for r in $RANGES; do
  k=$((k+1)); a=${r%:*}; b=${r#*:}
  if [ $k = 1 ]; then REBUNDLE=1 CRF=12 node edit/render.mjs $a $b out/face_g$k.mp4; else CRF=12 node edit/render.mjs $a $b out/face_g$k.mp4; fi
  INS+=(-i out/face_g$k.mp4)
  T=$(python3 -c "print(f'{$a/30:.5f}')")
  T0=$(python3 -c "print(f'{($a-0.5)/30:.5f}')"); T1=$(python3 -c "print(f'{($b+0.5)/30:.5f}')")
  # enable by time: between(n,..) is silently ignored by overlay here
  FC+="[$k:v]setpts=PTS-STARTPTS+$T/TB[g$k];[$CUR][g$k]overlay=eof_action=pass:enable='between(t,$T0,$T1)'[v$k];"
  CUR="v$k"
done
ffmpeg -v error -y "${INS[@]}" -i "$AUDIO" -filter_complex "${FC%;}" -map "[$CUR]" -map $((k+1)):a -c:v libx264 -crf 21 -preset medium -pix_fmt yuv420p \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 320k -ar 48000 -movflags +faststart "$OUT"
echo "DONE $OUT"
