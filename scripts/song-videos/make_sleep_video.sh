#!/bin/bash
# Makes one sleep video whole: its loop of 60 seconds, checked picture by picture, its thumbnail, a minute with sound to look at, and the hours on the PC.
# Usage, from the program folder:
#   bash scripts/song-videos/make_sleep_video.sh <looks.json> <name> <sound.wav> <mvs-sp folder> [hours, 5 when left out]
# The files come into temp/baby-sleep/video/<name>-{loop.mp4,thumbnail.jpg,minute.mp4}. It ends with SLEEP VIDEO READY <name>, or says what stopped it.
# The thumbnail is one moment of the loop, lit up a little (draw_sleep_thumbnail.py).
set -u
looks="${1:?name the looks}"
name="${2:?name the video}"
sound="${3:?name the sound}"
sp_folder="${4:?name the mvs-sp folder}"
hours="${5:-5}"
export PATH="/opt/homebrew/bin:$PATH"
command -v node > /dev/null || PATH="$(ls -d "$HOME"/.nvm/versions/node/*/bin | tail -1):$PATH"
here="scripts/song-videos"
folder="temp/baby-sleep/video"
[ -s "$sound" ] || { echo "STOPPED: there is no $sound"; exit 1; }
mkdir -p "$folder"

nice -n 15 node "$here/draw_picture_loop.mjs" "$sp_folder" "$looks" "$name" "$folder/$name-loop.mp4" | tail -2 | grep -A 1 "last to first" | grep "LOOP DRAWN" || { echo "STOPPED: the loop of $name was not drawn"; exit 1; }
nice -n 15 .venv/bin/python "$here/check_picture_loop.py" "$folder/$name-loop.mp4" --look "$looks" "$name" || { echo "STOPPED: mend the look of $name first"; exit 1; }
.venv/bin/python "$here/draw_sleep_thumbnail.py" "$folder/$name-loop.mp4" "$folder/$name-thumbnail.jpg" || { echo "STOPPED: $name has no thumbnail"; exit 1; }
ffmpeg -nostdin -v error -y -i "$folder/$name-loop.mp4" -i "$sound" -map 0:v -map 1:a -t 60 -c:v copy -af afade=t=in:d=3,afade=t=out:st=57:d=3 -c:a aac -b:a 192k -movflags +faststart "$folder/$name-minute.mp4" || { echo "STOPPED: $name has no minute with sound"; exit 1; }
bash "$here/make_hours_on_pc.sh" "$folder/$name-loop.mp4" "$sound" "$name" "$hours" || exit 1
echo "SLEEP VIDEO READY $name $(date +%H:%M)"
