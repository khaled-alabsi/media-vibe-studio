#!/bin/bash
# Cuts the drawn plants of a dream dance's flower bed out of their wall on the PC's RTX 3060, and packs them for the song visualizer.
# Usage, in the background: bash cut_out_bed_plants.sh <song, such as ink-river>
# The plants are the pictures whose look in the song's list is `bed`, placed in its folder as <id>.png. Ends with BED PACKED or STOPPED.
set -u
song=${1:?the song, such as ink-river}
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
list="$root/internal/works/song-visualizer/sport-style/$song.json"
[ -s "$list" ] || { echo "STOPPED: there is no list $list"; exit 1; }
folder=$(/usr/bin/python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["ref_dir"])' "$list")

"$root/.venv/bin/python" "$here/pack_flower_bed.py" "$list" lay || { echo "STOPPED: the plants were not laid into a clip"; exit 1; }
bash "$here/pause_drawing.sh" card-3060 < /dev/null
answer=$(bash "$here/cut_out_dancer.sh" "$folder" bed "RTX 3060" < /dev/null)
for try in 1 2 3 4 5 6; do
  bash "$here/pause_drawing.sh" card-3060 resume < /dev/null && break
  sleep 45
done
printf '%s\n' "$answer" | tail -2
case "$answer" in *"CUT OUT"*) ;; *) exit 1 ;; esac
nice -n 15 "$root/.venv/bin/python" "$here/pack_flower_bed.py" "$list" pack || { echo "STOPPED: the plants were not packed"; exit 1; }
