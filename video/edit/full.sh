#!/bin/bash
# Full render in 4 chunks, then join and add the voice track (voice only: no music, no SFX, no grade).
set -e
cd "$(dirname "$0")/.."
V=${V:-}
mkdir -p out/chunks${V}
REBUNDLE=1 node edit/render.mjs 0 4799 out/chunks${V}/c0.mp4 2>&1 | grep -E "rendered|DONE|rror" || true
node edit/render.mjs 4800 9599 out/chunks${V}/c1.mp4 2>&1 | grep -E "rendered|DONE|rror" || true
node edit/render.mjs 9600 14399 out/chunks${V}/c2.mp4 2>&1 | grep -E "rendered|DONE|rror" || true
node edit/render.mjs 14400 19266 out/chunks${V}/c3.mp4 2>&1 | grep -E "rendered|DONE|rror" || true
printf "file 'c0.mp4'\nfile 'c1.mp4'\nfile 'c2.mp4'\nfile 'c3.mp4'\n" > out/chunks${V}/list.txt
ffmpeg -v error -y -f concat -safe 0 -i out/chunks${V}/list.txt -i public/audio.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -ar 48000 -movflags +faststart -shortest out/GTA6_mobile_game_edit_${V:-v1}.mp4
ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames -of default=nw=1 out/GTA6_mobile_game_edit_${V:-v1}.mp4
echo FULL_DONE
