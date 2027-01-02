#!/bin/bash
# Waits for each named dance of a film, then draws its frames in between and cuts the dancer out on the PC's RTX 3060, whose drawings stand still meanwhile.
# Usage, in the background, beside film_listed_scenes.py: bash cut_out_filmed_dances.sh <film> <dance> ...
# It waits by temp/filming/filmed-scenes.txt, so the filming program may end and start again. Prints READY <dance> for each, and DANCES CUT OUT at the end.
# A near dance, whose clip is square, and a dance named in "slow_dances" at the top of the film's list get four times as many frames, every other one twice as many. Name a
# dance there when its scene plays it at less than about 0.46 of its speed: with twice as many, one sees two pairs of eyes and double hands in 4K.
set -u
film=${1:?the film, such as rain-remembers-me}
shift
[ "$#" -gt 0 ] || { echo "STOPPED: name at least one dance"; exit 1; }
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
filmed="$root/temp/filming/filmed-scenes.txt"
list="$root/internal/works/song-visualizer/sport-style/$film.json"
folder=$(/usr/bin/python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["ref_dir"])' "$list") || { echo "STOPPED: $list was not read"; exit 1; }
find_times() {
  /usr/bin/python3 -c 'import json, sys; film = json.load(open(sys.argv[1])); scene = next((one for one in film["scenes"] if one["id"] == sys.argv[2]), {}); wide, _, high = scene.get("size", "").partition("x"); print(4 if sys.argv[2] in film.get("slow_dances", []) or (wide and wide == high) else 2)' "$list" "$1"
}
echo "waits for $1; filmed so far: $(grep -c "^$film " "$filmed") scenes of $film"
for dance in "$@"; do
  silent=0
  until grep -qE "^$film $dance( |$)" "$filmed"; do
    # The filming program is away for a moment when it is started anew; ten minutes without it mean that nobody films any more
    if pgrep -f '[Ff]ilm_listed_scenes.py' > /dev/null; then silent=0; else silent=$((silent + 15)); fi
    [ "$silent" -lt 600 ] || { echo "STOPPED: nothing films any more, $dance is not filmed"; exit 1; }
    sleep 15
  done
  times=$(find_times "$dance") || { echo "STOPPED: the size of $dance was not read"; exit 1; }
  bash "$here/pause_drawing.sh" card-3060 < /dev/null
  bash "$here/add_between_frames.sh" "$folder" "$dance" 1 "$times" < /dev/null | tail -1
  bash "$here/cut_out_dancer.sh" "$folder" "$dance" "RTX 3060" < /dev/null | tail -2
  for try in 1 2 3 4 5 6; do
    bash "$here/pause_drawing.sh" card-3060 resume < /dev/null && break
    sleep 45
  done
  echo "READY $dance $(date +%H:%M)"
done
echo "DANCES CUT OUT"
