#!/bin/bash
# spray test: motion 313-420 at 640x360, then the four stills at 1080p. Safe to restart: finished backgrounds are kept.
cd "$(dirname "$0")/.."; export RESUME=1 THREADS=2; P=/opt/sd/venv/bin/python
one(){ $P scripts/spray.py $1 640 10 313-420; $P scripts/spray.py $1 1920 28 345 352 366 390; }
(one 1 & one 2 & wait) 2>&1 | grep --line-buffered -E "RENDER_S|Error|line [0-9]" | grep --line-buffered -v CUEW
