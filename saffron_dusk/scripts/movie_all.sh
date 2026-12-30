#!/bin/bash
# the film on one camera path: movie_all.sh WIDTH SPP "SHOTS"   4 workers, one thread each, restartable (finished frames are skipped)
cd "$(dirname "$0")/.."; W=${1:-640}; N=${2:-10}; S=${3:-S1 S2 S3 S4 S5 S6 S7 S9}; P=/opt/sd/venv/bin/python
span(){ [ $1 = S1 ] && echo 1 64 || $P -c "import sys;sys.path.insert(0,'scripts');import path;print(*path.span('$1'))"; }
declare -A A; for s in $S; do A[$s]=$(span $s); done; mkdir -p out/movie/$W/S6
for k in 0 1 2 3; do ( for s in $S; do set -- ${A[$s]}
  if [ $s = S6 ]; then F=""; for f in $(seq $(($1+k)) 4 $2); do [ -f out/movie/$W/S6/$(printf %04d $f).png ] || F="$F $f"; done; [ -n "$F" ] && RESUME=1 THREADS=1 OUT=$PWD/out/movie/s6 PNG=$PWD/out/movie/$W/S6 $P scripts/spray.py 1 $W $N $F 2>&1
  else RESUME=1 THREADS=1 $P scripts/movie.py $s $W $N $(seq -s, $(($1+k)) 4 $2) 2>&1; fi | grep -E "Error|Traceback|RENDER_S" | grep -v CUEW; done ) & done; wait; echo ALL_DONE
