#!/bin/bash
# In-game pictures of the courses, used by the course menu and the loading screen: assets/sprites/courses/<id>.jpg
# usage: tools/gen_postcards.sh [parallel captures] [id:second:rider ...]     (needs xvfb-run, ffmpeg and godot 4.4.1 in the PATH)
# --settle: draws 36 frames before the picture, so that sparkles of coins picked up while nothing was drawn are gone.
# Real races driven by the AI, seen from beside the player. A race is seeded, so a picture comes out the same every time.
cd "$(dirname "$0")/.." || exit 1
N=${1:-2}; shift
SHOTS=${*:-vale_pinheiros:8:niko lago_cristal:24:luna pico_vulcanico:5:taro festival_boreal:9:pippa floresta_gigante:12:boro estacao_abandonada:16:zed tempestade_polar:17:yuki cume_celestial:29:mika parque_manobras:14:luna}
OUT=assets/sprites/courses; TMP=$(mktemp -d); mkdir -p $OUT; export OUT TMP
shoot() {
  IFS=: read -r id t who <<< "$1"; extra=""; [ "$id" = parque_manobras ] && extra="--mode trick"
  timeout -k 5 420 xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-method gl_compatibility --fixed-fps 60 --resolution 1280x720 --path . -- \
    --race $id --rider ${who:-niko} --autoplay --seed 7 --quality 2 --nohud --cam "1.3,1.8,4.2,16,60" --settle 36 $extra --shots $t --screenshot $TMP/$id.png > $TMP/$id.log 2>&1; mv $TMP/${id}_t*.png $TMP/$id.png 2>/dev/null
  [ -f $TMP/$id.png ] && ffmpeg -y -loglevel error -i $TMP/$id.png -vf "scale=960:540:flags=lanczos,unsharp=3:3:0.4" -pix_fmt yuvj420p -q:v 4 $OUT/$id.jpg && echo "$id $(stat -c %s $OUT/$id.jpg) bytes" || { echo "$id FAILED"; tail -3 $TMP/$id.log; }
}
export -f shoot
echo $SHOTS | tr ' ' '\n' | xargs -P $N -I{} bash -c 'shoot {}'
rm -rf "$TMP"
