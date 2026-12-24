#!/bin/bash
# prep.sh <rider> <drawing name> <size, 1.0 = Niko> : dense shape -> clean model, landmarks, clay views, front texture, light mesh. Look at <rider>.jpg afterwards.
# Runs in the working folder that holds img/ and mesh/; PYTHON = interpreter with the packages listed in README.md
H="$(cd "$(dirname "$0")" && pwd)"; PY=${PYTHON:-python3}; r=$1; d=$2; h=$3; export OMP_NUM_THREADS=2
$PY $H/views.py $r mesh/$r.npz img/${d}_s1.png $h && $PY $H/lowpoly.py $r && $PY $H/uvmap.py $r && $PY $H/align.py $r img/${d}_s1.png img/${d}_mask.png && touch work/$r/ready
$PY $H/sheet.py $r.jpg 3 640 work/$r/ov_f.png work/$r/ov_l.png work/$r/lo_seg.png work/$r/align.png work/$r/clay_turn.png work/$r/paint_front.png | tail -1
