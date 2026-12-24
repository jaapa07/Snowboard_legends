#!/bin/bash
# finish.sh <rider> : bakes the texture, stores mesh + texture in the project and builds the game model (then run godot --import)
H="$(cd "$(dirname "$0")" && pwd)"; R="$(cd "$H/../.." && pwd)"; PY=${PYTHON:-python3}; r=$1
$PY $H/tex.py $r 1024 2>&1 | grep seen; $PY $H/pack.py $r $R/source_art/tripo/$r.npz; cp work/$r/tex.png $R/assets/textures/riders/$r.png; if [ $r = zed ]; then $PY $H/glow.py $r; cp work/$r/glow.png $R/assets/textures/riders/${r}_glow.png; fi
cd $R && tools/blenv/bin/python tools/blender/build_riders.py $r 2>&1 | grep -E "RIDER|Error|error"
