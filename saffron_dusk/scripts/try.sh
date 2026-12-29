#!/bin/bash
# quick stills: try.sh OUTDIR WIDTH SPP "SHOT frames" ...   (one process per shot, in parallel)
O=$1; W=$2; N=$3; shift 3; export OUT=$O THREADS=${THREADS:-1}; mkdir -p $O; cd $(dirname $0)/..
for a in "$@"; do set -- $a; ( /opt/sd/venv/bin/python scripts/movie.py $1 $W $N $2 2>&1 | grep -E "Error|Trace|line|_S " | grep -v CUEW > $O/$1.log ) & done; wait; cat $O/*.log | grep -vE "RENDER_S"; for l in $O/*.log; do tail -1 $l; done
