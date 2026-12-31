#!/bin/bash
# Makes the guide clips of several songs out of dances filmed in any place: cuts the seconds out, takes the dancer out of the place, and lays the dancer on plain grey.
# Usage, in the background: bash scripts/song-videos/make_dance_guides.sh <list file> <folder of the source clips> <folder of the songs> [cut|masks|lay]
# A line of the list is "<song>|<guide>|<source clip>|<from second>|<seconds>|<ffmpeg crop, or whole>|<words for lay_guide_on_grey.py>":
#   warm-hands-white-winter|guide-solo|src-43207|2.6|8.6|1900:1800:1300:250|--light
# With the word --black-silk the dancer stays before the studio wall of the source and only the colours go: yellow and red silk become black, for a dance with ribbons.
# It writes <folder of the songs>/<song>/raw-<guide>.mp4, its masks and <guide>.mp4. The drawings on the PC's RTX 3060 stand still while the masks are made.
# What is there already is not made again. Ends with GUIDES MADE or with one STOPPED line for each clip that failed.
set -u
list=${1:?the list of the guides}
sources=${2:?the folder of the source clips}
songs=${3:?the folder of the songs}
only=${4:-all}
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
export PATH="/opt/homebrew/bin:$PATH"
failed=0

if [ "$only" = all ] || [ "$only" = cut ]; then
  while IFS='|' read -r song guide source from seconds crop words <&3; do
    [ -n "$guide" ] || continue
    mkdir -p "$songs/$song"
    if [ "$words" = "--black-silk" ]; then
      [ -s "$songs/$song/$guide.mp4" ] && continue
      place=null
      [ "$crop" = whole ] || place="crop=$crop"
      # only the blue part of the light: yellow and red silk become black, a brown wall light grey, and the soft noise of the dark wall is smoothed first
      ffmpeg -nostdin -y -v error -ss "$from" -i "$sources/$source.mp4" -t "$seconds" -an -vf "$place,hqdn3d=6:5:8:8,colorchannelmixer=rr=0:rb=1:gg=0:gb=1:bb=1,curves=all='0/0.02 0.12/0.10 0.30/0.62 0.55/0.80 1/0.95',fps=24" -c:v libx264 -crf 14 -pix_fmt yuv420p "$songs/$song/$guide.mp4" || { echo "STOPPED: $song $guide was not cut"; failed=1; }
      continue
    fi
    raw="$songs/$song/raw-$guide.mp4"
    [ -s "$raw" ] && continue
    shape="fps=24"
    [ "$crop" = whole ] || shape="crop=$crop,scale=-2:'min(1440,ih)',fps=24"
    ffmpeg -nostdin -y -v error -ss "$from" -i "$sources/$source.mp4" -t "$seconds" -an -vf "$shape" -c:v libx264 -crf 14 -pix_fmt yuv420p "$raw" || { echo "STOPPED: $song $guide was not cut"; failed=1; }
  done 3< "$list"
fi

if [ "$only" = all ] || [ "$only" = masks ]; then
  bash "$here/pause_drawing.sh" card-3060
  trap 'for _ in 1 2 3 4 5 6; do bash "$here/pause_drawing.sh" card-3060 resume && break; sleep 45; done' EXIT
  while IFS='|' read -r song guide _ _ _ _ words <&3; do
    [ -n "$guide" ] && [ "$words" != "--black-silk" ] || continue
    folder="$songs/$song"
    frames=$(ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 "$folder/raw-$guide.mp4")
    masks=$(find "$folder/raw-$guide-masks" -name '*.png' 2>/dev/null | wc -l | tr -d ' ')
    [ "$masks" = "$frames" ] && continue
    # The PC keeps one folder for each name, and every song has a guide-solo
    ln -f "$folder/raw-$guide.mp4" "$folder/$song-$guide.mp4"
    if bash "$here/cut_out_dancer.sh" "$folder" "$song-$guide" "RTX 3060" | tail -1; then
      [ -d "$folder/raw-$guide-masks" ] || mv "$folder/$song-$guide-masks" "$folder/raw-$guide-masks"
    fi
    rm -f "$folder/$song-$guide.mp4"
  done 3< "$list"
fi

if [ "$only" = all ] || [ "$only" = lay ]; then
  while IFS='|' read -r song guide _ _ _ _ words <&3; do
    [ -n "$guide" ] || continue
    [ -s "$songs/$song/$guide.mp4" ] && continue
    # shellcheck disable=SC2086
    nice -n 15 "$root/.venv/bin/python" "$here/lay_guide_on_grey.py" "$songs/$song" "raw-$guide" "$guide" $words < /dev/null || { echo "STOPPED: $song $guide was not laid on grey"; failed=1; }
  done 3< "$list"
fi
[ "$failed" = 0 ] && echo "GUIDES MADE"
