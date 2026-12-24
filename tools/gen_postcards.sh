#!/bin/bash
# In-game pictures of the courses, used by the course menu and the loading screen: assets/sprites/courses/<id>.jpg
# usage: tools/gen_postcards.sh [parallel captures] [id:second ...]     (needs xvfb-run, ffmpeg and godot 4.4.1 in the PATH)
# Real races driven by the AI, seen from beside the player. A race is seeded, so a picture comes out the same every time.
cd "$(dirname "$0")/.." || exit 1
N=${1:-2}; shift
SHOTS=${*:-vale_pinheiros:17 lago_cristal:17 pico_vulcanico:5 festival_boreal:23 floresta_gigante:38 estacao_abandonada:23 tempestade_polar:17 cume_celestial:11 parque_manobras:14}
OUT=assets/sprites/courses; TMP=$(mktemp -d); mkdir -p $OUT; export OUT TMP
shoot() {
  id=${1%%:*}; t=${1##*:}; extra=""; [ "$id" = parque_manobras ] && extra="--mode trick"
  timeout -k 5 420 xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-method gl_compatibility --fixed-fps 60 --resolution 1280x720 --path . -- \
    --race $id --autoplay --seed 7 --quality 2 --nohud --cam "1.4,1.9,4.6,16,62" $extra --shots $t --screenshot $TMP/$id.png > $TMP/$id.log 2>&1; mv $TMP/${id}_t*.png $TMP/$id.png 2>/dev/null
  [ -f $TMP/$id.png ] && ffmpeg -y -loglevel error -i $TMP/$id.png -vf "scale=960:540:flags=lanczos,unsharp=3:3:0.4" -q:v 4 $OUT/$id.jpg && echo "$id $(stat -c %s $OUT/$id.jpg) bytes" || { echo "$id FAILED"; tail -3 $TMP/$id.log; }
}
export -f shoot
echo $SHOTS | tr ' ' '\n' | xargs -P $N -I{} bash -c 'shoot {}'
rm -rf "$TMP"
