#!/usr/bin/env bash
# Exact source frames: 0.0 s = 0, 3.5 s = 105, 8.2 s = 246 (30 fps)
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p frames/source
ffmpeg -v error -y -i assets/ad.mp4 -vf "select='eq(n,0)+eq(n,105)+eq(n,246)'" -fps_mode passthrough frames/source/tmp_%d.png
mv frames/source/tmp_1.png frames/source/src_0.0s_f0000.png
mv frames/source/tmp_2.png frames/source/src_3.5s_f0105.png
mv frames/source/tmp_3.png frames/source/src_8.2s_f0246.png
