#!/bin/bash
# finish_v.sh SEQDIR WIPEPREFIX OUTMP4 : wipe 217-240 then encode 240 frames H.264 1080p24
set -e
SEQ=$1; CW=$2; OUT=$3; FIN=$SEQ/fin; mkdir -p $FIN
for f in $(seq 1 240); do n=$(printf %04d $f); m=$(printf %03d $f)
  if [ $f -ge 217 ]; then
    p=$(python3 -c "print(($f-217)/23)")
    ./venv/bin/python scripts/wipe.py $SEQ/final_$n.jpg ${CW}_clay_$m.png ${CW}_wire_$m.png $p $FIN/f_$n.jpg
  else ln -sf $(realpath $SEQ/final_$n.jpg) $FIN/f_$n.jpg; fi
done
ffmpeg -y -loglevel error -framerate 24 -i $FIN/f_%04d.jpg -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -movflags +faststart -r 24 $OUT
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,pix_fmt -show_entries format=duration,size -of compact $OUT
