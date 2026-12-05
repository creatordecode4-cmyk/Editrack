#!/bin/bash
# Re-render only the talking-head scenes (after a change to the face footage or its titles) and cut them into a master.
#   edit/render_faces.sh MASTER.mp4 AUDIO.wav OUT.mp4        (SKIP_RENDER=1 reuses out/face_g*.mp4)
# The master is cut by frame number and joined with the new clips: an overlay timed in seconds slipped by a frame or two.
set -e
cd "$(dirname "$0")/.."
MASTER=$1; AUDIO=$2; OUT=$3
RANGES="1187:1253 2150:2249 9865:9968 14719:14823 18474:18553"
N=$(echo $RANGES | wc -w)
NORM="fps=30,format=yuv420p,setsar=1,setpts=PTS-STARTPTS"
k=0; INS=(-i "$MASTER"); FC="[0:v]split=$((N+1))"; for i in $(seq 0 $N); do FC+="[s$i]"; done; FC+=";"
JOIN=""; PREV=0
for r in $RANGES; do
  k=$((k+1)); a=${r%:*}; b=${r#*:}
  if [ -z "$SKIP_RENDER" ]; then
    if [ $k = 1 ]; then REBUNDLE=1 CRF=12 node edit/render.mjs $a $b out/face_g$k.mp4; else CRF=12 node edit/render.mjs $a $b out/face_g$k.mp4; fi
  fi
  INS+=(-i out/face_g$k.mp4)
  FC+="[s$((k-1))]trim=start_frame=$PREV:end_frame=$a,$NORM[m$((k-1))];[$k:v]trim=end_frame=$((b-a+1)),$NORM[g$k];"
  JOIN+="[m$((k-1))][g$k]"; PREV=$((b+1))
done
FC+="[s$N]trim=start_frame=$PREV,$NORM[m$N];$JOIN[m$N]concat=n=$((2*N+1)):v=1:a=0[v]"
ffmpeg -v error -y "${INS[@]}" -i "$AUDIO" -filter_complex "$FC" -map "[v]" -map $((N+1)):a -c:v libx264 -crf 21 -preset medium -pix_fmt yuv420p \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 320k -ar 48000 -movflags +faststart "$OUT"
echo "DONE $OUT"
