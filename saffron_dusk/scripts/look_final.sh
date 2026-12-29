#!/bin/bash
# Step A stills at 1080p. resumable: a finished file is skipped
cd "$(dirname "$0")/.."; mkdir -p out/look/final
printf '%s\n' hero world glass neroli saffron cedar | THREADS=2 xargs -P2 -I{} sh -c '[ -s out/look/final/{}.png ] || { /opt/sd/venv/bin/python scripts/look.py {} 1920 40 out/look/final/{}.tmp.png 2>&1 | grep -E "RENDER_S|Error|line [0-9]" | grep -v CUEW; mv out/look/final/{}.tmp.png out/look/final/{}.png; }'
