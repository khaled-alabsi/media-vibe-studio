#!/bin/bash
# Makes the sleep videos of a mix plan one after the other: a sound of its own for each, then its loop, its thumbnail and its five hours on the PC.
# Usage, from the program folder, in the background:
#   bash scripts/song-videos/make_planned_sleep_videos.sh <mix plan> <looks.json> <mvs-sp folder> <name> [<name> ...]
# A line of the mix plan: <name>|<song without .wav, below temp/>|<noise>|<seed of the first pass>|<seed of the second pass>
# The song is laid over the noise twice, the second time a little slower, and both passes are joined. Its picture must have a look in <looks.json>.
# The large files of a video are deleted here as soon as its five hours lie on the PC; its minute stays, to be looked at.
# It ends with ROW ENDED and says for each video SLEEP VIDEO READY <name> or NOT MADE <name>.
set -u
plan="${1:?name the mix plan}"
looks="${2:?name the looks}"
sp_folder="${3:?name the mvs-sp folder}"
shift 3
[ "$#" -gt 0 ] || { echo "STOPPED: name at least one video"; exit 1; }
[ -s "$plan" ] || { echo "STOPPED: there is no $plan"; exit 1; }
here="scripts/song-videos"
mixer="scripts/song-making/make_sleep_sounds.py"
folder="temp/planned-sleep"

# Everything a video needs is asked for before the first one is made, so that no mistake shows up hours later
for name in "$@"; do
  IFS='|' read -r _ song noise first second <<< "$(grep "^$name|" "$plan")"
  [ -n "${second:-}" ] || { echo "STOPPED: $plan has no whole line for $name"; exit 1; }
  [ -s "temp/$song.wav" ] || { echo "STOPPED: there is no temp/$song.wav for $name"; exit 1; }
  grep -q "\"$name\"" "$looks" || { echo "STOPPED: $looks has no look for $name"; exit 1; }
done

make_sound() {
  local name="$1" song="$2" noise="$3" first="$4" second="$5" last_line
  nice -n 15 .venv/bin/python "$mixer" mix "temp/$song.wav" "$noise" "$folder/$name-one.wav" --noise-below 9 --seed "$first" --speed 0.94 > /dev/null || return 1
  nice -n 15 .venv/bin/python "$mixer" mix "temp/$song.wav" "$noise" "$folder/$name-two.wav" --noise-below 9 --seed "$second" --speed 0.88 > /dev/null || return 1
  last_line="$(nice -n 15 .venv/bin/python "$mixer" join "$folder/$name-one.wav" "$folder/$name-two.wav" "$folder/$name.wav" | tail -1)"
  echo "$name: $last_line"
  case "$last_line" in *"NOT EVEN"*) return 1 ;; *EVEN*) return 0 ;; *) return 1 ;; esac
}

mkdir -p "$folder"
for name in "$@"; do
  IFS='|' read -r _ song noise first second <<< "$(grep "^$name|" "$plan")"
  if make_sound "$name" "$song" "$noise" "$first" "$second" < /dev/null && bash "$here/make_sleep_video.sh" "$looks" "$name" "$folder/$name.wav" "$sp_folder" < /dev/null; then
    rm -f "temp/baby-sleep/video/$name-loop.mp4"
  else
    echo "NOT MADE $name $(date +%H:%M)"
  fi
  rm -f "$folder/$name-one.wav" "$folder/$name-two.wav" "$folder/$name.wav"
done
echo "ROW ENDED"
