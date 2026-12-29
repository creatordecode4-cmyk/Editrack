#!/bin/bash
# quick look: look_sheet.sh WIDTH SAMPLES shot shot ...   (two renders at a time, then one sheet)
cd "$(dirname "$0")/.."; W=$1; S=$2; shift 2; mkdir -p out/look
printf '%s\n' "$@" | THREADS=2 xargs -P2 -I{} sh -c "timeout 550 /opt/sd/venv/bin/python scripts/look.py {} $W $S 2>&1 | grep -E 'RENDER_S|Error|line [0-9]' | grep -v CUEW"
/opt/sd/venv/bin/python - "$@" <<'P'
from PIL import Image; import sys,math
n=sys.argv[1:]; c=min(2,len(n)); S=Image.new('RGB',(c*960,math.ceil(len(n)/c)*540))
for i,k in enumerate(n): S.paste(Image.open(f'out/look/{k}.png').convert('RGB').resize((960,540)),(i%c*960,i//c*540))
S.save('out/look/z.png')
P
