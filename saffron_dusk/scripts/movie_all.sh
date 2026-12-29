#!/bin/bash
# low-res film: movie_all.sh WIDTH SPP "SHOTS"   4 workers, one thread each, restartable (finished frames are skipped)
cd "$(dirname "$0")/.."; W=${1:-640}; N=${2:-10}; S=${3:-S1 S2 S3 S4 S5 S7 S9}
declare -A A=([S1]="1 64" [S2]="49 144" [S3]="145 204" [S4]="205 264" [S5]="265 312" [S7]="421 516" [S9]="517 720")
for k in 0 1 2 3; do ( for s in $S; do set -- ${A[$s]}; RESUME=1 THREADS=1 /opt/sd/venv/bin/python scripts/movie.py $s $W $N $(seq -s, $(($1+k)) 4 $2) 2>&1 | grep -E "Error|Traceback|RENDER_S" | grep -v CUEW; done ) & done; wait; echo ALL_DONE
