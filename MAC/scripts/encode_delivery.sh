#!/bin/bash
# Delivery encodes of the 60 s masters. The masters (CRF 17, ~58 Mbit/s because of the 2 % film grain, ~430 MB)
# stay local; the delivery files are 2-pass H.264 High at 9 Mbit/s (~70 MB, fine for every social platform),
# audio copied untouched (AAC 320 kbit/s, already mastered to -14 LUFS).
set -e
cd "$(dirname "$0")/../renders/final"
for A in ${ASPECTS:-16x9 9x16}; do
  ffmpeg -y -loglevel error -i MAC_60s_${A}_master.mp4 -c:v libx264 -preset slow -profile:v high -b:v 9M \
    -pass 1 -passlogfile /tmp/x264_$A -pix_fmt yuv420p -an -f null /dev/null
  ffmpeg -y -loglevel error -i MAC_60s_${A}_master.mp4 -c:v libx264 -preset slow -profile:v high -b:v 9M \
    -maxrate 14M -bufsize 18M -pass 2 -passlogfile /tmp/x264_$A -pix_fmt yuv420p \
    -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a copy -movflags +faststart MAC_60s_${A}.mp4
  echo "DELIVERY $A $(du -h MAC_60s_${A}.mp4 | cut -f1)"
done
